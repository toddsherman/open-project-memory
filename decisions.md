---
type: Project Decisions
title: Open Project Memory decisions
description: How the instructions connect the four core files with OKF.
x-opm-last-issued-id: D13
---

# Decisions

## D1

Use one OKF document per core file and link to individual entries by heading. Separate files for every ID would make the initial read longer and scatter related items. Chosen by the AI for [R1](requirements.md#r1).

## D2

Use a short root index and create topic notes only as useful findings emerge. A fixed directory tree would add empty sections to small projects. Chosen by the AI for [R2](requirements.md#r2).

## D3

For [R4](requirements.md#r4), use an isolated copy and check both the saved documents and a fresh reader’s answers against observed results. Reading the files for formatting alone would miss contradictory claims. The AI chose this approach. See the [handoff test](knowledge/handoff-test.md).

## D4

The AI chose a local Python CLI and a portable executable for [R5](requirements.md#r5). A hosted service would add a dependency for every project. A prompt alone left existing files unconverted in the [first experiment](knowledge/handoff-test.md).

## D5

For [R6](requirements.md#r6) the AI chose a small, versionable ID ledger and per-file counters. Inferring IDs from visible headings would recycle the last number after removal. The ledger stores IDs and a fingerprint of the first prioritized task.

## D6

For [R7](requirements.md#r7) the AI chose deterministic consistency checks and optional comparisons against independently supplied evidence. A format-only check cannot detect false numbers, and automatically rewriting the claim would conceal the disagreement.

## D7

For [R8](requirements.md#r8) the AI chose separate, memory-disabled Codex processes for writing and reading a disposable project. A continuation of one conversation could recover missing information from earlier messages. See the [independent handoff experiment](knowledge/codex-handoff.md).

## D8

The AI chose to compare a fingerprint of the first prioritized roadmap item across handoffs for [R7](requirements.md#r7). Checking only priority labels let a writer move a new task ahead of the user’s chosen next action. A deliberate change requires explicit acknowledgment. See the [priority test](knowledge/codex-handoff.md#results).

## D9

For [R9](requirements.md#r9), the AI chose the repository name open-project-memory to match the project title. Link the guide to the actual records and the independent handoff experiment so readers can inspect the evidence. A second example project would need separate updates.

## D10

For [R10](requirements.md#r10), the AI chose pinned public snapshots in disposable directories. Compare the released command with the revised command on the same commits, leaving the ten original repositories unchanged. A sweep of the live checkouts would mix private changes into the test. See the [ten-project evaluation](knowledge/public-projects.md).

## D11

For [R11](requirements.md#r11) the AI selected public non-forks with at least 10,000 stars and distinct owners. Rotate three agent CLIs through separate documentation-only workspaces. A controlled wrapper runs the same lifecycle checks for each agent so the test can compare handoffs without requiring third-party scripts, plugins or write access to the source repositories. See the [cross-agent experiment](knowledge/external-projects.md).

## D12

For [R11](requirements.md#r11) the AI chose to check visible question IDs in the open questions file against the active entries and last issued number. Looking only at headings missed text copied across two handoffs. The check flags the identifier for review and leaves edits to the writer because a bare label can have another meaning.

## D13

For [R12](requirements.md#r12) the AI chose numbered cases and a fingerprint of each original commit ID. The runner can match local Git copies without printing their names or publishing their URLs. Dropping the first set of results would lose the evidence behind the priority and recommendation checks. Link the other ten projects to the exact commits tested.
