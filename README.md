# Open Project Memory

Keep a coding project’s memory in the repo. A new teammate or AI agent can pick up where you left off by reading a handful of linked Markdown files. The optional command-line tool sets them up and checks the handoff.

[Read the story on todd.sh](https://todd.sh/projectmemory) · [Explore this project’s index](index.md) · [Download the CLI](https://github.com/toddsherman/open-project-memory/releases/latest)

## Why I built this

A new coding agent can read my code and tell me how a feature works. I also want it to know whether I asked for that behavior, whether it was the last agent’s best guess, and what we still need to check. The answers can be buried in weeks of chats.

I started with a standing instruction to read four files before working on a project and update them in the same turn as any change. These links open the actual files for Open Project Memory.

| File | What goes in it |
| --- | --- |
| [requirements.md](requirements.md) | What I asked for or agreed to, down to the small details, and my reason when I gave one. |
| [decisions.md](decisions.md) | How we chose to meet a requirement, why, what we ruled out, and which calls the agent made on its own. |
| [open_questions.md](open_questions.md) | What still needs an answer, with a recommendation for each question. |
| [roadmap.md](roadmap.md) | What works today and what to do next, in priority order. |

Each item has one home. Requirements, decisions and questions get short IDs that are never reused. When I answer a question, the agent records the answer where it belongs, updates the links and retires the question.

## What Open Knowledge Format added

I still needed a place for the evidence behind a decision. If an experiment changed how we built something, the next person should be able to find out what we tried, how we tested it and where the result stops applying.

[Google Cloud’s introduction to Open Knowledge Format](https://cloud.google.com/blog/products/data-analytics/how-the-open-knowledge-format-can-improve-data-sharing) gave me a way to connect those pieces. Each project is its own [OKF v0.3](https://github.com/open-knowledge-format/open-knowledge-format/blob/main/SPEC.md) bundle. A root [index.md](index.md) declares the format version and links to the four files and topic notes in [knowledge/](knowledge/). A short YAML header gives each document a type, title and description. The IDs double as headings, so a relative Markdown link can point straight to one decision.

Follow a real example. [R8](requirements.md#r8) asks for independent Codex sessions. [D7](decisions.md#d7) explains why we disabled memory. The [experiment note](knowledge/codex-handoff.md) records the results, including a trial where an agent moved its own task ahead of mine. That led to [a check on the first roadmap item](decisions.md#d8).

The four files, ID rules and checks are conventions I use with OKF. You can read the whole project offline in a text editor.

## Quick start

For Markdown alone, copy the Project files section of [AGENTS.md](AGENTS.md) into your coding agent’s instructions, stopping before the Project Memory workflow. Start with your existing files if you have them.

For automatic setup and checks, download [`project-memory`](https://github.com/toddsherman/open-project-memory/releases/latest/download/project-memory) into an empty working directory. The archive includes its runtime dependencies. Use Python 3.11 or newer on macOS or Linux. Run these commands from the download directory, replacing the example path with the project you want to set up. Review the preview before applying changes.

```sh
python3 project-memory init "/path/to/project" --instructions --dry-run
python3 project-memory init "/path/to/project" --instructions
python3 project-memory reconcile "/path/to/project"
```

For use across projects, clone this repository and install the CLI from the source folder with `uv tool install .` or `pipx install .`. Alternatively, copy the downloaded archive into the target project’s root, run `chmod +x project-memory` and invoke it as `./project-memory`. From a source checkout, use `uv run project-memory`. No service, API key, or AI model is needed to run the checks.

`--instructions` adds the [project rules](AGENTS.md) and CLI workflow to the target's `AGENTS.md`. Project-specific instructions are preserved. To upgrade from v0.1.1, use the same preview and setup commands. Only an unchanged, marked workflow block is eligible for automatic replacement. If you edited the block, compare it with the [current workflow](src/project_memory/workflow.md) and merge it manually. When a Project files section already exists, only the workflow is appended. Review any existing rules for compatibility. Omit this flag for documentation-only setup. The tool never edits global agent settings. Agents that read the workflow are instructed to run the commands. A shell or CI job can enforce them separately.

## A working session

Run these commands in the target project. With an agent, the agent handles the bookkeeping.

| Command | Behavior |
| --- | --- |
| `project-memory start` | Create missing files on first use, migrate recognizable ID headings and lists, and refresh metadata and links. |
| `project-memory add R --text "…"` | Allocate the next requirement ID. Use D for a decision or Q for a question with a recommendation. |
| `project-memory resolve Q1 --to R3` | Remove Q1 and retarget its direct references to the existing answer R3. Use a decision ID when appropriate. Review the surrounding wording. |
| `project-memory finish` | Update links, index and ID records, then check the proposed result before saving. |
| `project-memory check` | Check structure, links, ID history and the first priority without writing. |
| `project-memory reconcile` | Run check plus consistency and evidence checks without writing. |

All commands accept a project directory and `--json`. Write commands accept `--dry-run`. A failed command returns a nonzero status. A dry run lists its intended files. Review the diff in your version control system. Keep a backup before converting existing unversioned documents.

### Files and IDs

- The root `index.md` links to `requirements.md`, `decisions.md`, `open_questions.md`, `roadmap.md` and topic notes under `knowledge/`. Use `--title` and `--description` on initialization to supply the project name and purpose.
- Existing core files are reused in the root, `docs/`, `documentation/`, `memory/` or `project-memory/`. The CLI recognizes case, spaces, hyphens and underscores in filenames. Ambiguous copies require review. For other layouts, arrange the existing files before running initialization.
- Use `## R1`, `## D1` and `## Q1` headings. Migration handles conventional ID-led bullets and headings. Review tables, custom formats, and prose that uses these tokens for other meanings. Put literal ID examples in code spans. No facts or approvals are inferred from unfamiliar prose.
- Keep `.project-memory/state.json` with the Markdown. It contains active IDs, the highest numbers issued and a fingerprint of the first prioritized task. Each numbered file also carries `x-opm-last-issued-id`. To import older retired IDs, set that field before initialization. The tool cannot infer a deleted ID that left no record. Record retirements before allocating new items. An ID reused within a single unsaved edit can look like an ordinary revision.
- Give the next tasks an explicit High, Medium or Low priority in order. Use one task per line, such as `1. High — Verify Reset in a browser.` If the first task changes, review why. Run `project-memory finish --accept-next` only after completion, deliberate rewording or an authorized change. Supplied evidence checks still apply.

The checker also understands priority sections in existing roadmaps. Tasks can sit under High, Medium or Low, or under Now, Next and Later. It preserves their order and wording. A lone Next heading still needs priorities on the tasks beneath it. Checked items and sections such as Not planned and Out of scope stay out of the queue. After upgrading, run `project-memory finish --dry-run` and review the first task before recording a newly recognized priority with `project-memory finish`.

An explicit recommendation is easiest to read. For legacy questions the checker also recognizes some direct answers, such as “When is a larger team useful? Compare the same task with two team sizes.” A question asking what someone recommends still needs an answer.

### Compare statements with evidence

The CLI checks for exact duplicates, completed questions left open, missing recommendations, action items tied to unanswered questions, priority changes and some unsupported completion claims. Those rules catch common patterns. Arbitrary prose and external events still require judgment.

Use `.project-memory/expect.json` for durable checks or supply a separate trusted file with `reconcile --expect checks.json` or `finish --expect checks.json`. Both sets run when present. For example, if `results.json` contains `{"checks":{"destinations":590}}`, use the following contract.

```json
{
  "checks": [
    {"target": "R2", "contains": "lowest HP first"},
    {"target": "R2", "source": "results.json", "pointer": "/checks/destinations", "equals": "590"},
    {"target": "roadmap:first", "contains": "Reset"},
    {"target": "roadmap.md", "excludes": "Published to production"},
    {"absent": "Q1"},
    {
      "target": "knowledge/sort.md",
      "contains": "{value} destinations matched",
      "source": "results.json",
      "pointer": "/checks/destinations"
    }
  ]
}
```

Targets are an ID, an exact managed document path, `roadmap:first` or `knowledge/*`. Text checks match case-sensitive phrases with whitespace normalized. Numeric boundaries prevent 590 matching 1590. A source path is relative to the project, and the pointer selects a JSON value. Use `equals` for an expected scalar value written as a string. This checks an observed result directly, even when the number is absent from the requirement. Missing evidence fails the check. The CLI never runs a project script or retrieves a URL. The result is only as reliable as the inputs. Protect check definitions and evidence separately when independent verification matters.

### Scope and recovery

The validator covers the managed documents, their local links and ordinary heading fragments. It is not a full OKF validator for every Markdown file in a repository. Use relative links and conventional anchors. Symlinks and paths escaping the project are rejected. Links to remote pages are left alone.

On ambiguous files, broken links or unsupported data, correct the source and rerun. The tool checks for concurrent edits, writes via per-file replacements and attempts rollback on write errors. It does not undo direct changes another editor already made. Review conflicted branches and restore the ledger from version control if damaged.

## Testing on existing projects

I ran setup on copies of ten GitHub projects maintained by others. Each link opens the exact version I tested.

[Express](https://github.com/expressjs/express/tree/43fca52d28a422c8be48fd489cbd4f2d6152bab6), [Flask](https://github.com/pallets/flask/tree/49943b5a94413a530761350f04e896f76e8d620e), [iced](https://github.com/iced-rs/iced/tree/1778a675d3183f40c2e7cc2ab3234fe03cdba734), [Neovim](https://github.com/neovim/neovim/tree/5db9fe91629e6ea103c2836f4600da2893f9c7d7), [GitHub CLI](https://github.com/cli/cli/tree/0c8853fe5d5b5ec65e967daaf026b1f8ea130771), [Axios](https://github.com/axios/axios/tree/c044b62edc4eca49a19928a12cd480d706054e9f), [Svelte](https://github.com/sveltejs/svelte/tree/2185d00b751f361ddbd42311bad75888785100e1), [jq](https://github.com/jqlang/jq/tree/8e5fe4a2dcb7c6c5b2f13f86684fa05410ae25d8), [fzf](https://github.com/junegunn/fzf/tree/9438a918fbdefe05b1ead1fcfe598d906c3011f1) and [Excalidraw](https://github.com/excalidraw/excalidraw/tree/c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c).

I had Claude Code, Codex and Google Antigravity take turns updating the project records for a hypothetical offline guide. In Axios and fzf, an agent removed a question heading but left a sentence about the answer. The next agent kept it. The checker now flags retired question IDs in the text of the open questions file. The [cross-agent report](knowledge/external-projects.md) covers 63 attempts, 50 accepted sessions and [how to replay the 100 deliberate errors](knowledge/external-projects.md#replay-the-checks).

I also tested [ten projects of my own](knowledge/public-projects.md), identified by case number. The first release could set up all ten, but its consistency checks rejected three. In one case it asked me to prioritize six things I had explicitly put under “Not planned.” The updated checker accepts all ten and caught the eight deliberately introduced errors in each.

One practical lesson for automated handoffs is to check what changed. A tool can report success after a blocked command. When an agent has file access but no shell, point it to the project files, run the checks from a trusted wrapper and use `reconcile --expect` to confirm the requested edit. Check that readers supplied an answer, too. A missing measurement is unknown, even when zero would be plausible.

## Development

```sh
uv sync --locked
uv run pytest -q
uv run ruff check src scripts tests
uv run python scripts/build.py
uv build
```

The tests include migration, question retirement, evidence comparisons, concurrent edits, rollback, the packaged command and controlled corruptions. See [the independent Codex handoff experiment](knowledge/codex-handoff.md) for the separate session test and its limits.

## License

Open Project Memory is available under the [MIT License](LICENSE).
