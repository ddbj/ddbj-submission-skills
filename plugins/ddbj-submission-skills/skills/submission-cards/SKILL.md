---
name: submission-cards
description: Use when deciding how to handle a ddbj-validator finding (ANN/AXS/... code) or a problem in DDBJ MSS submission files (.ann + FASTA, common JSON, GFF) — before fixing, ignoring or asking the submitter about it — or when asked how DDBJ curators handle a specific code.
---

# Submission cards

A card is DDBJ curators' known way to check and fix one finding. Look the finding up here before deciding what to do about it.

1. Find the finding's code (e.g. `AXS5290`) in the **Validator** column, or a matching **Pattern**. No row: there is no card; go on with the skill you were using.
2. Read the card file. Do what its **How to check** says before acting.
3. Follow its `decision`:

| decision | Meaning |
|---|---|
| `auto` | Safe to fix with the tool operation in `fix` (still show the change) |
| `submitter` | Only the submitter can answer: ask; do not guess a value |
| `curator` | Needs a judgment: explain the options and let the submitter choose |
| `ignore` | A known false positive under the card's condition: check the condition, then say why it is ignored |

4. When you report, name the card ID you followed.

## Index

<!-- cards-index:start -->
| Validator | Rule | Pattern | Card | Decision | Title |
|---|---|---|---|---|---|
| AXS5290 |  | mss_builder / gff2mss warn ">= 100 N ... no ASSEMBLY_GAP"; check.assembly_gap lists MISSING runs | [assembly-gap-missing](cards/assembly-gap-missing.md) | submitter | Runs of N without assembly_gap (AXS5290) |
|  |  | a eukaryotic nuclear genome converted from GFF has exon / intron / 5'UTR / 3'UTR features in addition to mRNA and CDS | [derivable-features](cards/derivable-features.md) | submitter | exon, intron and UTR features derivable from mRNA and CDS (eukaryotic genome) |
| ANN0870, ANN3050 |  | the ST_COMMENT of a GNM (complete genome, not WGS) has no tagset_id | [gnm-tagset-id](cards/gnm-tagset-id.md) | submitter | No tagset_id in ST_COMMENT of a complete genome (GNM) (ANN0870 / ANN3050) |
| ANN0120, ANN0645 |  | the same entry name (e.g. COMMON) or the name of a feature written once per entry (KEYWORD, SUBMITTER, ...) is repeated on the following rows | [repeated-entry-feature-names](cards/repeated-entry-feature-names.md) | auto | Entry or feature names repeated on following rows (ANN0120 / ANN0645) |
| ANN5045, SEQ5040 |  | a sequence is shorter than the minimum for the submission type (1,000 bp for genome sequences, 200 bp for other general submissions) | [short-sequences](cards/short-sequences.md) | submitter | Sequences shorter than the minimum length for the submission type (ANN5045 and others) |
<!-- cards-index:end -->
