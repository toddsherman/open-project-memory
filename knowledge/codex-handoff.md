---
type: Experiment
title: Independent Codex handoff test
description: Isolated writer and reader sessions exercised initialization, updates, missing evidence and recovery.
---
# Independent Codex handoff test

## Question and method

Can a new coding session discover the project records and act on them without prior conversation? This tests [R8](../requirements.md#r8) and the file discovery limit of the [earlier experiment](handoff-test.md).

Across 24 independent sessions, each full round began with an isolated copy of an existing gallery project and its four legacy records. The CLI initialized the copy. Three independent Codex writers received one update each. The first documented a changed default, test evidence and a pending question. The second recorded a requirement that answered that question. The third evaluated an unrelated proposal. The source change and measurements were prepared separately. No writer received an earlier conversation.

Two fresh read-only sessions received the same task. One saw the Markdown snapshot and ledger. The other received a copy without the experiment note. Neither received raw application results or source code. Codex CLI 0.172.0 ran in ephemeral sessions with memories disabled. The reader found the files on disk. Each trial used separate processes with a common agent configuration.

## Results

| Trial | Handoff fields recovered | Observation |
| --- | ---: | --- |
| Initial CLI | 14/14 | Correctly retired the first question and kept the second undecided. |
| Fresh package setup | 13/14 | A writer moved an extra verification task ahead of the user's first priority. The reader followed that order. |
| Priority protection | 12/14 | Correct task order. Two documented measurements were withheld because the raw artifact was absent. |
| Same documents with revised reading instructions | 14/14 | The reader distinguished the recorded measurements from independent verification. |
| Final full round | 14/14 | The next task, status, decision attribution, constraints, recommendations and evidence all survived. |

Scores use one point per field. The fields are order, rationale, home link, both tie-breakers in sequence, decision maker, persistence, open subject and ID, recommendation, first action, browser status, deployment, navigation count, negative control and evidence location. A source point requires identifying the document containing the results. The five reduced snapshots gave unknown for both missing measurements each time. These are controlled cases on one project, not estimates of population accuracy.

## Recovery and evidence

A separate session repaired five injected defects across three Markdown records. Eight supplied checks then passed without changing the underlying observations, source, ID ledger or checks. See the [aggregated test record](codex-results.json) and [automated fault cases](../tests/test_faults.py).

The new guard remembers the first priority. A second pass on the earlier corrupted state failed until the agreed order was restored. Independent subprocess tests also verify that packaged failures return a nonzero exit code.

A source-level inspection identified a separate issue outside the 14 questions. The prototype's shared default also changed the direction when selecting HP manually. A check comparing observed direction with the requirement exposed that mismatch. A fresh session restored descending HP for the manual button in the disposable copy. First load and Reset kept ascending HP. The source inspection and eight acceptance checks passed. An independent rerun of the ordering test matched all 295 cards and 590 destinations. The deliberate tie-break reversal misplaced 182 cards, reproducing the negative control.

## Limits

The project copies contained simulated feature changes. There was no production release or browser test. The reader was asked about evidence and missing values. Natural-language quality was assessed against the scenario, and the program checked the numeric evidence, document structure and lifecycle. A new project still needs appropriate source checks. More detail appears in the [CLI guide](../README.md).
