---
type: Experiment
title: Handoffs on ten projects of my own
description: Ten numbered cases show how the checker handled different roadmap formats, recommendations and missing evidence.
---

# Handoffs on ten projects of my own

For [R10](../requirements.md#r10) I used disposable copies of ten of my own repositories. I report these by case number. The [three-agent test on ten external GitHub projects](external-projects.md) includes the named projects and their exact source commits. The [earlier gallery experiment](codex-handoff.md) used a different task and is excluded from these totals.

## What changed

All ten copies initialized with the original v0.1.0 release. Seven passed `reconcile` immediately. All ten passed after the fixes in v0.1.1. I reran setup from the same commits and checked that a second initialization made no changes.

- The roadmap in case 08 groups tasks under Now, Next and Later. The original checker asked for priorities on 15 bullets, including six exclusions. It also saved an empty first priority. The updated checker follows the sections, keeps the original filename and protects the first task. Checked items and exclusions stay out of the queue.
- The open questions in cases 07 and 09 already suggested concrete next actions. The old keyword check rejected four recommendations. The updated check recognizes common imperatives following a question, including a linked requirement before the action. Asking what someone recommends is insufficient.
- During a concurrent rebuild, the test harness copied an incomplete portable command. This was a packaging failure, separate from the initial project results. The builder now creates and checks the archive in a temporary directory and replaces the old executable in one step. The [interrupted-build test](../tests/test_public_formats.py) confirms a failed build preserves the old command.

## Snapshots and evidence

Case numbers match the [results file](public-projects.json). Bytes are the raw length of the root README. Headings count lines matching `^##[ \t]+`, a text scan that can also count lines in code blocks. These are real measurements used to test handoffs. The proposed guides were simulated.

| Case | Starting records | Initial check | Updated check | README bytes | Headings |
| --- | --- | --- | --- | ---: | ---: |
| 01 | No core files | Pass | Pass | 9360 | 7 |
| 02 | No core files | Pass | Pass | 5464 | 8 |
| 03 | No core files | Pass | Pass | 3294 | 8 |
| 04 | No core files | Pass | Pass | 2122 | 5 |
| 05 | Existing agent instructions | Pass | Pass | 10503 | 9 |
| 06 | No core files | Pass | Pass | 5163 | 10 |
| 07 | Four files | Flagged | Pass | 6484 | 6 |
| 08 | Uppercase roadmap | Flagged | Pass | 9668 | 5 |
| 09 | Four files | Flagged | Pass | 5438 | 5 |
| 10 | No core files | Pass | Pass | 16176 | 11 |

## Independent handoffs

In each disposable project, three separate Codex writers handled a request for an offline guide, a title change and glossary decision, then an undecided proposal. Each guide had a project-specific title, purpose and review task. The assistant chose Markdown over PDF for readable diffs. The guide stayed unwritten, untested and unpublished. Writers had to preserve the original roadmap order and retire the answered question without recycling its ID.

Two fresh readers got copies of the resulting handoff documents, instructions and ledger. Only one copy included the experiment note. Neither included the README, raw counts, application code or writer conversations. Both readers were explicitly asked to identify missing evidence. The recorded values, citations, next task, decision attribution, glossary, pending question and status were compared with the scenario.

The sessions used Codex CLI 0.172.0 in separate ephemeral processes with memories disabled. The seven projects that passed the original checks started with v0.1.0. The three flagged projects used the revised command. The same revised checks were then applied to all saved writer stages.

### Results

Across 50 independent sessions, all 30 writer snapshots passed the revised checks without requiring another edit. The ten readers with evidence recovered all 20 measurements and cited the note. The ten readers without it returned 20 unknown values. The [record for each project](public-projects.json) includes its guide title, new question ID, counts and the withheld condition.

All 20 readers identified the revised guide title and purpose, the assistant’s format decision, the glossary requirement, the undecided proposal and recommendation, and the first task. They also distinguished the planned guide from something written, tested or released. Exact counts and IDs were checked programmatically. The language was reviewed for meaning. For example, both readers in case 07 correctly described display screenshots in different words, which a literal phrase check initially flagged.

## Reproduce the software checks

For a complete public replay, follow the [instructions for the ten external GitHub projects](external-projects.md#replay-the-checks). That suite covers these same eight faults and two more per project.

If you already have the original snapshots, place their Git clones directly under one directory. The [runner](../scripts/check_public.py) looks for the recorded commits in the local Git history. The [manifest](public-projects.json) identifies each snapshot by the SHA-256 digest of its lowercase commit ID, with no trailing newline. Clone directory names do not matter. This keeps names and source URLs out of the report while allowing a check against the original files.

From the Open Project Memory source tree with Git, Python 3.11+ and uv, run the command below. Replace the path with the parent directory of the ten clones.

```sh
uv run --locked python scripts/check_public.py --suite original /path/to/clones
```

The runner extracts each matching commit into a temporary folder and uses the local CLI implementation. It checks preview safety, preservation of existing records and instructions, repeat setup, question retirement, link updates, evidence comparisons and first priority. It never runs code from the ten projects.

On each copy, eight separate faults were rejected. They changed the byte count, changed the heading count, broke a link, displaced the first task, treated an open question as approval, asserted verification without evidence, removed a recommendation or reused a retired ID. The runner checks each failure reason, verifies no failed write changed the files, restores the original and checks again. All 80 cases passed.

## Limits

The local runner reproduces the deterministic checks. It does not call Codex or reproduce model behavior. These are ten repositories from one owner, with seven starting without the four core files. Only two had all four. The trials used a common documentation task and agent configuration. Application behavior, other agents and arbitrary Markdown dialects fall outside these results. The original repositories and live applications were left untouched.
