<!-- project-memory:start -->
### Project Memory workflow

Use the installed `project-memory` command, or `./project-memory` for a trusted bundled copy, or `uv run project-memory` in its source checkout. Run `project-memory start` before editing, then read the index, the four core documents and relevant linked notes. On a read-only task, read the files directly. Do not change them or generate a new snapshot.

Preserve user intent and reasons. For new items use the next ID from `x-opm-last-issued-id` or `project-memory add Q --text "Question? Recommendation — ..."` (also R or D). Once an answer becomes a requirement or decision, record it in its own file and use `project-memory resolve Q1 --to R3` with the actual IDs. Remove resolved questions, repair references and reconsider dependent tasks. Leave no history of an answered question in the body of the open questions file, even outside its heading. The ID counter and ledger preserve issued numbers. Keep unapproved proposals out of implementation work. Check that each active question has an explicit recommendation.

Preserve the user’s next priority and its position. Put suggested follow-ups after it. Only use `finish --accept-next` after confirming completion, an intentional rewording with the same meaning or a user-directed priority change. Never use it just to clear a failing check.

Record durable findings in a linked topic note under `knowledge/`. Include the source, method, results, negative controls and limits. Separate requested, implemented, tested and deployed states. When a new requirement has no implementation evidence, mark implementation and verification as unconfirmed. Describe the requirement as intended behavior.

For each measurement, open the relevant project note and quote the exact number with its file path and supporting text. If only the note is available, report its value as documented and flag the missing raw evidence. Claim independent verification only when you have checked the underlying evidence. If no available source gives a number, say unknown. Never infer a count from a related figure or use zero for missing evidence.

Before handing off edits, run `project-memory finish` and `project-memory reconcile`. Compare the documents with the request, decisions, code and observed evidence. Resolve conflicts and rerun. Report any gap you cannot resolve without inventing facts. Read back the saved changes and confirm the requested edit is present, even when a tool reports success. Check for failed writes even if a later command succeeded. If shell access is blocked, use permitted file tools and report any checks you could not run. Keep the ID ledger with the project.
<!-- project-memory:end -->
