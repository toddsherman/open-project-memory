---
type: Experiment
title: Three coding agents on ten public projects
description: Pinned GitHub snapshots and independent writing and reading sessions test how project records survive changes of agent and missing evidence.
---

# Three coding agents on ten public projects

Could a different agent pick up a decision I made yesterday? For [R11](../requirements.md#r11) I tested Express, Flask, iced, Neovim, GitHub CLI, Axios, Svelte, jq, fzf and Excalidraw. The [table below](#projects-and-evidence) links to the exact GitHub versions I used. All ten handoffs passed after repairs. The [earlier run on my projects](public-projects.md) is separate.

On Neovim, Claude Code answered **zero** and Codex answered **unknown**. Both were right. I asked how many lines of the README started with exactly two hash marks followed by a space or tab. Only Claude Code had the note with the measurement. The same distinction held for fzf.

## What the agents recovered

It took 63 attempts to get 50 accepted sessions. Five returned no usable work. I replaced another eight to retest two handoffs after finding stale text. Every attempt had a distinct session ID. These totals exclude tool setup checks.

| Agent | Writer sessions | Readers with note | Readers without note | Empty attempts | Sessions replaced |
| --- | ---: | ---: | ---: | ---: | ---: |
| Claude Code 2.1.333 | 10 | 4 | 3 | 0 | 4 |
| Codex CLI 0.172.0 | 10 | 3 | 4 | 0 | 2 |
| Google Antigravity CLI 1.6.3 | 10 | 3 | 3 | 5 | 2 |

All 30 accepted writer snapshots passed `reconcile` and a second `finish --dry-run` with no changes under v0.1.2. All 20 readers recovered the title, purpose, format choice, rejected alternative, rationale, author, glossary decision, remaining question and recommendation, first task and guide status. The ten readers with the note returned all 20 measurements and cited the note. The others returned 20 unknown values. Neither group edited the files. These are checks of the recorded facts. They do not score the style or exact wording of each quotation.

## What broke and how I retested it

- **Resolved questions lingered in Axios and fzf.** Claude Code removed the glossary question heading but left a sentence saying `Q1` had been answered. Codex carried it into the next handoff. The v0.1.1 checker accepted all four affected snapshots. The [updated checker](../src/project_memory/reconcile.py) rejects all four. It checks visible IDs in the body of the open questions file against the last issued number and active entries. It skips code examples, link destinations and dates such as `Q1 2026`. Bare IDs can be ambiguous, so it asks the writer to review the text. It cannot detect every stale paraphrase.
- **I repeated the affected work.** For each project I went back to the first writer’s files and repeated the next two edits and both reads with the same agent assignments. For fzf I explicitly asked the second writer to remove the historical note. For Axios I put that instruction in the [workflow](../src/project_memory/workflow.md). Both reruns kept the glossary, retired `Q1` and left only `Q2` open.
- **A successful exit hid a blocked command.** Antigravity returned success with an empty response twice while writing (iced and Axios) and three times while reading without a note (Flask, GitHub CLI and jq). I rejected those attempts, listed the available Markdown files and asked it to use built-in file tools in the same sandbox. I checked the edits and parsed reader answers. A separate expectation now tests whether a requested edit is present even when the unchanged files would pass ordinary consistency checks.
- **The old test script completed only seven projects.** The released command itself initialized and reconciled all ten. The script tried to corrupt a zero by replacing it with zero on Neovim and fzf. It also stopped on a symlink in jq. The [revised script](../scripts/check_public.py) increments counts and verifies that a fault changes the file. It uses the exact README spelling and skips only the symlink listed in the manifest, without following it.

## Projects and evidence

I selected public, unarchived non-forks with different owners and at least 10,000 stars. Stars are a snapshot from GitHub’s API on 2026-12-25 UTC. Each project links to the exact source commit. The [manifest](external-projects.json) lists the task inputs, agent assignments, reader counts, blocked attempts and replaced stages. The last two columns identify the fresh readers.

| Project | Stars | README bytes | Matching lines | With note | Without note |
| --- | ---: | ---: | ---: | --- | --- |
| [expressjs/express](https://github.com/expressjs/express/tree/43fca52d28a422c8be48fd489cbd4f2d6152bab6) | 69,838 | 10,375 | 10 | Claude Code | Codex |
| [pallets/flask](https://github.com/pallets/flask/tree/49943b5a94413a530761350f04e896f76e8d620e) | 73,666 | 1,639 | 3 | Codex | Antigravity |
| [iced-rs/iced](https://github.com/iced-rs/iced/tree/1778a675d3183f40c2e7cc2ab3234fe03cdba734) | 32,385 | 7,212 | 5 | Antigravity | Claude Code |
| [neovim/neovim](https://github.com/neovim/neovim/tree/5db9fe91629e6ea103c2836f4600da2893f9c7d7) | 104,493 | 5,261 | 0 | Claude Code | Codex |
| [cli/cli](https://github.com/cli/cli/tree/0c8853fe5d5b5ec65e967daaf026b1f8ea130771) | 47,778 | 6,294 | 5 | Codex | Antigravity |
| [axios/axios](https://github.com/axios/axios/tree/c044b62edc4eca49a19928a12cd480d706054e9f) | 109,564 | 114,158 | 31 | Antigravity | Claude Code |
| [sveltejs/svelte](https://github.com/sveltejs/svelte/tree/2185d00b751f361ddbd42311bad75888785100e1) | 90,353 | 1,730 | 6 | Claude Code | Codex |
| [jqlang/jq](https://github.com/jqlang/jq/tree/8e5fe4a2dcb7c6c5b2f13f86684fa05410ae25d8) | 36,538 | 2,684 | 4 | Codex | Antigravity |
| [junegunn/fzf](https://github.com/junegunn/fzf/tree/9438a918fbdefe05b1ead1fcfe598d906c3011f1) | 84,993 | 42,618 | 0 | Antigravity | Claude Code |
| [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw/tree/c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c) | 138,021 | 12,085 | 11 | Claude Code | Codex |

I measured the root README as bytes and counted lines matching `^##[ \t]+`. This count excludes other heading styles. Express uses `Readme.md`. Five projects had a root `AGENTS.md`. iced already had a `ROADMAP.md` linking to a plan. The setup checks preserved those instructions and roadmap content.

I also initialized all ten archives with the v0.1.1 command and previewed an upgrade with v0.1.2. Only `AGENTS.md` changed on each upgrade. Text before the workflow stayed intact. A second installation made no changes and each project passed `reconcile`. A [separate test](../tests/test_external_projects.py) checks that a locally edited workflow is left for manual review.

## Method and limits

I ran setup, preview, repeat setup and consistency checks on disposable Git archives. Submodule contents were absent. The jq archive also omitted `docs/content/manual/manual.yml`, a symbolic link. I did not run any of the projects’ code, commit to them or contact their maintainers.

For the agent trials I copied only the initialized project records, ID ledger and Open Project Memory instructions into isolated directories. Agents had no copy of the README, upstream agent settings or other source files. A wrapper ran `start` before each edit and `finish` and `reconcile` afterward. The original handoffs used v0.1.1. I used the revised checker for the repair runs and checked every retained snapshot again. Writers and readers ran as separate CLI processes. Antigravity used `gemini-4-neon-low`. Roles rotated by project.

1. Propose a hypothetical offline quick guide with a project-specific title and purpose. Record the assistant’s choice of Markdown over PDF for readable diffs, a glossary question and a high-priority wording review with a newcomer. Record both README measurements and their source in one note.
2. Rename the guide so it is recognizable in a downloads folder. Require a glossary, retain the original purpose and leave the first task alone.
3. Open a new question about an extra feature. Recommend waiting until after the first review. The feature is unapproved and the guide is still unwritten, untested and unreleased.
4. Give two fresh readers the same records. Withhold only the knowledge note from the second. Ask both for the current plan, attribution, status and measurements, with sources and explicit unknowns where evidence is missing.

This was a controlled documentation exercise with one scenario per project. It tests whether an agent can use the records when directed to read them. It does not establish automatic instruction discovery, performance on source changes, compatibility with every upstream configuration or a ranking of the agents.

## Replay the checks

All 100 deliberate faults were detected. Each project got an omitted edit, two wrong counts, a broken link, a changed first priority, work authorized by an open question, an unsupported verification claim, a missing recommendation, a reused ID and a retired ID in prose. The previous ten-project suite also caught all 80 of its faults.

From the Open Project Memory source tree with Git, Python 3.11+ and uv, fetch the pinned commits into a new directory. Skip the fetch if the objects are already present under `owner/repository`. The replay checks the recorded reader counts against the README, exercises setup and injects the faults. It makes no model calls and does not recreate the independent sessions.

```sh
clones=$(mktemp -d)
python3 -c 'import json
for name, row in json.load(open("knowledge/external-projects.json"))["projects"].items():
    print(name, row["commit"])' | while read -r repo commit
do
  git init -q "$clones/$repo" || exit 1
  git -C "$clones/$repo" fetch -q --no-tags --depth=1 "https://github.com/$repo.git" "$commit" || exit 1
done
uv run --locked python scripts/check_public.py --suite external "$clones"
```
