---
id: assembly-gap-missing
title: Runs of N without assembly_gap (AXS5290)
triggers:
  validator: [AXS5290]
  pattern: mss_builder / gff2mss warn ">= 100 N ... no ASSEMBLY_GAP"; check.assembly_gap lists MISSING runs
decision: submitter
fix:
  tool: python -m ddbj_submission_tools.nuc.fix.assembly_gap
  op: add assembly_gap for the runs of N that have none
visibility: public
authors: [nigyta]
updated: 2026-11-22
---

## How to check

1. ddbj-validator reports AXS5290 (warning) for each run of 100 or more N that no `gap` or `assembly_gap` feature covers. The count is the number of N runs, not of sequences.
2. Run `python -m ddbj_submission_tools.nuc.check.assembly_gap NAME.ann NAME.fasta` (ddbj-submission-tools 0.3.0 or later). It counts the runs of N by length, lists the runs without a feature (`MISSING`), checks the existing gap features, and suggests `estimated_length`:
   - most lengths are multiples of 100 (e.g. all 100 N): a scaffolder put in gaps of unknown length → `unknown`
   - the lengths vary: they were estimated → `known`

## How to fix

`gap_type` and `linkage_evidence` describe how the pieces were joined; only the submitter knows them. Propose to the submitter, with the length table from step 2: "`estimated_length` <suggestion>, `gap_type` within scaffold, `linkage_evidence` ?" and ask for the evidence (e.g. `paired-ends`, `align genus`, `proximity ligation`). Do not guess it.

After the submitter answers:
- **The `.ann` was made by a tool from a common JSON** (mss_builder, gff2mss, ...): add ASSEMBLY_GAP to the common JSON with those values and build the `.ann` again.
- **Otherwise**: `python -m ddbj_submission_tools.nuc.fix.assembly_gap NAME.ann NAME.fasta --linkage-evidence <evidence> [--gap-type ...] [--estimated-length known|unknown] --outdir fixed` (try `--dry-run` first). It adds only the missing features, at the end of each entry; other lines stay as they are. Validate again.

Gap features the check reports as wrong (location not one run of N, invalid `gap_type` or `linkage_evidence`) are not changed by the fix script: correct them by hand with the submitter.

## Example

A WGS submission of 29 sequences had 235 runs of N, giving 235 AXS5290. The submitter gave the gap type and linkage evidence, and the files were rebuilt with ASSEMBLY_GAP.

## Exceptions

Runs shorter than 100 N are not reported by the validator; the check counts runs of 10 N or more (`--min-gap-length`).
