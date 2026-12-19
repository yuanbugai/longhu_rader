# Context Pack Guide

Use this reference when bootstrapping, migrating, or repairing a repository's AI collaboration context.

## Preferred Base Template

For a new repository, prefer the public template:

```text
https://github.com/yuanbugai/painless-cross-agent-dev
```

The template includes the context pack, live handoff, automatic checkpoint helper, context audit, common agent entrypoints, verification workflow, optional deployment workflow, and first-run project bootstrap. Use this guide directly only for existing repositories or projects that need a different structure.

## Recommended Layout

```text
AGENTS.md                         Always-loaded contract and routing
docs/ai/ARCHITECTURE.md           Stable structure, data flow, APIs, invariants
docs/ai/FEATURE_INDEX.md          Task keyword -> files, symbols, tests
docs/ai/VERIFY.md                 Environment, tests, smoke, packaging
docs/ai/HANDOFF.md                Live task state for seamless device/agent handoff
docs/ai/STATE.md                  Current snapshot, known issues, next work
CHANGELOG.md                      Completed history
docs/archive/                     Old conversations and chronological notes
```

Small projects can combine verification into the root entry. Do not create empty files or preserve directories that add no decision value.

## Root Entry Contract

The root `AGENTS.md` should answer only:

1. What the project is.
2. What must never be violated.
3. To read `docs/ai/HANDOFF.md` before work and update it before finishing.
4. Which document to read for which class of task.
5. How work is located, verified, and handed off.

Template:

```markdown
# AGENTS.md — <Project>

## Project
<One short paragraph.>

## Must Follow
1. <Language and architecture constraints>
2. <Compatibility and dependency constraints>
3. <Security and data constraints>
4. <Search strategy for large files>
5. <Required verification>

Before any task, read docs/ai/HANDOFF.md. Before finishing, replace stale
handoff state and run the project handoff check.

## Read on Demand
| Need | File |
| --- | --- |
| Locate feature, symbols, tests | docs/ai/FEATURE_INDEX.md |
| Cross-module or API change | docs/ai/ARCHITECTURE.md |
| Test, run, smoke, package | docs/ai/VERIFY.md |
| Resume project state | docs/ai/STATE.md |

Do not default-load archives, historical conversations, databases, or logs.

## Workflow
1. Locate code with the feature index and rg.
2. Make the smallest coherent change.
3. Run targeted and required verification.
4. Update only the affected context document.
```

## Document Responsibilities

### Architecture

Record stable facts that span modules: runtime shape, data flow, persistence, public interfaces, important invariants, platform boundaries, and security boundaries. Link to tests for detailed algorithm examples instead of copying them.

### Feature Index

Use a compact table:

| Task keyword | Backend/data | UI/client | Primary tests |
| --- | --- | --- | --- |
| Feature name | files and symbols | files and symbols | test files |

Use function, class, route, or component names rather than line numbers. Add a few `rg` recipes for common event or API dispatch patterns.

### Verification

List prerequisites and exact commands. Separate fast checks, targeted tests, full tests, browser smoke, packaging, and clean-clone assumptions. Explain how to select a real interpreter when `python` is only a broken shim.

### Current State

Keep a replaceable snapshot: last verified date, version, baseline checks, current focus, known limits, and a small next-step list. Do not append task chronology.

### Live Handoff

Keep the active task's portable working memory in `docs/ai/HANDOFF.md`. It must state the current goal, user intent and constraints, completed work, key decisions, workspace changes, actual verification, next actions, and risks or open questions.

Update it whenever the active task materially changes. Replace obsolete status instead of appending a transcript. Run `scripts/handoff.py check` before finishing.

When the user requests zero-manual cross-device continuation, the repository contract may authorize a checkpoint after verification:

```text
python scripts/handoff.py checkpoint --message "handoff: <summary>" --push
```

Only checkpoint when all uncommitted changes belong to the current task. The helper must refuse obvious secrets. Never include personal runtime data, access tokens, holdings, logs, databases, or unrelated user changes.

### Changelog

Record completed user-visible or maintenance changes. History belongs here or in the archive, not in the root entry.

## Migrating a Monolithic Manual

1. Extract and deduplicate non-negotiable rules into the root entry.
2. Move stable architecture, routes, schemas, and module maps into `ARCHITECTURE.md`.
3. Convert module descriptions into task-oriented rows in `FEATURE_INDEX.md`, using symbols verified with `rg`.
4. Move commands, smoke procedures, and packaging checks into `VERIFY.md`.
5. Create `HANDOFF.md` for the active task and copy the project-local handoff helper.
6. Move only active project issues and next work into `STATE.md`.
7. Move dated session narratives and old conversations into `docs/archive/`; update packaging filters if they reference paths.
8. Replace tool files with short pointers or path-scoped rules.
9. Verify all local links, file budgets, tests, and package inclusion.

Do not discard a constraint until it is contradicted by code, tests, or an explicit user decision.

## Completion Handoff

Before ending substantive work:

- Leave the repository in a state another agent can verify without this conversation.
- Put new stable facts in the correct durable document.
- Replace stale `HANDOFF.md` state with the exact next action and constraints.
- Record the actual commands run and any environment gap.
- Mention uncommitted changes or external actions when relevant.
- Keep `STATE.md` a snapshot; replace stale status instead of accumulating notes.
