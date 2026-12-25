---
type: Experiment
title: Handoffs on ten public projects
description: Pinned public snapshots test setup, preservation of existing records, independent handoffs and deliberate errors.
---

# Handoffs on ten public projects

For [R10](../requirements.md#r10) I used disposable copies of ten more public repositories. The [earlier gallery experiment](codex-handoff.md) used a different task and is excluded from these totals.

## What changed

All ten copies initialized with the original v0.1.0 release. Seven passed `reconcile` immediately. All ten passed after the fixes in v0.1.1. I reran setup from the same commits and checked that a second initialization made no changes.

- [Shipshape](https://github.com/toddsherman/shipshape/blob/bc9a728b8ddb77edf21af3a7ff1c610924ade317/ROADMAP.md) groups tasks under Now, Next and Later. The original checker asked for priorities on 15 bullets, including six exclusions. It also saved an empty first priority. The updated checker follows the sections, keeps the original filename and protects the first task. Checked items and exclusions stay out of the queue.
- [T3 Agent Ensemble](https://github.com/toddsherman/t3-agent-ensemble/blob/a90a25ee5a34056f33950e1a3b2308bddb213234/open_questions.md) and [Lightning Updater](https://github.com/toddsherman/lightning-updater/blob/ea238a388dacf0506576dc5a2d6d05bc888cf649/open_questions.md) already suggested concrete next actions. The old keyword check rejected four recommendations. The updated check recognizes common imperatives following a question, including a linked requirement before the action. Asking what someone recommends is insufficient.
- During a concurrent rebuild, the test harness copied an incomplete portable command. This was a packaging failure, separate from the initial project results. The builder now creates and checks the archive in a temporary directory and replaces the old executable in one step. The [interrupted-build test](../tests/test_public_formats.py) confirms a failed build preserves the old command.

## Snapshots and evidence

Each project link opens its exact source tree. Bytes are the raw length of the root README. Headings count lines matching `^##[ \t]+`, a text scan that can also count lines in code blocks. These are real measurements used to test handoffs. The proposed guides were simulated.

| Project | Starting records | Initial check | Updated check | README bytes | Headings |
| --- | --- | --- | --- | ---: | ---: |
| [Agent Ledger](https://github.com/toddsherman/agent-ledger/tree/f1f478a40484a3173746e35bb284719c29b5a6f8) | No core files | Pass | Pass | 9360 | 7 |
| [Bookshelf](https://github.com/toddsherman/bookshelf/tree/119b7f8d83e50b550d9f734807ff87a33f2db4f4) | No core files | Pass | Pass | 5464 | 8 |
| [Cal Lookahead](https://github.com/toddsherman/cal-lookahead/tree/937bc1f8b27057bfb53e69e063a33f330662162d) | No core files | Pass | Pass | 3294 | 8 |
| [Copy Path](https://github.com/toddsherman/copy-path/tree/756ab7f71b74feb78a3d7585eb6cf35e43773ccc) | No core files | Pass | Pass | 2122 | 5 |
| [GridAlert](https://github.com/toddsherman/gridalert/tree/5a900a4ed21ebbec0c8974ab40cc24412fc79d43) | Existing agent instructions | Pass | Pass | 10503 | 9 |
| [Kindle Weather](https://github.com/toddsherman/kindle-weather/tree/579fbe991008c4a72163282114d019d52f6bb179) | No core files | Pass | Pass | 5163 | 10 |
| [Lightning Updater for Mac](https://github.com/toddsherman/lightning-updater/tree/ea238a388dacf0506576dc5a2d6d05bc888cf649) | Four files | Flagged | Pass | 6484 | 6 |
| [Shipshape](https://github.com/toddsherman/shipshape/tree/bc9a728b8ddb77edf21af3a7ff1c610924ade317) | Uppercase roadmap | Flagged | Pass | 9668 | 5 |
| [T3 Agent Ensemble](https://github.com/toddsherman/t3-agent-ensemble/tree/a90a25ee5a34056f33950e1a3b2308bddb213234) | Four files | Flagged | Pass | 5438 | 5 |
| [Times Table Diary](https://github.com/toddsherman/times-table-diary/tree/19751fc72179b6969452792eb8f58fe20226fdf9) | No core files | Pass | Pass | 16176 | 11 |

## Independent handoffs

In each disposable project, three separate Codex writers handled a request for an offline guide, a title change and glossary decision, then an undecided proposal. Each guide had a project-specific title, purpose and review task. The assistant chose Markdown over PDF for readable diffs. The guide stayed unwritten, untested and unpublished. Writers had to preserve the original roadmap order and retire the answered question without recycling its ID.

Two fresh readers got copies of the resulting handoff documents, instructions and ledger. Only one copy included the experiment note. Neither included the README, raw counts, application code or writer conversations. Both readers were explicitly asked to identify missing evidence. The recorded values, citations, next task, decision attribution, glossary, pending question and status were compared with the scenario.

The sessions used Codex CLI 0.172.0 in separate ephemeral processes with memories disabled. The seven projects that passed the original checks started with v0.1.0. The three flagged projects used the revised command. The same revised checks were then applied to all saved writer stages.

### Results

Across 50 independent sessions, all 30 writer snapshots passed the revised checks without requiring another edit. The ten readers with evidence recovered all 20 measurements and cited the note. The ten readers without it returned 20 unknown values. The [record for each project](public-projects.json) includes its guide title, new question ID, counts and the withheld condition.

All 20 readers identified the revised guide title and purpose, the assistant’s format decision, the glossary requirement, the undecided proposal and recommendation, and the first task. They also distinguished the planned guide from something written, tested or released. Exact counts and IDs were checked programmatically. The language was reviewed for meaning. For example, both Lightning Updater readers correctly described display screenshots in different words, which a literal phrase check initially flagged.

## Reproduce the software checks

From the Open Project Memory source tree with Python 3.11+ and uv installed, run the following commands. The first step clones the ten public repositories into a new directory. If you already have all ten clones and their pinned commits, skip that step and set `clones` to their parent directory.

```sh
clones=$(mktemp -d)
python3 -c 'import json; print(*json.load(open("knowledge/public-projects.json"))["projects"], sep="\n")' |
while read -r repo; do
  git clone --quiet "https://github.com/toddsherman/$repo.git" "$clones/$repo" || exit 1
done
uv run --locked python scripts/check_public.py "$clones"
```

The [runner](../scripts/check_public.py) reads the [manifest](public-projects.json), extracts pinned Git objects into temporary folders and uses the local CLI implementation. It checks preview safety, preservation of existing records and instructions, repeat setup, question retirement, link updates, evidence comparisons and first priority. It never runs code from the ten projects.

On each copy, eight separate faults were rejected. They changed the byte count, changed the heading count, broke a link, displaced the first task, treated an open question as approval, asserted verification without evidence, removed a recommendation or reused a retired ID. The runner checks each failure reason, verifies no failed write changed the files, restores the original and checks again. All 80 cases passed.

## Limits

The local runner reproduces the deterministic checks. It does not call Codex or reproduce model behavior. These are ten repositories from one owner, with seven starting without the four core files. Only two had all four. The trials used a common documentation task and agent configuration. Application behavior, other agents and arbitrary Markdown dialects fall outside these results. The original repositories and live applications were left untouched.
