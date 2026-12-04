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

## Worktrees

Native worktree isolation (`isolation: worktree`, `EnterWorktree`, `claude --worktree`) creates worktrees of the repository the session was started in. From the workspace root, that is the coordination repository, whose worktrees do not contain the forks. For fork code, do not use native isolation. Use either a fork worktree prepared under `worktrees/<repo>/<slug>/` (ADR-0003), with approval, passing its absolute path in the handoff, or a session started in the intended repository.
