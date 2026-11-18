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
<!-- cards-index:end -->
