---
name: gff-rename-ids
description: Use when GFF3 files from several annotation tools (gene predictor, tRNAscan-SE, barrnap, Infernal, ...) must be merged into one for a DDBJ submission, when IDs collide between files (gene1 in two files), or when GFF IDs hold another database's accessions or are otherwise unsuitable — to give every feature a systematic ID like chr1_gene12-mRNA2-exon3 with gff_rename_ids.
---

# Merge GFF3 files and rename IDs systematically

`gff_rename_ids` reads each GFF3 on its own, merges them and gives every feature a new ID. Concatenating files by hand is wrong: the GFF parser joins rows that share an ID, so `gene1` from two tools becomes one broken feature.

| Feature | New ID | Numbering |
|---|---|---|
| top level (gene, or a parentless rRNA, repeat_region, ...) | `chr1_gene12`, `chr1_rRNA3` | per seqid and type, coordinate order over all files |
| below a parent (mRNA, tRNA, exon, UTR, ...) | `chr1_gene12-mRNA2`, `chr1_gene12-mRNA2-exon3` | per parent and type, transcription order (on the minus strand the highest coordinate is 1) |
| CDS | `chr1_gene12-mRNA2-CDS1` | every CDS row of one parent shares one ID: they are one joined CDS in the flatfile |

Only `ID`, `Parent` and `Derives_from` change. The structure, row content and other attributes stay as they are.

## Prerequisites

`ddbj-submission-tools` with `gff_rename_ids` (`gff_rename_ids --help` works).

## Procedure

1. Copy the inputs into a work directory. Check that every file uses the FASTA sequence names as seqids (`cut -f1 X.gff3 | sort -u` vs `grep '>' genome.fa`); the seqid becomes the ID prefix.
2. Raw gene-predictor output: convert each file first with `gff_from_tool <tool> IN --out std.gff3` (see `gff-to-mss`). Inputs must be GFF3 with ID/Parent, not GTF.
3. Rename and merge: `gff_rename_ids --gff std.gff3 trna.gff3 rrna.gff3 --out merged.gff3 --map id_map.tsv`.
4. Check the result: `gff_check_accessions merged.gff3` (skill `gff-check-accessions`) and look at a few genes in `merged.gff3`.
5. Continue with `gff-to-mss` from the normalize step, using `merged.gff3`.
6. Give the submitter `id_map.tsv` (`new_id, old_id, file, type, seqid, start, end`) so they can trace the new IDs — which appear in the flatfile notes — back to their own data. Features without an ID have an empty `old_id`.

## Common mistakes

| Mistake | Instead |
|---|---|
| `cat a.gff3 b.gff3 > merged.gff3`, then normalize | Pass all files to `gff_rename_ids --gff` |
| Renaming after `gff2mss` by editing the `.ann` | Rename the GFF and convert again |
| Expecting duplicate genes (same locus from two tools) to be merged | Each input feature keeps its own ID; overlapping loci are handled by `gff_normalize` options or a decision with the submitter |
| Dropping `id_map.tsv` | Keep it with the submission files |
