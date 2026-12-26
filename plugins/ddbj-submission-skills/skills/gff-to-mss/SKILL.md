---
name: gff-to-mss
description: Use when converting a genome annotation in GFF3 or GTF (from AUGUSTUS, BRAKER, Helixer, Liftoff, MAKER, funannotate, Tiberius, GeneMark and similar, or a hand-curated GFF3) plus the genome FASTA into DDBJ MSS submission files (.ann + FASTA), or when gff2mss, gff_normalize, gff_validate, gff_repair or gff_from_tool fail or drop features.
---

# GFF3/GTF annotation → DDBJ MSS (.ann + FASTA)

Make the GFF canonical, check it, repair what is safe, convert with `gff2mss`, then validate. Work on copies; never edit the submitter's originals.

## Prerequisites

- `ddbj-submission-tools` 0.1.3 or later (`gff2mss --help` works). Install: the `ddbj-submission-tools` plugin of this marketplace (Claude Code; installs a pinned version at session start), `pip install "git+https://github.com/ddbj/ddbj-submission-tools@v0.8.0"`, or `ghcr.io/ddbj/ddbj-submission-tools:<version>`.
- Metadata files from the `prepare-mss-inputs` skill: the common JSON and, for chromosomes/organelles/plasmids, a sequence role file. Metadata is handled exactly as in `mss_builder`.
- A gff2mss config (`--mss-config` TOML): `[locus_tag] prefix` (the BioProject's locus_tag prefix) is required; `[cds] transl_table`, `[product]`, `[transcript]` are optional. See the README section "gff2mss Usage" (https://github.com/ddbj/ddbj-submission-tools) and `examples/gff2mss/mss.toml`. Do not put organism, source or gap settings in the TOML — they belong in the common JSON.

## Procedure

0. **Copy** the GFF and FASTA into a work directory. Check that the GFF seqids equal the FASTA sequence names (`grep '^>'` vs column 1). FASTA names become the MSS entry names; if they should be renamed, rename both files consistently now and tell the submitter.
   - **Product names in a separate table** (functional annotation from eggNOG-mapper, InterProScan, BLAST, or the submitter's own list): write them into the GFF with `gff_set_product --gff IN.gff3 --table products.tsv --out with_product.gff3`. The table is 2 columns (ID, product); the ID may be a CDS, transcript or gene ID of this GFF, and the product goes on the CDS as in INSDC GFF. Do this before renaming IDs. Exit status 1 lists IDs not in the GFF and non-ASCII names (skipped): fix the table, do not drop them silently.
   - **Several GFF files** (gene predictor + tRNAscan-SE + barrnap, ...) or **IDs from another database** (`gff_check_accessions IN.gff3` exits 1): after step 1, merge and rename them with the `gff-rename-ids` skill and continue with `merged.gff3`. Never `cat` GFF files together.
1. **Raw gene-predictor output only:** `gff_from_tool <tool> IN.gff --out std.gff3 --report tool.txt`. Run `gff_from_tool` with no arguments to list the tools. Skip for files that already are gene → mRNA → CDS/exon GFF3.
2. **Normalize:** `gff_normalize --gff IN.gff3 --fasta GENOME.fa --taxid <NCBI taxid of the organism> --out norm.gff3 --report normalize.txt`. Look up the taxid of the organism in the common JSON (NCBI Taxonomy); without it `gff_validate` stops with `missing-species-taxid`. Read the report.
3. **Check:** `gff_validate --gff norm.gff3`. Any `ERROR` line stops the procedure: fix the cause (usually in the input) and repeat from step 2. Warnings may remain; mention them. A `region` (sequence-region) feature flagged as not an INSDC type is expected: source information comes from the common JSON.
4. **Repair:**
   - Preview: `gff_repair --gff norm.gff3 --fasta GENOME.fa --detect --json`.
   - Apply the non-destructive set: `gff_repair --gff norm.gff3 --fasta GENOME.fa --apply all --out repaired.gff3 --report repair.txt`.
   - Operations marked `[destructive]` in `gff_repair --list` delete features or record a judgment (e.g. `short-intron-artificial-location`, `add-inference`). Run one only after the submitter agrees, naming it explicitly, as a separate step after `--apply all`.
5. **Convert:** `gff2mss --gff repaired.gff3 --fasta GENOME.fa --mss-config mss.toml --common common.json [--sequence_roles roles.tsv] --out out/NAME`. Read every `[gff2mss] WARNING` line: `missing-sequence`, and `root-ignored` for any type other than `region`, mean features were not converted; `moved-to-common` means a TOML section belongs in the common JSON; a `[WARNING] ... no ASSEMBLY_GAP` line means N runs got no gap features (ask about them as in `prepare-mss-inputs`). Introns and exons are not written (the mRNA/CDS joins imply them); set `[transcript] emit_intron = true` only when the submitter has a reason to list introns. If the `.ann` still has exon, intron or UTR features next to mRNA and CDS (e.g. UTRs from the GFF, or a `.ann` made by another converter), see the card `derivable-features`: they are not required, but remove them only after the submitter agrees.
6. **Validate** the `out/` directory with the `validate-mss` skill. ANN2542 (an mRNA and its CDS share a locus_tag without a `/gene`) is expected for gff2mss output; tell the submitter it needs no action.

## Decisions that belong to the submitter

| Situation | Ask |
|---|---|
| The GFF already has `locus_tag` attributes | gff2mss keeps them and then ignores `[locus_tag] prefix` without a warning (the validator does not check the prefix either). Keep them, or remove them so new tags with the submitter's prefix are assigned? Never strip them silently |
| Seqids look like INSDC/RefSeq accessions (`BDQV01000200.1`, `NC_001133.9`, `NW_…`), FASTA headers read like a database record ("… complete sequence"), or the GFF has `protein_id` values | The data may already be public. Is this a new submission of the submitter's own data? Should entries get the submitter's own names? |
| Functional descriptions are only in `Note`/`description`, or in a separate table | gff2mss writes `product` from the `[product] map` TSV, else the CDS `product`, else the mRNA `product`; otherwise `hypothetical protein`. Offer a table for `gff_set_product`. After converting, check the names with `python -m ddbj_submission_tools.nuc.check.review OUT.ann` (uncertainty words, EC numbers, accession-like tokens, ...) and agree on fixes with the submitter |
| Several transcripts per gene | `[transcript] mode`: `nonredundant` (default), `minimal`, `full` |
| Validator warnings about gene models (very short introns, shared exons, duplicate locus_tags) | Report them with the coordinates; the fix is a biological decision |

## Common mistakes

| Mistake | Instead |
|---|---|
| Running gff2mss on raw predictor output | `gff_from_tool`, then `gff_normalize` |
| Continuing past a `gff_validate` ERROR | Fix and rerun from normalize |
| `--apply` with a destructive operation without asking | Preview, ask, then apply it by name |
| Hand-editing the `.ann` afterwards | Change the GFF, TOML or common JSON and convert again |
