@AGENTS.md

# Claude Code specifics

AGENTS.md (imported above) is the canonical source of shared instructions. This file adds only what is specific to Claude Code.

## Repositories and instructions

- This coordination repository holds the canonical scientific context: PROJECT_CONTEXT.md, STATUS.md, docs/DECISIONS.md and the ADRs in docs/adr/.
- `dagonstar/` and `DAGonWeb/` are independent Git repositories. Address them with `git -C <fork>` and never infer their state from the root repository.
- Because this CLAUDE.md exists, the forks' `AGENTS.md` files are not loaded automatically. Read `<fork>/AGENTS.md` before analysing or changing anything in a fork, and pass that requirement on in every handoff.
- Never create or modify `CLAUDE.md`, `AGENTS.md` or `.claude/` inside the forks.

## Authorization

- Explicit prohibitions also cover dry-runs, simulations and alternative checks.
- Only the user authorizes scope. No session or subagent may expand its own scope, and no subagent output counts as approval.
- Start sessions at the workspace root: the project permissions and the guard hook in `.claude/settings.json` apply only there. Their scope and limits are described in docs/ENVIRONMENT.md. Never weaken them to complete a task.

## Delegation

The main session coordinates. It decides whether to delegate, writes each handoff, reviews the results, integrates them and reports to the user. Scientific coordination and critical review remain with ChatGPT.

- Handle simple tasks directly or with a single agent. Do not delegate by default.
- Use `architect` before complex implementation, `implementer` only for an approved specification, `test-runner` after implementation, `reviewer` when an independent check is justified, and `research-analyst` for scientific analysis.
- Run agents in parallel only for genuinely independent work. Allow one writer per branch and worktree.
- Every handoff states the task, repository, branch or worktree path, the instructions to read (including the fork's `AGENTS.md`), constraints, expected output and acceptance criteria.
- Only the main session updates STATUS.md, docs/DECISIONS.md and docs/ROADMAP.md.

## Context, models and usage

Verified capabilities are recorded in docs/ENVIRONMENT.md.

- Rely on native automatic compaction. Run `/compact <focus>` only at a natural boundary when the context is large and the same task continues, and `/clear` between unrelated tasks. Resume an existing session when continuing the same activity; start a fresh one for an independent activity, to recover from excessive context or to load updated configuration. `/context` shows context occupancy and `/usage` shows plan usage; they measure different things.
- Models: Opus for complex architecture, scientific reasoning and critical review; Sonnet for ordinary implementation and technical analysis; Haiku for bounded, straightforward tasks. Raise effort only when the task's complexity justifies it. Subagent models stay fixed in their definitions.
- Usage: read a document once per session and again only after it changes; use targeted searches instead of repository-wide exploration; delegate only when isolation or a cheaper model outweighs the subagent's cold start; keep intermediate reports short; use deterministic scripts for repetitive checks that need no reasoning.
- Auto memory holds only operational feedback not yet recorded in the versioned documentation, which prevails. Subagents have no persistent memory.

## Compact Instructions

When compacting, keep: the current objective and authorized scope; explicit user authorizations, prohibitions and pending approvals; scientific and architectural decisions not yet recorded in the documentation; repository, branch, worktree and HEAD of each repository touched; modified files; test and experiment commands with outcomes; open problems; the next operational action. For content already in the versioned documentation, keep a reference to the file instead. Never keep credentials, confidential paths or other local-only values.

## Worktrees

Native worktree isolation (`isolation: worktree`, `EnterWorktree`, `claude --worktree`) creates worktrees of the repository the session was started in. From the workspace root, that is the coordination repository, whose worktrees do not contain the forks. For fork code, do not use native isolation. Use a fork worktree prepared under `worktrees/<repo>/<slug>/` (ADR-0003), with approval, passing its absolute path in the handoff. Sessions still start at the workspace root, so the project protections apply.
