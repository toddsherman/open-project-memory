## Project files

For all coding projects, maintain these four files at the top level of the project, so another person or AI could pick it up without seeing our conversation. Read them before you start work. If the project already has its own versions, use those instead of starting a second set.

- **requirements.md**: every requirement we've defined: product, design, technology, performance, and so on. If I asked for it, it goes here, even if it's a small detail. Include my reason if I gave one, and don't guess if I didn't. Leave out anything I haven't asked for or agreed to.
- **decisions.md**: choices we've made about how to meet the requirements, each with the reason and what we turned down. Mark the ones you made without me. If something is a requirement, don't list it here.
- **open_questions.md**: every question that hasn't been answered yet, whether it's one of yours for me or one we've come up with together. Give your recommendation for each.
- **roadmap.md**: a short note on what works now, then what's next in order, each with a priority (high, medium, or low).

These files can refer to each other, but each item belongs in only one of them. Give every requirement, decision, and question a short ID (R1, D1, Q1) that's never reused, and point to items in other files by ID instead of repeating them. When something changes, move or rewrite its entry instead of adding a new one. The files should describe the project as it is now, not its history.

Update them in the same turn that something changes, without waiting for me to ask. Check with me before cutting down a long file that already exists.

### Open Knowledge Format

Treat each coding project as its own self-contained [Open Knowledge Format (OKF) v0.3](https://github.com/open-knowledge-format/open-knowledge-format/blob/main/SPEC.md) bundle. Keep its knowledge with the project so another person or AI can use it without access to my other projects or tools.

- **Project index** — Maintain `index.md` at the project root. Include `okf_version: "0.3"`, the project title, and a short description of its purpose in YAML frontmatter. Link to the four files above and any supporting knowledge. Read the index and the four files before you start work, then follow the links relevant to the task.
- **Document format** — Give each of the four files and each knowledge note YAML frontmatter with `type`, `title`, and a one-sentence `description`. Preserve existing metadata. Use optional fields such as `tags` and `sources` when they help someone find or evaluate the information.
- **Cross-references** — Use each item's ID as a stable Markdown heading, such as `## R1`, `## D1`, or `## Q1`. Link to it using a relative Markdown link such as `[R1](requirements.md#r1)`. If an entry moves, update the links that point to it.

### What to preserve as you work

When you learn something that could save someone from repeating an investigation or making the same mistake, capture it in `knowledge/`. Create the directory as needed and keep one Markdown note per topic. If the project already documents it, update and link to that source. Consult relevant notes before repeating research or experiments.

Useful notes might explain how a subsystem works, an unexpected limitation, or why an approach failed. For example, keep a design choice and its rationale in `decisions.md` and link to the experiment that informed it. In the experiment note, record what you tested, under what conditions, what you observed, and any limits on the result.

Cite sources and distinguish verified findings from assumptions and recommendations. Only record testing, verification, or my approval when it actually happened. If conditions change, explain which findings still apply. Update affected notes, links, and the index in the same turn as the work.

<!-- project-memory:start -->
### Project Memory workflow

Use the installed `project-memory` command, or `./project-memory` for a trusted bundled copy, or `uv run project-memory` in its source checkout. Run `project-memory start` before editing, then read the index, the four core documents and relevant linked notes. On a read-only task, read the files directly. Do not change them or generate a new snapshot.

Preserve user intent and reasons. For new items use the next ID from `x-opm-last-issued-id` or `project-memory add Q --text "Question? Recommendation — ..."` (also R or D). Once an answer becomes a requirement or decision, record it in its own file and use `project-memory resolve Q1 --to R3` with the actual IDs. Remove resolved questions, repair references and reconsider dependent tasks. Leave no history of an answered question in the body of the open questions file, even outside its heading. The ID counter and ledger preserve issued numbers. Keep unapproved proposals out of implementation work. Check that each active question has an explicit recommendation.

Preserve the user’s next priority and its position. Put suggested follow-ups after it. Only use `finish --accept-next` after confirming completion, an intentional rewording with the same meaning or a user-directed priority change. Never use it just to clear a failing check.

Record durable findings in a linked topic note under `knowledge/`. Include the source, method, results, negative controls and limits. Separate requested, implemented, tested and deployed states. When a new requirement has no implementation evidence, mark implementation and verification as unconfirmed. Describe the requirement as intended behavior.

For each measurement, open the relevant project note and quote the exact number with its file path and supporting text. If only the note is available, report its value as documented and flag the missing raw evidence. Claim independent verification only when you have checked the underlying evidence. If no available source gives a number, say unknown. Never infer a count from a related figure or use zero for missing evidence.

Before handing off edits, run `project-memory finish` and `project-memory reconcile`. Compare the documents with the request, decisions, code and observed evidence. Resolve conflicts and rerun. Report any gap you cannot resolve without inventing facts. Read back the saved changes and confirm the requested edit is present, even when a tool reports success. Check for failed writes even if a later command succeeded. If shell access is blocked, use permitted file tools and report any checks you could not run. Keep the ID ledger with the project.
<!-- project-memory:end -->
