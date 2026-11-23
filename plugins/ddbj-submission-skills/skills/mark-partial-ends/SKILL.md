---
name: mark-partial-ends
description: Use when CDS or mRNA locations in a DDBJ MSS .ann file need partial markers (`<` / `>`) — a CDS that does not begin with a start codon or end with a stop codon, an mRNA whose location is the same as its CDS or ends where the CDS ends (no UTR), gene models from a predictor written without partial ends, or validator findings about missing start/stop codons or internal stops at the ends.
---

# Mark partial ends of CDS and mRNA

Rules:

- **CDS**: an end that is not a start codon (5') or a stop codon (3') is partial. The codons depend on `transl_table` (table 1 when the CDS has none). `codon_start` 2 or 3 also means a partial 5' end.
- **mRNA**: an mRNA has UTRs outside its CDS. An mRNA end at the same position as the same end of its CDS has no UTR, so it is partial. The two ends are checked separately.

`nuc.fix.partial_ends` of ddbj-submission-tools (0.6.0 or later) applies both, CDS first, so an mRNA follows a CDS end it made partial. It changes only the Location column; ends that are already partial stay.

## Run

```bash
# with the plugin
ddbj-tools-python -m ddbj_submission_tools.nuc.fix.partial_ends NAME.ann NAME.fasta --dry-run > partial_ends.tsv
ddbj-tools-python -m ddbj_submission_tools.nuc.fix.partial_ends NAME.ann NAME.fasta --outdir fixed
# container
podman run --rm -v "$PWD:/data:Z" -w /data ghcr.io/ddbj/ddbj-submission-tools:0.6.0 \
    python -m ddbj_submission_tools.nuc.fix.partial_ends NAME.ann NAME.fasta --dry-run
```

`--dry-run` writes nothing; `--outdir DIR` writes `DIR/NAME.ann`; `--in-place` overwrites and keeps `NAME.ann.orig`. stdout is TSV: `entry  feature  old  new  reason`. A row with an empty `new` was reported, not changed (ambiguous codon, invalid `transl_table`, location outside the sequence, entry missing from the FASTA).

## Before applying, look at the CDS rows

A CDS row means the location does not start or stop on a codon. Partial is right when the sequence really ends inside the gene (the gene runs off the contig, or only part of it was sequenced). It is wrong when the location or frame is wrong. Check the CDS rows first:

| Sign | Likely cause | Instead of partial |
|---|---|---|
| The CDS end is far from the sequence end and the gene model is from a predictor | Off-by-a-few location, missing stop codon in the location (stop written outside the CDS) | Fix the location (or the GFF and regenerate) |
| `length is not a multiple of 3` on many CDS | Locations exclude the stop codon, or a frame error | Fix the source of the locations |
| Mitochondrial CDS with a lone `T` / `TA` at the end | Stop completed by polyadenylation | Add `transl_except=(pos:N,aa:TERM)` (the tool then leaves it complete) |
| Wrong `transl_table` (e.g. a mitochondrial gene without `transl_table`) | Table 1 was used | Add the right `transl_table`, run again |

Run ddbj-validator (`validate-mss` skill) on the result: its `aa/` translations show internal stops that partial ends do not fix.

mRNA rows are mechanical: an mRNA that ends exactly where its CDS ends has no UTR there. If the submitter knows the UTRs, the right fix is to extend the mRNA instead.

## Not changed

`gene`, `5'UTR`, `3'UTR`, `exon` and other features; mixed-strand (trans-spliced) locations; pseudo CDS (`pseudo` / `pseudogene`). Mark these by hand when needed. A gene feature usually takes the same partial ends as its mRNA/CDS.

## Report to the submitter

The counts by reason (from the TSV), a few example rows, and the CDS rows you think point to a wrong location rather than a partial gene, labeled as your interpretation. Apply (`--outdir`) after the submitter agrees, or when they asked for the fix.
