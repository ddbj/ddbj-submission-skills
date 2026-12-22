---
name: gff-check-accessions
description: Use when a GFF3 for a DDBJ submission may carry another database's identifiers — IDs like rna-XM_…, cds-XP_…, gene-LOC…, ENSG…/ENST…, Dbxref=GeneID:… — e.g. annotation lifted over or copied from RefSeq/Ensembl/NCBI, before running gff2mss, or when a .ann note shows submitter_gene_id / submitter_transcript_id holding such accessions.
---

# Check a GFF3 for other databases' accessions

`gff2mss` copies the GFF `ID` of genes and transcripts into the flatfile `/note` (`submitter_gene_id: …, submitter_transcript_id: …`) and `Dbxref` into `/db_xref`. An accession of RefSeq, Ensembl or another database there makes the submission look like that record, or like a copy of it. Find them before converting.

## Prerequisites

`ddbj-submission-tools` with `gff_check_accessions` (`gff_check_accessions --help` works).

## Procedure

1. Work on a copy of the GFF. Run `gff_check_accessions IN.gff3 [MORE.gff3 ...] > accessions.tsv`. Exit status 0 = nothing found; 1 = see the TSV (`file, line, seqid, type, attribute, value, match, database`).
2. Summarize by attribute and database (`cut -f5,8 accessions.tsv | sort | uniq -c`), with a few example values.
3. Act per attribute:

| Found in | What it means | Do |
|---|---|---|
| `ID` | Goes into the note of every gene/mRNA/CDS | Rename all IDs with the `gff-rename-ids` skill. Mechanical; no submitter decision needed |
| `Dbxref` | Becomes `/db_xref` | Ask the submitter: is the feature really that database's record (keep), or was it only used as a source/template (remove the Dbxref)? Do not remove silently |
| `Name` | gff2mss does not write `Name`, but other tools may | Report it. If a value is meant as the gene symbol, it belongs in `gene=` after the submitter confirms |

4. Accessions in IDs or Dbxref usually mean the annotation came from that database (lift-over, copy). Ask how the annotation was made: the method belongs in ST_COMMENT (Genome-Annotation-Data) or `/inference`, and a product taken over from the source record (e.g. `uncharacterized LOC…, transcript variant X2`) needs its own fix.
5. After renaming or editing, run `gff_check_accessions` again until it exits 0 or only agreed Dbxref values remain. Then continue with `gff-to-mss`.

## Limits

- Matches IDs and Names against accession patterns (RefSeq `XM_…`, NCBI Gene `LOC…`, Ensembl `ENS…`, versioned INSDC `AB123456.1`/`BAA12345.1`, WGS `BDQV01000200`, UniProt, FlyBase, WormBase). Unversioned two-letter INSDC forms are not matched: they look like submitters' own names. Read the values; a hit can be a coincidence.
- `Note`, `product`, `protein_id` and other attributes are not checked. Look at them when IDs had hits.
- `Dbxref=taxon:…` (the organism on `region` lines) is not reported.
