---
name: validate-mss
description: Use when checking DDBJ MSS submission files (.ann + FASTA) before submission with ddbj-validator — e.g. output of mss_builder, gff2mss, egapx2mss, tsa2mss or DFAST — reading validation_report.json, explaining ANN error or warning codes, or when ddbj-validator crashes with EOFError or shows no options for `--help`.
---

# Validate DDBJ MSS files with ddbj-validator

Run ddbj-validator in the public mode (`-n`), read its reports, and tell the submitter what must be fixed, separating what the validator said from your own interpretation.

## Prerequisites

ddbj-validator (https://github.com/ddbj/ddbj-validator), either:

- container: `ghcr.io/ddbj/ddbj-validator:latest` (or a version tag) with podman or docker, or
- pip install as described in its README (then run `ddbj-validator ...` directly).

Use only an installation the submitter has. Do not look for site-specific installs.

## Check the file format first

The validator quietly "cleans up" BOM, CRLF line endings, quotes around values and surrounding spaces (ANN0180), and it cannot read some bad bytes. Look at the files before the validator does, so that the file you checked is the file that is registered. With ddbj-submission-tools (the version that has `check.file_format`):

```bash
ddbj-tools-python -m ddbj_submission_tools.nuc.check.file_format NAME.ann NAME.fasta     # report
ddbj-tools-python -m ddbj_submission_tools.nuc.fix.file_format NAME.ann NAME.fasta --outdir fixed/   # repair copies
```

| Found | Meaning | `fix.file_format` |
|---|---|---|
| BOM, CRLF / CR | invisible bytes; LF is expected | repairs |
| value in `"..."`, spaces around a value | MSS values are written without quotes | repairs |
| UTF-16, bytes that are not UTF-8, non-ASCII characters | DDBJ flat files are 7-bit ASCII | reports only: ask the submitter which characters were meant |
| a single stray `"` | may be part of the value | reports only |

`fix.file_format` takes `--dry-run`, `--outdir DIR` or `--in-place` (keeps `NAME.ann.orig`). It changes only those bytes, never a value otherwise. Run it on a copy of what the submitter sent, tell the submitter what it changed, and use the repaired copy for the steps below.

## Run

The input directory holds `.ann` + FASTA pairs with the same base name (`NAME.ann`, `NAME.fasta` or `NAME.fa`).

```bash
# container (the image's entrypoint is ddbj-validator; start with the subcommand)
podman run --rm -v "$PWD:/data:Z" -w /data ghcr.io/ddbj/ddbj-validator:latest \
    ddbj submission -o validation -n -f -j 1 --json </dev/null
# pip install
ddbj-validator ddbj submission -o validation -n -f -j 1 --json </dev/null
```

| Option | Meaning |
|---|---|
| `ddbj` | subcommand for MSS `.ann` + FASTA |
| `submission` | input directory (positional), relative to the mounted `/data` |
| `-o validation` | output directory |
| `-n` | public mode: uses the NCBI API (e.g. organism names against NCBI Taxonomy) and skips rules that need DDBJ-internal databases — BioProject/BioSample/SRA IDs and their links are **not** checked. Needs internet access |
| `-l` | fully offline: also skips the NCBI checks. Use only without internet |
| `-f` | apply automatic fixes without the interactive prompt (without it, a non-interactive shell crashes with `EOFError`) |
| `-j 1` | one worker (for `ddbj`, `-j` is the number of workers, not JSON) |
| `--json` | write the report as `reports/validation_report.json` instead of the text reports |

`--help` inside the container may not list these options; this table is enough. Genomes of hundreds of Mb or more take a long time: run in the background and wait for it to finish; a killed run leaves a truncated `fixed/` file.

## Read the results

- `validation/reports/validation_report.json`: `messages` holds one object per finding: `id` (code), `level` (`error` / `warning` / `info`), `message`, `file`, `entry`, `feature_type`, `location`, `line_number` (line in the `.ann`). Count by `id` and `level` for the overview. `file` may carry a directory (`submission/NAME.ann`); compare base names.
- `validation/fixed/`: the auto-fixed files. The reports describe the **input**, not `fixed/`. If `diff` shows real changes (not only lower-case sequence), run the validator again on `fixed/` and report that result too.
- `validation/aa/`: CDS translations; useful to check frames and stops.

`ann_fix --ann submission/NAME.ann --report validation/reports/validation_report.json --detect --json` (ddbj-submission-tools 0.1.4 or later; in the container: `podman run --rm -v "$PWD:/data:Z" -w /data ghcr.io/ddbj/ddbj-submission-tools:0.1.4 ann_fix ...`) groups the findings by code with the affected features. `default=none` means ann_fix has no operation for that code. Its suggested default operation per code is only a suggestion: check it against the actual features before repeating it.

For each finding, look its code up in the `submission-cards` skill first; when a card exists, follow its decision.

## Checks the validator does not make

ddbj-submission-tools 0.3.0 or later has single-purpose scripts. Run them with `python -m ddbj_submission_tools.nuc.check.<name>` (with the plugin: `ddbj-tools-python -m ...`; `--help` for the arguments):

| Script | Use when |
|---|---|
| `check.assembly_gap ANN FASTA` | The FASTA has runs of N (AXS5290, or a genome assembly). Shows the gap lengths and suggests `estimated_length`; see the card `assembly-gap-missing` |
| `check.mat_peptide` | The `.ann` has mat_peptide features |
| `check.short_complete_cds` | Short complete CDS may be fragments |
| `check.strain --coll-dump coll_dump.txt` | A strain starts with a culture collection code (NCBI `pub/taxonomy/coll_dump.txt`) |
| `check.rrna` / `check.trna` | rRNA / tRNA names |
| `check.file_format` | Encoding, line endings, quotes and spaces (see above) |

They report; they change nothing. Fixes that need the submitter's decision follow the cards.

## Report to the submitter

1. **Errors** (must be fixed before submission), each with the code, the line, and which input file to change (common JSON, GFF, TOML, FASTA). When the files were made with a tool and its inputs are available, fix the inputs and regenerate. Edit the `.ann` itself only when there are no such inputs, and only with the submitter's agreement.
2. **Warnings**, grouped by code, with what they mean. Mention info-level findings only when they need the submitter's attention.
3. **Your interpretation**, labeled as such (e.g. "these two genes look like isoforms"). Biological changes — deleting features, marking locations artificial, merging genes — happen only after the submitter decides.
4. What was not checked: with `-n`, that the BioProject/BioSample/SRA IDs are registered and linked (DDBJ checks them on submission); with `-l`, also the NCBI checks.

## Common mistakes

| Mistake | Instead |
|---|---|
| Omitting `-n` (default mode expects DDBJ-internal databases) | Always `-n`; `-l` only when offline |
| Omitting `-f` in an agent shell | `-f` and `</dev/null` |
| Looking for `validation_report_summary.txt` after `--json` | `--json` writes only `validation_report.json`; summarize it by `id` |
| Treating `fixed/` as validated | Re-run on `fixed/` when it differs |
| Saying the IDs were verified | `-n` does not check BioProject/BioSample/SRA IDs; say so |
| Applying `ann_fix --apply` with `drop` or other content changes on your own | Show the options; apply only what the submitter chose |
