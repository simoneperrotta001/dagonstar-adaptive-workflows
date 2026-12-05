# ADR-0003 — Worktrees for parallel activities

- **Status:** accepted on 3 December 2026
- **Date:** 3 December 2026

## Context

Parallel activities, including multi-agent ones, on the same repository require isolation. Git 2.43 provides `worktree add/list/lock/move/prune/remove/repair` but not the relative-path option (introduced in Git 2.48): the links between worktrees and their repository use absolute paths. The forks are nested and ignored, so a worktree of the private repository does not contain them.

## Decision

**Usage**

- Worktrees are used only for genuinely parallel activities. Sequential work happens in the main checkout, on a dedicated branch.
- No permanent worktree without a need.

**Paths**

- Worktrees are created in `worktrees/<repo>/<slug>/`, where `<repo>` is `dagonstar`, `DAGonWeb` or `private` (the coordination repository; the slug is kept) and `<slug>` is the branch name with `/` replaced by `-`.
- The `/worktrees/` directory is ignored by the coordination repository and is outside the fork directories.
- Example: `git -C dagonstar worktree add ../worktrees/dagonstar/feature-x -b feature/x thesis-baseline-2026-12-03`.

**One-to-one assignment**

- Each activity has one branch, one worktree and at most one writing agent. Git prevents checking out the same branch in two worktrees.
- `STATUS.md`, `docs/DECISIONS.md` and `docs/ROADMAP.md` are modified only by the main session in the coordination repository's main checkout, to avoid conflicts.

**Nested repositories**

- A worktree of the coordination repository (`worktrees/private/...`) contains only versioned files: no forks, environments or ignored outputs. It is used only for documentation work.
- For code, a worktree of the relevant fork is created.

**Claude Code**

- `claude --worktree` and `isolation: worktree` create worktrees of the session's repository in `.claude/worktrees/`, which is excluded in the coordination repository and in the forks.
- Step 20 verification, based on the installed binary and the documentation and not yet tested empirically: the repository is the Git root of the session's start path. A session started at the root therefore produces a worktree of the coordination repository, without the forks. Native isolation is not used for fork code. The fallback is a fork worktree prepared under `worktrees/<repo>/<slug>/` and passed to the agent by absolute path, or a session started in the intended repository.
- Step 20 empirical test (4 December 2026): authorized for the coordination repository, but stopped before execution. With `worktree.baseRef` at its default `fresh`, the 2.1.335 binary fetches `origin/<default-branch>` before `git worktree add` (log string `[worktree] fetch of origin/`, with a fallback to HEAD on failure). The test required no network access or fetches, and that could not be guaranteed. Repository selection therefore remains unverified empirically. Running the test without network access requires `worktree.baseRef: head` in a project settings file. That is a configuration change, which needs separate approval. The empirical verification is deferred until native isolation is actually needed; `worktree.baseRef` stays at its default.

**Environments**

- Amended in Step 24 (5 December 2026). The reference environments of the baseline configurations are not tied to a checkout: they live in the ignored root `venvs/<environment-id>/` and install DAGonStar non-editable, pinned to a commit ([environments/README.md](../../environments/README.md)).
- A development worktree that runs code may have its own `.venv`, created only when parallel development justifies it. `.venv/` is excluded through `.git/info/exclude`, which is shared by all worktrees of the same repository. Editable installs point to the worktree path and use the resolved constraints of the corresponding reference environment, once recorded.

**Integration and review**

- Before integration: diff against the base (`git diff <base>...<branch>`), checks required by the official `AGENTS.md` files run in the worktree, review.
- Integration happens in the main checkout, after approval.

**Safe cleanup**

- `git worktree remove <path>`, which refuses worktrees with changes or untracked files, then `git branch -d <branch>`, which refuses unmerged branches, and finally `git worktree prune`.
- `--force` and `-D` only with approval.
- A long-lived worktree is protected with `git worktree lock --reason`.

## Consequences

- The workspace must not be moved. If it is moved, use `git worktree repair`.
- Tools launched from the root must exclude `worktrees/`.
- Worktrees are listed with `git worktree list` in each of the three repositories.
