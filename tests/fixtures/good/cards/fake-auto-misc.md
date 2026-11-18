---
id: fake-auto-misc
title: Short CDS without evidence becomes misc_feature
triggers:
  validator: [ANN4300]
decision: auto
fix:
  tool: ann_fix
  op: misc
visibility: public-candidate
authors: [example-curator]
updated: 2026-11-18
---

## How to check

Fabricated card for tests.

## How to fix

`ann_fix --apply ANN4300=misc`.
