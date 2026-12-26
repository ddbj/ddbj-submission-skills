---
name: prepare-mss-inputs
description: Use when someone wants to submit a genome, draft assembly (WGS), MAG, organelle, plasmid or transcriptome (TSA) to DDBJ and needs MSS submission files (.ann + FASTA), or asks which metadata DDBJ needs, how to write the common JSON, sequence role file, batch sample TSV or gff2mss config for ddbj-submission-tools (mss_builder, gff2mss, egapx2mss, tsa2mss, batch_wgs_builder, batch_replicon_builder).
---

# Prepare inputs for DDBJ MSS submission tools

Interview the submitter, pick the tool, write its input files from the tool's own examples, run the tool until it gives no warnings, then hand over to `validate-mss`.

**The tool's README and examples are the authority on file formats.** This skill says what to ask and in which order; copy field names from the README or `examples/`, never from memory.

## Prerequisites

- `ddbj-submission-tools` 0.1.3 or later. Check with `mss_builder --help` (pip install) or run the commands in `ghcr.io/ddbj/ddbj-submission-tools:<version>`. Install: the `ddbj-submission-tools` plugin of this marketplace (Claude Code), or `pip install "git+https://github.com/ddbj/ddbj-submission-tools@v0.11.0"`.
- README: https://github.com/ddbj/ddbj-submission-tools (sections "Common JSON File" incl. DATE, SOURCE and ASSEMBLY_GAP, "Sequence Role File", "Submission Categories", and one section per tool; the same content is in Japanese first). Examples: the repository's `examples/<tool>/` directory.

## 1. Pick the tool

| The submitter has | Tool | Example files |
|---|---|---|
| FASTA only (no annotation), one genome | `mss_builder` | `examples/mss_builder/example.wgs.*`, `example.gnm.*`, `example.sequence_roles.tsv` |
| GFF3/GTF annotation + FASTA | `gff2mss` (via the `gff-to-mss` skill) | `examples/gff2mss/` |
| NCBI EGAPx output (`.asn`) | `egapx2mss` | `examples/egapx2mss/` |
| Transcript assemblies | `tsa2mss` | `examples/tsa2mss/` |
| Many genomes (e.g. MAGs) at once | `batch_wgs_builder` | `examples/batch_wgs_builder/` |
| Organelle, plasmid, virus or phage sequences (one sequence per sample, complete or partial) of many samples, no annotation | `batch_replicon_builder` (0.9.0 or later) | `examples/batch_replicon_builder/` |

## 2. Ask — do not guess

Ask for every item below that the submitter has not given. Write a value only when the submitter supplied it or confirmed your proposal. If they do not know yet, leave it out and say so in your summary.

| Item | Why it matters |
|---|---|
| Submission category (WGS, GNM complete genome, MAG-WGS, TSA, ...) | Decides required fields; see the README category table |
| BioProject (PRJDB…), BioSample (SAMD…), SRA run (DRR…) | Must already be registered; made-up IDs fail validation |
| Submitter: contact name, e-mail, institute, department, country, **state/prefecture**, city, street, zip; author names as `Family,G.` | Missing street/zip are errors. Use the `state` field for the prefecture, not `city` |
| Reference: title, authors, status (Unpublished/In press/Published), year | |
| **Release date** — `"DATE": {"hold_date": "YYYYMMDD"}` | Without it the entries are released as soon as the submission is processed. Always ask |
| Assembly: method with version (`MEGAHIT v. 1.2.9`), sequencing technology, coverage, assembly name (needed for eukaryotes) | Required in ST_COMMENT for genome categories |
| Source: organism (scientific name), strain / cultivar / isolate, collection_date, geo_loc_name, isolation_source or host as applicable | Category-specific requirements |
| **Runs of N in the FASTA** | Ask whether they are gaps between scaffolded contigs and what joined them (paired-ends, align genus, ...). Do not pick a linkage evidence yourself |
| Chromosomes, plasmids, organelles, circular molecules | Need a sequence role file; without one everything is WGS contigs |
| GFF only: locus_tag prefix (from the BioProject), genetic code, transcript handling | gff2mss config; see the README "gff2mss" section |

A previous submission's `.ann` can seed the common JSON: `ann_meta extract --ann old.ann --fasta old.fasta` prints its metadata as JSON; its `common` object holds DBLINK, SUBMITTER, REFERENCE, ST_COMMENT, ... and `source` the source qualifiers. Copy what still applies into the example file — ask first, since dates, IDs and the reference usually change.

## 3. Write the files

1. Work in a new directory. Copy the example closest to the case and edit it; keep the keys exactly as in the example.
2. Count the FASTA sequences and look for N runs (`grep -c '>'`; a short Python or `awk` scan) before writing ASSEMBLY_GAP.
3. Sequence names in the FASTA become entry names. If they are temporary or accession-like, ask whether to rename them first.

## 4. Run the tool and read its messages

Run the tool once (e.g. `mss_builder assembly.fasta --common common.json -o out -p <name>`; options in `<tool> --help`). Every `WARNING` names a missing or malformed field: fix the input file, rerun, and repeat until the run is clean. Then use the `validate-mss` skill on the output.

## Common mistakes

| Mistake | Instead |
|---|---|
| Inventing a hold date, linkage evidence or IDs to make warnings go away | Ask; leave the field out until answered |
| Prefecture appended to `city` | Use `state` |
| Writing JSON keys from memory | Copy the example file and edit it |
| Stopping when the tool exits 0 | Clear its warnings, then validate |
| Taking a clean run as complete while N runs are unanswered | Without `ASSEMBLY_GAP` no `assembly_gap` features are written. The tool warns only about runs of 100 N or more; shorter runs pass silently. Keep the gap question open in your summary |
| Sharing the files casually | They contain the submitter's contact details; say so |
