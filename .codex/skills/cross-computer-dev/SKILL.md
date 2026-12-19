---
name: cross-computer-dev
description: Establish, migrate, audit, or resume repository-based project context for development across computers and coding agents. Use when onboarding a new machine or agent, reducing bloated AGENTS.md or duplicated instructions, creating durable handoff docs, or making a fresh clone independently verifiable. Do not load for ordinary feature work when the repository already has a current context contract.
---

# Cross-Computer Development

Make the repository the durable source of project context so any computer or coding agent can resume with minimal tokens. Chat history, vendor memory, and machine-local state are optional aids, never the source of truth.

## Choose the Mode

- **Continue existing work:** Read the repository's `AGENTS.md` and live `docs/ai/HANDOFF.md`, then only the feature row or current-state section relevant to the task. Do not rebuild the context pack.
- **Bootstrap or migrate:** Read [the context pack guide](references/context-pack.md), then create or split the durable documents from observed project facts.
- **Audit only:** Run `scripts/audit_context.py` and report concrete findings. Fix only what the user requested.

For non-Codex entrypoints, read [agent entrypoints](references/agent-entrypoints.md) only when creating or repairing those files.

## Preferred Bootstrap

- For a new repository, use the public GitHub template `yuanbugai/painless-cross-agent-dev` unless the user chose another base. It already contains the complete protocol, scripts, agent entrypoints, CI, and deployment extension point.
- For an existing repository, migrate it with [the context pack guide](references/context-pack.md) and copy the project-local handoff and audit helpers into `scripts/`.
- A repository created from the template is self-contained. Do not require other devices to install this global Skill before continuing work.
- After bootstrap, follow the repository's `AGENTS.md` and live `docs/ai/HANDOFF.md` rather than re-running this Skill on every ordinary task.

## Core Design

1. Keep the always-loaded root entry short: purpose, non-negotiable constraints, document routing, and completion workflow. Target under 6 KB.
2. Put stable architecture, feature-to-code routing, verification, and current state in separate on-demand files. Do not load all of them for every task.
3. Keep Claude, Gemini, Cursor, Copilot, and other tool files as thin pointers or path-scoped rules. Never duplicate the full project manual.
4. Separate durable facts from chronology: architecture and feature indexes for stable facts, `STATE.md` for the current snapshot, `CHANGELOG.md` for completed work.
5. Prefer symbol names and search recipes over line numbers. Avoid copying large code excerpts into instructions.
6. Make tests hermetic on a fresh clone. Missing ignored caches or personal runtime data must not make the baseline fail.
7. Preserve project-specific constraints discovered from code, tests, and existing docs. Do not turn one project's conventions into universal rules.
8. Never copy secrets, personal holdings, access tokens, logs, databases, or archived conversations into default agent context.
9. Keep a live handoff document for the active task: goal, decisions, workspace changes, verification, next actions, and risks. Treat it as portable working memory, not a chronological chat transcript.

## Workflow

1. Find the Git root and inspect existing agent entries, documentation sizes, test commands, and verification scripts. Use `rg` and small excerpts; do not read archives or whole generated files.
2. For an existing project, inventory valuable facts before moving them. Preserve hard constraints, non-obvious pitfalls, platform limits, and verification steps.
3. Create or repair the context pack using the guide, including `docs/ai/HANDOFF.md` and a project-local handoff helper. Move chronology and old conversations to an archive and keep them out of the default read path.
4. Create only the tool entrypoints actually used by the project. Each should point back to the root contract and stay small.
5. Run `scripts/audit_context.py --strict`, then the project's real tests and syntax checks. Fix environment-dependent tests instead of documenting a permanent failure.
6. Before finishing substantive work, replace stale content in `HANDOFF.md` and run the handoff check. Update only the affected durable document: feature/API/symbol routing in `FEATURE_INDEX.md`, stable cross-module facts in `ARCHITECTURE.md`, current issues in `STATE.md`, and completed user-visible work in `CHANGELOG.md`.
7. When the project authorizes automatic cross-device checkpoints, create and push a Git checkpoint after verification. Skip it when unrelated changes are present, secrets are detected, or the remote is unavailable; report the reason.

Do not commit or push unless the user asked or the repository's collaboration contract explicitly authorizes automatic checkpoints. Report which checks ran and any remaining environment limitation.

## Context Budget

- Root entry: aim for 1–3 KB, hard audit limit 6 KB.
- Tool-specific pointer: aim under 1 KB, hard audit limit 4 KB.
- Live handoff: keep it concise and task-scoped; replace completed state instead of appending a transcript.
- Feature index: keep rows searchable; avoid prose duplicated from architecture.
- Supporting document: read only the relevant heading or matching rows.
- Never default-load archives, historical conversations, databases, logs, or minified/generated files.

## Supporting Resources

- [Context pack guide](references/context-pack.md): document roles, templates, migration, and completion rules.
- [Agent entrypoints](references/agent-entrypoints.md): short entrypoint patterns for Codex, Claude, Gemini, Cursor, and Copilot.
- `scripts/audit_context.py`: validate required files, size budgets, and local Markdown links.
- `scripts/handoff.py`: initialize, update metadata, validate, show, and checkpoint the live handoff.
- `scripts/install_skill.py`: install or update this Skill for Codex (`$CODEX_HOME/skills` or `~/.codex/skills`) and Claude Code (`~/.claude/skills`); `--target` can select `auto`, `all`, `codex`, or `claude`.
