"""Check curation cards and rebuild the index table in a cards skill's SKILL.md.

  python3 scripts/cards.py check <skill_dir> --repo public|private
  python3 scripts/cards.py index <skill_dir>

A card is <skill_dir>/cards/<id>.md: YAML front matter between '---' lines, then Markdown.
Needs PyYAML.
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

import yaml

START, END = "<!-- cards-index:start -->", "<!-- cards-index:end -->"

ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CODE_RE = re.compile(r"^[A-Z]{3}\d{4}$")
VERSION_RE = re.compile(r"^v\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REQUIRED = ("id", "title", "triggers", "decision", "visibility", "authors", "updated")
OPTIONAL = ("fix", "spec_refs", "extends", "spec_proposal")
DECISIONS = {"auto", "submitter", "curator", "ignore"}
TOOLS = {"ann_fix", "gff_repair", "regenerate", "edit", "script"}   # script: op = a python -m module of ddbj-submission-tools (nuc.fix.<name>)
VISIBILITY = {"public": {"public"}, "private": {"internal", "public-candidate"}}
PRIVATE_ONLY = ("spec_refs", "extends", "spec_proposal")

# Operations a `decision: auto` card may name, as of ddbj-submission-tools 0.1.5.
# ann_fix has no --list; update this when the tools add operations.
KNOWN_OPS = {
    "ann_fix": {"misc", "artificial-location", "drop", "overlap-drop", "overlap-misc", "collapse-repeats"},
    "gff_repair": {
        "utr-absent-to-partial-mrna", "missing-start-stop-to-partial-cds", "internal-stop-to-misc",
        "internal-utr-reconcile-exons", "internal-utr-drop-mrna", "duplicate-mrna-keep-longest-cds",
        "short-intron-artificial-location", "rrna-partial-mark-location", "rrna-partial-drop",
        "add-inference", "short-cds-drop-mrna",
    },
}

EMAIL_RE = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", re.ASCII)
PHONE_RE = re.compile(r"(?<![\w.])\+?\(?\d{1,4}\)?(?:[- ]\(?\d{1,5}\)?){2,4}(?![\w.])")
ALLOWED_DOMAINS = {"example.org", "example.com"}


def find_personal_info(text: str) -> list[str]:
    """E-mail addresses (except example.org/com) and phone/fax numbers written with separators."""
    hits = [m.group(0) for m in EMAIL_RE.finditer(text) if m.group(1).lower() not in ALLOWED_DOMAINS]
    hits += [m.group(0) for m in PHONE_RE.finditer(text) if _looks_like_phone(m.group(0))]
    return hits


def _looks_like_phone(s: str) -> bool:
    """At least 9 digits; numbers separated only by spaces count only in domestic form (03 1234 5678),
    so lists such as contig lengths are not flagged."""
    if sum(c.isdigit() for c in s) < 9:
        return False
    if s.startswith("+") or "-" in s or "(" in s:
        return True
    first = s.split()[0]
    return len(first) >= 2 and first.startswith("0")


def _split(text: str):
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, text
    return text[4:end + 1], text[end + 5:]


def load_cards(cards_dir: Path) -> tuple[list[dict], list[str]]:
    cards, errors = [], []
    for path in sorted(Path(cards_dir).rglob("*.md")):
        if path.parent != Path(cards_dir):
            errors.append(f"{path.relative_to(cards_dir)}: cards must sit directly in cards/ (not read)")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"{path.name}: not UTF-8 text")
            continue
        head, body = _split(text)
        if head is None:
            errors.append(f"{path.name}: no front matter (expected '---' lines at the top)")
            continue
        try:
            meta = yaml.safe_load(head)
        except (yaml.YAMLError, ValueError) as exc:  # ValueError: e.g. updated: 2026-02-30
            errors.append(f"{path.name}: invalid YAML in front matter: {str(exc).splitlines()[0]}")
            continue
        if not isinstance(meta, dict):
            errors.append(f"{path.name}: front matter is not a mapping")
            continue
        cards.append({"id": meta.get("id"), "path": path, "meta": meta, "body": body, "text": text})
    return cards, errors


def _str_list(v) -> bool:
    return isinstance(v, list) and bool(v) and all(isinstance(x, str) and x.strip() for x in v)


def _in(value, allowed) -> bool:
    return isinstance(value, str) and value in allowed


def _check_card(card: dict, repo: str) -> list[str]:
    m, name = card["meta"], card["path"].name
    errs = []

    def err(field, msg):
        errs.append(f"{name}: {field}: {msg}")

    for f in REQUIRED:
        if f not in m:
            err(f, "required field is missing")
    for f in m:
        if f not in REQUIRED and f not in OPTIONAL:
            err(f, "unknown field")

    cid = m.get("id")
    if "id" in m and (not isinstance(cid, str) or not ID_RE.match(cid)):
        err("id", "use lowercase letters, digits and hyphens")
    elif isinstance(cid, str) and cid != card["path"].stem:
        err("id", f"'{cid}' differs from the file name '{card['path'].stem}'")
    if "title" in m and not (isinstance(m["title"], str) and m["title"].strip()):
        err("title", "must be a non-empty string")

    trig = m.get("triggers")
    if "triggers" in m:
        if not isinstance(trig, dict):
            err("triggers", "must be a mapping with validator / rule / pattern")
            trig = {}
        for k in trig:
            if k not in ("validator", "rule", "pattern"):
                err(f"triggers.{k}", "unknown key (use validator, rule or pattern)")
        if not any(trig.get(k) for k in ("validator", "rule", "pattern")):
            err("triggers", "give at least one of validator, rule, pattern")
        if "validator" in trig and not (_str_list(trig["validator"]) and all(CODE_RE.match(c) for c in trig["validator"])):
            err("triggers.validator", "must be a list of codes like [ANN0230]")
        if "rule" in trig and not _str_list(trig["rule"]):
            err("triggers.rule", "must be a list of rule IDs like [C07]")
        if "pattern" in trig and not (isinstance(trig["pattern"], str) and trig["pattern"].strip() or _str_list(trig["pattern"])):
            err("triggers.pattern", "must be a string or a list of strings")
        if repo == "public" and "rule" in trig:
            err("triggers.rule", "not allowed in the public repository (rule IDs are internal)")

    decision = m.get("decision")
    if "decision" in m and not _in(decision, DECISIONS):
        err("decision", f"must be one of {sorted(DECISIONS)}")

    fix = m.get("fix")
    if fix is not None:
        if not isinstance(fix, dict):
            err("fix", "must be a mapping with tool, op, args")
        else:
            if not _in(fix.get("tool"), TOOLS):
                err("fix.tool", f"must be one of {sorted(TOOLS)}")
            if not (isinstance(fix.get("op"), str) and fix["op"].strip()):
                err("fix.op", "must be a non-empty string")
            if "args" in fix and not isinstance(fix["args"], dict):
                err("fix.args", "must be a mapping")
            for k in fix:
                if k not in ("tool", "op", "args"):
                    err(f"fix.{k}", "unknown key")
    if decision == "auto":
        if not isinstance(fix, dict):
            err("fix", "required when decision is auto")
        elif not _in(fix.get("tool"), KNOWN_OPS):
            err("fix.tool", "decision auto needs ann_fix or gff_repair")
        elif not _in(fix.get("op"), KNOWN_OPS[fix["tool"]]):
            err("fix.op", f"'{fix.get('op')}' is not a {fix['tool']} operation: {sorted(KNOWN_OPS[fix['tool']])}")

    vis = m.get("visibility")
    if "visibility" in m and not _in(vis, VISIBILITY[repo]):
        err("visibility", f"must be one of {sorted(VISIBILITY[repo])} in the {repo} repository")

    if "authors" in m and not _str_list(m["authors"]):
        err("authors", "must be a list of GitHub account names")
    upd = m.get("updated")
    if "updated" in m and not (isinstance(upd, datetime.date) or isinstance(upd, str) and DATE_RE.match(upd)):
        err("updated", "must be a date YYYY-MM-DD")

    if repo == "public":
        for f in PRIVATE_ONLY:
            if f in m:
                err(f, "not allowed in the public repository")
    else:
        refs = m.get("spec_refs")
        if refs is not None:
            ok = isinstance(refs, list) and refs and all(
                isinstance(r, dict) and set(r) == {"rule", "section", "checked"}
                and isinstance(r["rule"], str) and isinstance(r["section"], str)
                and isinstance(r["checked"], str) and VERSION_RE.match(r["checked"]) for r in refs)
            if not ok:
                err("spec_refs", "must be a list of {rule, section, checked: vX.Y}")
        if "extends" in m and not (isinstance(m["extends"], str) and ID_RE.match(m["extends"])):
            err("extends", "must be a card ID")
        if "spec_proposal" in m and not isinstance(m["spec_proposal"], bool):
            err("spec_proposal", "must be true or false")

    hits = find_personal_info(card["text"])
    if hits:
        err("personal info", f"looks like personal data: {', '.join(hits)} (use example@example.org)")
    return errs


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, list):
        v = ", ".join(str(x) for x in v)
    return str(v).replace("|", "\\|").replace("\n", " ")


def render_index(cards: list[dict]) -> str:
    rows = ["| Validator | Rule | Pattern | Card | Decision | Title |", "|---|---|---|---|---|---|"]
    for c in sorted(cards, key=lambda c: str(c["id"])):
        t = c["meta"].get("triggers") if isinstance(c["meta"].get("triggers"), dict) else {}
        pattern = t.get("pattern")
        if isinstance(pattern, list):
            pattern = "; ".join(str(p) for p in pattern)
        rows.append("| " + " | ".join([
            _cell(t.get("validator")), _cell(t.get("rule")), _cell(pattern),
            f"[{c['id']}](cards/{c['id']}.md)", _cell(c["meta"].get("decision")), _cell(c["meta"].get("title")),
        ]) + " |")
    return "\n".join(rows) + "\n"


def _index_parts(skill_md: Path):
    if not skill_md.is_file():
        raise ValueError(f"{skill_md}: not found")
    text = skill_md.read_text(encoding="utf-8")
    for marker in (START, END):
        if text.count(marker) != 1:
            raise ValueError(f"{skill_md}: marker '{marker}' is missing" if marker not in text
                             else f"{skill_md}: marker '{marker}' appears more than once")
    if text.index(END) < text.index(START):
        raise ValueError(f"{skill_md}: marker '{END}' comes before '{START}'")
    head, rest = text.split(START, 1)
    current, tail = rest.split(END, 1)
    return head, current, tail


def update_index(skill_dir: Path) -> bool:
    skill_md = Path(skill_dir) / "SKILL.md"
    head, current, tail = _index_parts(skill_md)
    cards, _ = load_cards(Path(skill_dir) / "cards")
    new = "\n" + render_index(cards)
    if current == new:
        return False
    skill_md.write_text(head + START + new + END + tail, encoding="utf-8")
    return True


def check_cards(skill_dir: Path, repo: str) -> list[str]:
    if repo not in VISIBILITY:
        raise ValueError(f"repo must be 'public' or 'private', not {repo!r}")
    skill_dir = Path(skill_dir)
    cards, errors = load_cards(skill_dir / "cards")
    seen: dict[str, Path] = {}
    for c in cards:
        try:
            errors += _check_card(c, repo)
        except Exception as exc:  # a value of an unexpected type must not stop the other cards
            errors.append(f"{c['path'].name}: cannot check: {exc!r}")
        if isinstance(c["id"], str):
            if c["id"] in seen:
                errors.append(f"{c['path'].name}: id: duplicate id '{c['id']}' (also {seen[c['id']]})")
            else:
                seen[c["id"]] = c["path"]
    try:
        _, current, _ = _index_parts(skill_dir / "SKILL.md")
        if current != "\n" + render_index(cards):
            errors.append(f"SKILL.md: index is stale; run: python3 scripts/cards.py index {skill_dir}")
    except ValueError as exc:
        errors.append(f"SKILL.md: index: {exc}")
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cards.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check cards and the index")
    c.add_argument("skill_dir", type=Path)
    c.add_argument("--repo", choices=sorted(VISIBILITY), required=True)
    i = sub.add_parser("index", help="rebuild the index table in SKILL.md")
    i.add_argument("skill_dir", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "index":
        try:
            changed = update_index(args.skill_dir)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print("index updated" if changed else "index unchanged")
        return 0
    errors = check_cards(args.skill_dir, args.repo)
    for e in errors:
        print(e, file=sys.stderr)
    if not errors:
        print("cards OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
