---
id: short-sequences
title: Sequences shorter than the minimum length for the submission type (ANN5045 and others)
triggers:
  validator: [ANN5045, SEQ5040]
  pattern: a sequence is shorter than the minimum for the submission type (1,000 bp for genome sequences, 200 bp for other general submissions)
decision: submitter
fix:
  tool: ann_fix
  op: count with --short-seqs; remove with --drop-short when you decide to
visibility: public
authors: [nigyta]
updated: 2026-11-19
---

## How to check

1. The minimum length depends on the submission type:
   - genome sequences: 1,000 bp. ddbj-validator reports ANN5045 (error) for WGS of eukaryotes and prokaryotes, the case it can recognize from the `.ann`; other genome submissions use the same length.
   - other general submissions: 200 bp. The validator does not check this length.
   - Both allow shorter sequences when there is a reason (e.g. a complete tRNA or microRNA).
   - Any sequence shorter than 100 bp gets SEQ5040 (warning), whatever the submission type.
2. Run `ann_fix --ann NAME.ann --fasta NAME.fasta --short-seqs --min-length N` (ddbj-submission-tools 0.1.5 or later; default 1000). It reports the number and lengths of the short sequences, their share of the assembly, and the features that removing them would lose. With 1000, the count matches ANN5045.
3. A tRNA listed under "every copy on a short sequence" disappears from the genome if those sequences are removed. Often this is the tRNA-Ile / tRNA-Ala pair between the 16S and 23S rRNA, cut away from the rRNA operon in a short-read assembly.

## How to fix

Decide whether to remove the short sequences, and below which length (`--min-length`). If you remove them, run `ann_fix --ann NAME.ann --fasta NAME.fasta --drop-short [--min-length N] --out NAME.ann --fasta-out NAME.fasta`; it removes them from both the `.ann` and the FASTA. Then run ddbj-validator again.

## Example

A bacterial WGS assembly had 17 of 32 sequences between 405 and 994 bp (0.3% of the assembly). Removing them lost two tRNAs and one misc_feature, and every copy of tRNA-Ile. After `--drop-short`, ddbj-validator reported no errors.

## Exceptions

- If you need to keep short sequences, give DDBJ the reason when you submit. Shorter sequences are accepted when there is a reason.
