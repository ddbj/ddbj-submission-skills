import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cards  # noqa: E402
from cards import check_cards, find_personal_info, load_cards, render_index, update_index  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"


class SkillDir:
    """Copy of the good fixture in a temp dir; index refreshed."""

    def __init__(self, refresh=True):
        self.tmp = tempfile.mkdtemp()
        self.dir = Path(self.tmp) / "skill"
        shutil.copytree(FIX / "good", self.dir)
        if refresh:
            update_index(self.dir)

    def card(self, name):
        return self.dir / "cards" / f"{name}.md"

    def write(self, name, text, refresh=True):
        self.card(name).write_text(text, encoding="utf-8")
        if refresh:
            try:
                update_index(self.dir)
            except Exception:
                pass

    def edit(self, name, old, new):
        p = self.card(name)
        t = p.read_text(encoding="utf-8")
        assert old in t, (old, name)
        self.write(name, t.replace(old, new))

    def cleanup(self):
        shutil.rmtree(self.tmp)


class Base(unittest.TestCase):
    def setUp(self):
        self.s = SkillDir()
        self.addCleanup(self.s.cleanup)

    def errors(self, repo="private"):
        return check_cards(self.s.dir, repo)

    def assertError(self, *needles, repo="private"):
        errs = self.errors(repo)
        self.assertTrue(any(all(n in e for n in needles) for e in errs), (needles, errs))


class TestCheck(Base):
    def test_valid_fixture_has_no_errors(self):
        self.assertEqual(self.errors(), [])

    def test_id_must_match_filename(self):
        self.s.edit("fake-submitter", "id: fake-submitter", "id: other-name")
        self.assertError("fake-submitter", "id")

    def test_duplicate_id_reported(self):
        text = self.s.card("fake-submitter").read_text(encoding="utf-8")
        (self.s.dir / "cards" / "fake-submitter-copy.md").write_text(text, encoding="utf-8")
        self.assertError("fake-submitter", "duplicate")

    def test_auto_needs_known_op(self):
        self.s.edit("fake-auto-misc", "op: misc", "op: fix-it")
        self.assertError("fake-auto-misc", "fix.op")

    def test_auto_requires_fix(self):
        self.s.edit("fake-auto-misc", "fix:\n  tool: ann_fix\n  op: misc\n", "")
        self.assertError("fake-auto-misc", "fix")

    def test_auto_rejects_regenerate(self):
        self.s.edit("fake-auto-misc", "tool: ann_fix", "tool: regenerate")
        self.assertError("fake-auto-misc", "fix.tool")

    def test_gff_repair_op_accepted(self):
        self.s.edit("fake-auto-misc", "tool: ann_fix\n  op: misc", "tool: gff_repair\n  op: add-inference")
        self.assertEqual(self.errors(), [])

    def test_script_tool_accepted_for_submitter_cards(self):
        self.s.edit("fake-submitter", "decision: submitter\n",
                    "decision: submitter\nfix:\n  tool: script\n  op: nuc.fix.assembly_gap\n")
        self.assertEqual(self.errors(), [])

    def test_ann_fix_collapse_repeats_accepted(self):
        self.s.edit("fake-auto-misc", "op: misc", "op: collapse-repeats")
        self.assertEqual(self.errors(), [])

    def test_validator_must_be_list_of_codes(self):
        self.s.edit("fake-auto-misc", "validator: [ANN4300]", "validator: ANN4300")
        self.assertError("fake-auto-misc", "triggers.validator")

    def test_validator_code_shape(self):
        self.s.edit("fake-auto-misc", "validator: [ANN4300]", "validator: [ann4300]")
        self.assertError("fake-auto-misc", "triggers.validator")

    def test_triggers_need_one_kind(self):
        self.s.edit("fake-auto-misc", "triggers:\n  validator: [ANN4300]", "triggers: {}")
        self.assertError("fake-auto-misc", "triggers")

    def test_missing_required_field(self):
        self.s.edit("fake-submitter", "title: Ask the submitter for the gap evidence\n", "")
        self.assertError("fake-submitter", "title")

    def test_bad_decision(self):
        self.s.edit("fake-submitter", "decision: submitter", "decision: maybe")
        self.assertError("fake-submitter", "decision")

    def test_broken_yaml_reported_others_still_checked(self):
        self.s.write("fake-broken", "---\nid: [unclosed\n---\nbody\n")
        self.s.edit("fake-submitter", "decision: submitter", "decision: maybe")
        errs = self.errors()
        self.assertTrue(any("fake-broken" in e for e in errs), errs)
        self.assertTrue(any("fake-submitter" in e and "decision" in e for e in errs), errs)

    def test_no_front_matter_reported(self):
        self.s.write("fake-plain", "just text\n")
        self.assertError("fake-plain", "front matter")

    def test_bad_spec_refs(self):
        self.s.edit("fake-submitter", "visibility: internal",
                    "visibility: internal\nspec_refs: [{rule: C07, section: x, checked: latest}]")
        self.assertError("fake-submitter", "spec_refs")

    def test_good_spec_refs(self):
        self.s.edit("fake-submitter", "visibility: internal",
                    "visibility: internal\nspec_refs: [{rule: C07, section: x, checked: v1.65}]")
        self.assertEqual(self.errors(), [])

    def test_public_rejects_private_fields(self):
        for extra in ("spec_refs: [{rule: C07, section: x, checked: v1.65}]",
                      "extends: other-card", "spec_proposal: true"):
            with self.subTest(extra=extra):
                s = SkillDir()
                self.addCleanup(s.cleanup)
                s.edit("fake-submitter", "visibility: internal", "visibility: public\n" + extra)
                s.edit("fake-auto-misc", "visibility: public-candidate", "visibility: public")
                errs = check_cards(s.dir, "public")
                self.assertTrue(any("fake-submitter" in e for e in errs), errs)

    def test_public_rejects_rule_trigger(self):
        self.s.edit("fake-submitter", "visibility: internal", "visibility: public")
        self.s.edit("fake-auto-misc", "visibility: public-candidate", "visibility: public")
        self.assertEqual(self.errors("public"), [])
        self.s.edit("fake-submitter", "validator: [AXS5290]", "validator: [AXS5290]\n  rule: [C07]")
        self.assertError("fake-submitter", "triggers.rule", repo="public")

    def test_public_requires_visibility_public(self):
        self.assertError("fake-submitter", "visibility", repo="public")

    def test_private_rejects_visibility_public(self):
        self.s.edit("fake-submitter", "visibility: internal", "visibility: public")
        self.assertError("fake-submitter", "visibility")

    def test_personal_info_in_card_reported(self):
        self.s.edit("fake-submitter", "example@example.org", "taro@uni.ac.jp")
        self.assertError("fake-submitter", "personal")


    def test_unhashable_values_reported_not_crash(self):
        for old, new in (("decision: auto", "decision: [auto]"),
                         ("visibility: public-candidate", "visibility: [internal]"),
                         ("tool: ann_fix", "tool: [ann_fix]"),
                         ("op: misc", "op: [misc]")):
            with self.subTest(new=new):
                s = SkillDir()
                self.addCleanup(s.cleanup)
                s.edit("fake-auto-misc", old, new)
                errs = check_cards(s.dir, "private")
                self.assertTrue(any("fake-auto-misc" in e for e in errs), errs)

    def test_impossible_date_reported_others_still_checked(self):
        self.s.edit("fake-auto-misc", "updated: 2026-11-18", "updated: 2026-02-30")
        self.s.edit("fake-submitter", "decision: submitter", "decision: maybe")
        errs = self.errors()
        self.assertTrue(any("fake-auto-misc" in e for e in errs), errs)
        self.assertTrue(any("fake-submitter" in e and "decision" in e for e in errs), errs)

    def test_non_utf8_card_reported(self):
        self.s.card("fake-latin1").write_bytes("---\nid: caf\xe9\n---\n".encode("latin-1"))
        self.assertError("fake-latin1", "UTF-8")


class TestPersonalInfo(unittest.TestCase):
    def test_example_address_ok(self):
        self.assertEqual(find_personal_info("mail example@example.org or a@example.com"), [])

    def test_example_address_in_japanese_text_ok(self):
        self.assertEqual(find_personal_info("連絡はexample@example.orgまで"), [])

    def test_real_address_flagged(self):
        self.assertTrue(find_personal_info("taro@uni.ac.jp"))

    def test_phone_flagged(self):
        self.assertTrue(find_personal_info("tel +81-55-981-0000"))
        self.assertTrue(find_personal_info("fax 03-1234-5678"))

    def test_location_not_phone(self):
        self.assertEqual(find_personal_info("join(1..1234,2000..3456) 2026-11-18 ANN4300"), [])

    def test_space_separated_numbers_not_phone(self):
        self.assertEqual(find_personal_info("contig lengths 120 4500 33000 120000"), [])
        self.assertEqual(find_personal_info("0 100 200 300"), [])

    def test_space_separated_phone_flagged(self):
        self.assertTrue(find_personal_info("tel 03 1234 5678"))
        self.assertTrue(find_personal_info("tel +81 55 981 0000"))
        self.assertTrue(find_personal_info("tel (055) 981 0000"))


class TestIndex(unittest.TestCase):
    def setUp(self):
        self.s = SkillDir(refresh=False)
        self.addCleanup(self.s.cleanup)

    def test_index_lists_card_link_and_codes(self):
        loaded, errs = load_cards(self.s.dir / "cards")
        self.assertEqual(errs, [])
        text = render_index(loaded)
        self.assertIn("[fake-auto-misc](cards/fake-auto-misc.md)", text)
        self.assertIn("ANN4300", text)
        self.assertIn("auto", text)

    def test_update_index_only_between_markers(self):
        skill = self.s.dir / "SKILL.md"
        before = skill.read_text(encoding="utf-8")
        self.assertTrue(update_index(self.s.dir))
        after = skill.read_text(encoding="utf-8")
        head = before.split("<!-- cards-index:start -->")[0]
        self.assertTrue(after.startswith(head))
        self.assertIn("fake-submitter", after)
        self.assertFalse(update_index(self.s.dir))

    def test_missing_marker_raises(self):
        skill = self.s.dir / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8").replace("<!-- cards-index:end -->\n", ""), encoding="utf-8")
        with self.assertRaises(ValueError) as cm:
            update_index(self.s.dir)
        self.assertIn("cards-index:end", str(cm.exception))

    def test_markers_in_wrong_order_raise(self):
        skill = self.s.dir / "SKILL.md"
        t = skill.read_text(encoding="utf-8")
        t = t.replace("<!-- cards-index:start -->", "@@S@@").replace("<!-- cards-index:end -->", "<!-- cards-index:start -->")
        skill.write_text(t.replace("@@S@@", "<!-- cards-index:end -->"), encoding="utf-8")
        with self.assertRaises(ValueError) as cm:
            update_index(self.s.dir)
        self.assertIn("before", str(cm.exception))

    def test_missing_skill_md_is_a_check_error(self):
        (self.s.dir / "SKILL.md").unlink()
        errs = check_cards(self.s.dir, "private")
        self.assertTrue(any("SKILL.md" in e and "not found" in e for e in errs), errs)
        with self.assertRaises(ValueError):
            update_index(self.s.dir)

    def test_card_in_subdirectory_reported_not_indexed(self):
        sub = self.s.dir / "cards" / "drafts"
        sub.mkdir()
        (sub / "x.md").write_text((self.s.dir / "cards" / "fake-submitter.md").read_text(encoding="utf-8"), encoding="utf-8")
        loaded, errs = load_cards(self.s.dir / "cards")
        self.assertEqual(sorted(c["id"] for c in loaded), ["fake-auto-misc", "fake-submitter"])
        self.assertTrue(any("drafts/x.md" in e and "directly" in e for e in errs), errs)

    def test_stale_index_is_a_check_error(self):
        errs = check_cards(self.s.dir, "private")
        self.assertTrue(any("index" in e for e in errs), errs)

    def test_cli_check_exit_codes(self):
        update_index(self.s.dir)
        self.assertEqual(cards.main(["check", str(self.s.dir), "--repo", "private"]), 0)
        self.assertEqual(cards.main(["check", str(self.s.dir), "--repo", "public"]), 1)


if __name__ == "__main__":
    unittest.main()
