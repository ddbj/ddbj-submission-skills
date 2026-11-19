---
id: assembly-gap-missing
title: Runs of 100 or more N without assembly_gap (AXS5290)
triggers:
  validator: [AXS5290]
  pattern: mss_builder / gff2mss warn ">= 100 N ... no ASSEMBLY_GAP"
decision: submitter
fix:
  tool: edit
  op: ASSEMBLY_GAP in the common JSON
visibility: public
authors: [nigyta]
updated: 2026-11-19
---

## How to check

1. ddbj-validator reports AXS5290 (warning) for each run of 100 or more N that no `gap` or `assembly_gap` feature covers. The count is the number of N runs, not of sequences. Count the runs of 100+ N in the FASTA and compare.
2. Check that the common JSON has no ASSEMBLY_GAP. ddbj-submission-tools 0.1.3 or later warns about this when it builds the `.ann`.

## How to fix

Only you know how the pieces were joined. Add ASSEMBLY_GAP to the common JSON with `gap_type` and `linkage_evidence` (e.g. `paired-ends`, `align genus`, `unspecified`) and build the `.ann` again with the tool. Do not guess the values.

## Example

A WGS submission of 29 sequences had 235 runs of N, giving 235 AXS5290. The submitter gave the gap type and linkage evidence, and the files were rebuilt with ASSEMBLY_GAP.

## Exceptions

Runs shorter than 100 N are not reported by the tool or the validator.
