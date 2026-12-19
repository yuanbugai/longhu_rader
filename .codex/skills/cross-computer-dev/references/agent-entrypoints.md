# Agent Entrypoints

Create only the files used by the project. Each entrypoint should stay under 1 KB and route to the repository contract; never duplicate the full manual.

## Codex

- Native durable entrypoint: root `AGENTS.md`; nested `AGENTS.md` may add subtree-specific rules.
- Reusable workflow: install this Skill into `$CODEX_HOME/skills` or `~/.codex/skills`.
- Project-specific commands, architecture, and tests belong in the repository, not in the global Skill.

## Claude Code

```markdown
# CLAUDE.md

@AGENTS.md

Read only the on-demand project documents relevant to the current task.
```

Keep the import on its own line and avoid importing every supporting document.

## Gemini CLI

```markdown
# GEMINI.md

Read the repository root AGENTS.md first. Follow its document routing and read only task-relevant sections.
```

## Cursor

Prefer project rules under `.cursor/rules/`:

```markdown
---
description: Project entry and progressive context
alwaysApply: true
---

Read AGENTS.md first and follow its document routing. Do not default-load archives or large generated files.
```

Add path-scoped `.mdc` rules for `web/**`, `backend/**`, or other high-risk subtrees. Keep a short legacy `.cursorrules` pointer only when older Cursor versions must be supported.

## GitHub Copilot

Repository-wide file:

```markdown
# Copilot Project Instructions

Read AGENTS.md first. Use rg to locate large-file symbols and follow docs/ai/VERIFY.md for validation.
```

Path-specific files under `.github/instructions/*.instructions.md`:

```markdown
---
applyTo: "frontend/**"
---

- Keep changes within the native frontend stack.
- Escape dynamic HTML with the existing helpers.
- Run the documented syntax and browser checks.
```

Do not copy architecture tables into each path-specific file.
