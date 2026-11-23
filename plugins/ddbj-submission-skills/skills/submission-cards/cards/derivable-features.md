---
id: derivable-features
title: exon, intron and UTR features derivable from mRNA and CDS (eukaryotic genome)
triggers:
  pattern: a eukaryotic nuclear genome converted from GFF has exon / intron / 5'UTR / 3'UTR features in addition to mRNA and CDS
decision: submitter
fix:
  tool: script
  op: nuc.fix.derivable_features
visibility: public
authors: [nigyta]
updated: 2026-11-23
---

## How to check

1. This card is for genome submissions of eukaryotes (nuclear genome). It does not apply to:
   - viruses and organelles (mitochondrion, plastid): their transcripts are often unusual, so keep the features
   - submissions of single genes or gene clusters, and genes with unusual structure: the parts are often written on purpose
2. exon, intron, 5'UTR and 3'UTR are not required when the mRNA and its CDS are written: the mRNA's spans are the exons, the spaces between them are the introns, and the parts of the mRNA outside the CDS are the UTRs. They are not wrong either. They usually appear because a GFF was converted feature by feature.
3. Run `python -m ddbj_submission_tools.nuc.fix.derivable_features NAME.ann --dry-run > derivable.tsv` (ddbj-submission-tools 0.7.0 or later). Each exon, intron and UTR gets `drop` or `keep` with a reason. A feature is dropped only when it lies inside an exon (intron: between two exons) of an mRNA on the same strand (UTR: an mRNA with a CDS), and has no qualifier besides `gene`, `gene_synonym`, `locus_tag`, `number` and `inference`. Organelle and virus entries are skipped.
4. Read the `keep` rows:
   - `has note` (or another qualifier): check the values. A converter's leftover such as `note=source:AUGUSTUS` on every feature is not information; `--allow-qualifier note` lets those go. A note written by a person is a reason to keep the feature.
   - `not within an mRNA exon/intron`: the feature belongs to a gene without mRNA (e.g. ncRNA exons), or does not match the mRNA, e.g. a UTR written as one span across an intron. The latter is an error in the feature itself; fix it or drop it with the submitter.

## How to fix

Ask the submitter first: "These N exon/intron/UTR features can be derived from the mRNA and CDS and are not required. Remove them?" Keeping them is also acceptable. Apply only after they agree:

- **The `.ann` was made from a GFF** (gff2mss): drop the features from the GFF (or the conversion settings) and convert again.
- **Otherwise**: `python -m ddbj_submission_tools.nuc.fix.derivable_features NAME.ann --outdir fixed` (`--keys exon,intron` to drop only some kinds). Other lines stay as they are. Validate again.
- **The submitter wants none of these features**, including the `keep` rows (e.g. introns next to misc_RNA instead of mRNA, UTRs that do not match the mRNA): add `--all`. It drops every exon, intron and UTR of the entry, derivable or not; organelle and virus entries are still skipped. Show the `keep` rows to the submitter before using it.

## Example

A eukaryotic genome converted from a gene predictor's GFF had a 5'UTR and a 3'UTR for most genes next to the mRNA and CDS; the submitter agreed to remove them.

## Exceptions

Viruses, organelles, single-gene or gene-cluster submissions, and genes described with unusual structure (e.g. a feature with a note on purpose): keep the features.
