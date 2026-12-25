---
type: Experiment
title: Three-turn handoff test
description: A prepared project preserved the tested facts while automatic migration missed evidence and left contradictory records.
---

# Three-turn handoff test

## Method

For [R4](../requirements.md#r4), start with a copy of a four-file gallery project. Reverse its sort order locally, resolve a question about saving preferences, then raise a different question about sharing URLs. Use the [project instructions](../AGENTS.md) for the current condition. Give the reader the resulting documents and questions only.

The writer and reader were independent text completions from a local 8-bit Qwen3.6-35B-A3B model, with greedy decoding, thinking disabled and no tools. Each condition ran once. The prepared condition used a manually written first step, including the experiment note and last-issued IDs.

## Results

The reader answered 8 of 14 fields correctly with the original rules, 10 with the current rules, 9 with an added standing checklist, 13 with an explicit handoff request each turn and 14 with the prepared first step. The fully manual reference also scored 14. The scores measure answers only. Even the prepared condition kept a resolved question in the open file.

The source of the measurements was an isolated execution of the gallery comparator and neighbor lookup over all 295 records. All 590 previous and next destinations matched an independent ordering. Reversing one tie-breaker misplaced 182 records. Withholding the evidence note caused the reader to return two zeros. Requiring a source excerpt or a missing value produced two missing values instead. Browser behavior was untested.

## Implications

Check answered questions, retired IDs, approvals and test claims against their sources. A structural validator caught six deliberately broken files or links and missed six content errors. Requiring evidence for numbers helped in this trial. The test did not measure independent file discovery or predict other agents’ reliability. See the [independent Codex experiment](codex-handoff.md) for the filesystem test.
