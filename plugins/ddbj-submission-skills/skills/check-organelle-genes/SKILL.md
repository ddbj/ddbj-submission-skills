---
name: check-organelle-genes
description: Use when DDBJ MSS submission files (.ann + FASTA) contain organelle gene sequences — mitochondrial or chloroplast/plastid genes, DNA barcodes such as COI/cox1, cytb, 16S/12S rRNA, rbcL, matK, trnL — and you need to check that the sequences belong to the named species (misidentification, contamination) or that CDS / rRNA / tRNA boundaries and codon_start match the gene, before submission or in curation.
---

# Check organelle genes against complete organelle genomes

The validator checks what the files say. It cannot tell whether a COI sequence really is from the named species or whether the CDS starts in the right place. This check compares each entry with complete organelle genomes of the same genus, **aligned locally**.

**The sequences of a submission are not public. Never send them to an outside service**: no `blastn -remote`, no NCBI BLAST web page, no BOLD ID engine. The check sends only the genus name to NCBI to find genomes; the alignment runs here.

## Run

Needs ddbj-submission-tools 0.4.0 or later and BLAST+ (`blastn`, `makeblastdb`).

```bash
ddbj-tools-python -m ddbj_submission_tools.nuc.check.organelle_ref NAME.ann NAME.fasta --rules proposals.json
```

- Without the plugin: `python -m ddbj_submission_tools.nuc.check.organelle_ref ...`.
- Without BLAST+: run it in the container (BLAST+ included): `podman run --rm -v "$PWD:/data:Z" -w /data --entrypoint python ghcr.io/ddbj/ddbj-submission-tools:<version> -m ddbj_submission_tools.nuc.check.organelle_ref NAME.ann NAME.fasta --rules proposals.json`.
- Only entries whose source has `/organelle` are checked.
- `--send-species` also sends the species name to NCBI. Use it only when the person you work for agrees: names in unpublished submissions may be new or sensitive.
- `--tsv` writes one finding per row.

## Read the results

Each entry lists the closest species (identity, aligned length). The thresholds are guides: within-species divergence differs between groups and genes.

| Result | Meaning | What to do |
|---|---|---|
| `SPECIES_MISMATCH` | Another species of the genus is clearly closer than the named one | Possible misidentification. Show the table; ask the submitter to confirm the identification. **Do not change `/organism` yourself** |
| `OTHER_SPECIES_MATCH` | The named species has no genome, and another species matches at 99% or more | Same as above, more cautiously: the named species may simply be unsequenced |
| `LOW_IDENTITY` | Below 97% to the named species | Within-species variation, a cryptic species, or a misidentification; ask, do not decide |
| `PARTIAL_MAP` | Part of the sequence (or all) does not align | Contamination, chimera, another organelle, or a nuclear copy (NUMT); ask |
| `BOUNDARY` | A CDS / rRNA / tRNA end differs from the gene in the reference | Show the proposed location (if any); see Fix |
| `CODON_START` | A 5'-partial CDS has a codon_start that does not fit the reference frame | Show the proposed value; see Fix |
| `INCOMPLETE_STOP` | The CDS stops 1–2 bases before the reference stop and ends in T or TA (stop codon completed by polyadenylation) | Information; usually fine |
| `NO_REFERENCE`, `CLAIMED_ABSENT`, `BEST_MATCH`, `NOT_COMPARED`, `CAP_REACHED` | Not enough to compare (no genome, unnamed species `sp.`, a reference gene with an intron or across the origin, ...) | Say what could not be checked |

This check does not translate. For CDS, also check the genetic code: organelle CDS need `/transl_table` (e.g. 2 vertebrate and 5 invertebrate mitochondria, 11 plastids); with the default table 1, TGA reads as a stop. `python -m ddbj_submission_tools.nuc.inspect.cds_seq NAME.ann ENTRY --fasta NAME.fasta --translate` translates with the CDS's own `codon_start` and `transl_table` and warns when `transl_table` is missing.

## Fix

Proposals are written to `proposals.json` as `nuc.fix.edit` rules, **all disabled**, and only from RefSeq genomes.

1. Show each finding with its proposal and the reference (`note`).
2. The submitter (or, in curation, the curator) decides which to take. Set `"enabled": true` only on those.
3. `python -m ddbj_submission_tools.nuc.fix.edit proposals.json NAME.ann --outdir fixed`, then run ddbj-validator again on `fixed/`.

Identification is never "fixed": the submitter confirms the name or gives evidence (voucher, other markers).

## Common mistakes

| Mistake | Instead |
|---|---|
| `blastn -remote`, NCBI BLAST web, BOLD for unpublished sequences | This local check |
| Changing `/organism` to the closest species | Ask the submitter; show the table |
| Enabling every proposal | Only those the submitter or curator accepted |
| Treating `LOW_IDENTITY` as an error | It is a question, not a verdict |
