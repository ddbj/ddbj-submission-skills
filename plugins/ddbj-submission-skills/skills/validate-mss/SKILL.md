---
name: validate-mss
description: Use when checking DDBJ MSS submission files (.ann + FASTA) before submission with ddbj-validator — e.g. output of mss_builder, gff2mss, egapx2mss, tsa2mss or DFAST — reading validation_report_summary.txt / validation_report_details.txt, explaining ANN error or warning codes, or when ddbj-validator crashes with EOFError or shows no options for `--help`.
---

# Validate DDBJ MSS files with ddbj-validator

Run ddbj-validator in the public mode (`-n`), read its reports, and tell the submitter what must be fixed, separating what the validator said from your own interpretation.

## Prerequisites

ddbj-validator (https://github.com/ddbj/ddbj-validator), either:

- container: `ghcr.io/ddbj/ddbj-validator:latest` (or a version tag) with podman or docker, or
- pip install as described in its README (then run `ddbj-validator ...` directly).

Use only an installation the submitter has. Do not look for site-specific installs.

## Run

The input directory holds `.ann` + FASTA pairs with the same base name (`NAME.ann`, `NAME.fasta` or `NAME.fa`).

```bash
# container (the image's entrypoint is ddbj-validator; start with the subcommand)
podman run --rm -v "$PWD:/data:Z" -w /data ghcr.io/ddbj/ddbj-validator:latest \
    ddbj submission -o validation -n -f -j 1 </dev/null
# pip install
ddbj-validator ddbj submission -o validation -n -f -j 1 </dev/null
```

| Option | Meaning |
|---|---|
| `ddbj` | subcommand for MSS `.ann` + FASTA |
| `submission` | input directory (positional), relative to the mounted `/data` |
| `-o validation` | output directory |
| `-n` | public mode: uses the NCBI API (e.g. organism names against NCBI Taxonomy) and skips rules that need DDBJ-internal databases — BioProject/BioSample/SRA IDs and their links are **not** checked. Needs internet access |
| `-l` | fully offline: also skips the NCBI checks. Use only without internet |
| `-f` | apply automatic fixes without the interactive prompt (without it, a non-interactive shell crashes with `EOFError`) |
| `-j 1` | one worker |

`--help` inside the container may not list these options; this table is enough. Genomes of hundreds of Mb or more take a long time: run in the background and wait for it to finish; a killed run leaves a truncated `fixed/` file.

## Read the results

- `validation/reports/validation_report_summary.txt`: counts per code (`ANNxxxx:ERR|WAR|INFO:...`).
- `validation/reports/validation_report_details.txt`: one line per finding, with `.ann` line numbers.
- `validation/fixed/`: the auto-fixed files. The reports describe the **input**, not `fixed/`. If `diff` shows real changes (not only lower-case sequence), run the validator again on `fixed/` and report that result too.
- `validation/aa/`: CDS translations; useful to check frames and stops.

`ann_fix --ann NAME.ann --report validation/reports/validation_report_details.txt --detect --json` groups the findings by code with the affected features. Its suggested default operation per code is only a suggestion (and may be written in Japanese): check it against the actual features before repeating it, and translate it for the submitter.

For each finding, look its code up in the `submission-cards` skill first; when a card exists, follow its decision.

## Report to the submitter

1. **Errors** (must be fixed before submission), each with the code, the line, and which input file to change (common JSON, GFF, TOML, FASTA). When the files were made with a tool and its inputs are available, fix the inputs and regenerate. Edit the `.ann` itself only when there are no such inputs, and only with the submitter's agreement.
2. **Warnings**, grouped by code, with what they mean.
3. **Your interpretation**, labeled as such (e.g. "these two genes look like isoforms"). Biological changes — deleting features, marking locations artificial, merging genes — happen only after the submitter decides.
4. What was not checked: with `-n`, that the BioProject/BioSample/SRA IDs are registered and linked (DDBJ checks them on submission); with `-l`, also the NCBI checks.

## Common mistakes

| Mistake | Instead |
|---|---|
| Omitting `-n` (default mode expects DDBJ-internal databases) | Always `-n`; `-l` only when offline |
| Omitting `-f` in an agent shell | `-f` and `</dev/null` |
| Treating `fixed/` as validated | Re-run on `fixed/` when it differs |
| Saying the IDs were verified | `-n` does not check BioProject/BioSample/SRA IDs; say so |
| Applying `ann_fix --apply` with `drop` or other content changes on your own | Show the options; apply only what the submitter chose |
