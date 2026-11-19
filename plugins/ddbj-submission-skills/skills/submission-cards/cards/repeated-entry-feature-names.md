---
id: repeated-entry-feature-names
title: Entry or feature names repeated on following rows (ANN0120 / ANN0645)
triggers:
  validator: [ANN0120, ANN0645]
  pattern: the same entry name (e.g. COMMON) or the name of a feature written once per entry (KEYWORD, SUBMITTER, ...) is repeated on the following rows
decision: auto
fix:
  tool: ann_fix
  op: collapse-repeats
visibility: public
authors: [nigyta]
updated: 2026-11-19
---

## How to check

1. ANN0120 names an entry, e.g. `Duplicate entry name in annotation. ('COMMON')`. ANN0645 names a feature, e.g. `More than one KEYWORD is not allowed.`
2. Open the `.ann`. In the correct layout, a row that continues the entry or feature above leaves column 1 (entry) and column 2 (feature) empty. Look for rows that repeat the name instead:
   - a feature written once per value: `KEYWORD keyword WGS` followed by `KEYWORD keyword STANDARD_DRAFT`
   - a table-like file (e.g. exported from a spreadsheet) with the entry and feature name on every row, sometimes with a header row `Entry Feature Location ...`
3. An entry name that comes back after other entries is a different problem (see Exceptions).

## How to fix

Run `ann_fix --apply 'ANN0120=collapse-repeats,ANN0645=collapse-repeats'` (ddbj-submission-tools 0.1.5 or later; `--apply defaults` includes it). It runs once on the whole file:

- removes the header row, and clears the repeated entry names and the repeated names of features written once per entry (SUBMITTER, KEYWORD, DBLINK, DATE, ...). Values are not changed.
- joins consecutive REFERENCE features that are parts of one reference, and removes an exact copy.
- prints what it cannot decide as `review:`. Look at the two references and choose `ann_fix --line <line>=merge-previous` (make it part of the REFERENCE above), `--line <line>=drop` (remove it), or keep both (ddbj-submission-tools 0.1.6 or later).

Then run ddbj-validator again.

## Example

- A WGS COMMON with `KEYWORD keyword WGS` and `KEYWORD keyword STANDARD_DRAFT` on two rows gave ANN0645. After collapse-repeats, the second row has no feature name, there is one KEYWORD with two keywords, and ANN0645 is gone.
- A table-like `.ann` (header row, entry and feature name on every row) gave over 100 ANN0120 and an ANN0645 for SUBMITTER. collapse-repeats removed both, and the title and author rows of the REFERENCE became one reference.

## Exceptions

- An entry name that comes back after other entries (e.g. COMMON at the top and again further down) is not changed; it is listed as `review:`. Decide which content to keep and merge the two by hand.
- Features that may appear more than once (REFERENCE, COMMENT, source, ...) are not merged just because their names repeat. REFERENCE is merged only when the content decides it. Repeated `source` rows must be fixed by hand (they often lack a location, which gives ANN2010).
- If REFERENCE authors are written as `authors` instead of `ab_name`, ANN0340 remains after merging. Use `ab_name`.
