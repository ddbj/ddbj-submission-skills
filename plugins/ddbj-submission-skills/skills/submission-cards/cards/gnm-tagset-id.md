---
id: gnm-tagset-id
title: No tagset_id in ST_COMMENT of a complete genome (GNM) (ANN0870 / ANN3050)
triggers:
  validator: [ANN0870, ANN3050]
  pattern: the ST_COMMENT of a GNM (complete genome, not WGS) has no tagset_id
decision: submitter
fix:
  tool: regenerate
  op: mss_builder / gff2mss (ddbj-submission-tools 0.1.3 or later)
visibility: public
authors: [nigyta]
updated: 2026-11-19
---

## How to check

1. Look at ST_COMMENT in COMMON: `tagset_id` is missing or is not the first row.
2. Check which tool and version made the `.ann`. mss_builder and gff2mss of ddbj-submission-tools 0.1.2 or earlier did not add the category defaults, including `tagset_id`, for GNM.

## How to fix

- `.ann` made with the tools: build it again with 0.1.3 or later. You do not need to write `tagset_id` in the common JSON.
- `.ann` made by hand: write `tagset_id` as the first row of ST_COMMENT. The value for GNM is `Genome-Assembly-Data`, as in `examples/mss_builder/example.gnm.common.json` of ddbj-submission-tools.

## Example

A GNM of two circular organelle sequences made with gff2mss 0.1.2 gave ANN0870 and ANN3050. Built again with 0.1.3, both were gone.

## Exceptions

If other required ST_COMMENT items (ANN3050) are not filled by the tool's defaults, supply them yourself.
