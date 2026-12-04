# Project status

**Last update:** 4 December 2026  
**Current state:** Steps 14–23 completed. Step 23 (selective synchronization with ChatGPT) was approved after the final ChatGPT review, committed and pushed. The coordination repository is public again, republished by the user.  
**Next action:** Step 24, isolated environments, testing and CI/CD. Not started; it requires explicit authorization.

## Completed steps

| Step | Outcome |
|---|---|
| 14 | GitHub SSH authentication |
| 15 | Claude account privacy settings "Location metadata" and "Help improve our AI models" disabled |
| 16 | Claude Code migration plan approved with clarifications |
| 17 | Private repository initialized. First commit `e2895957cfa37bc09ff88c77b8ecb43ae162e410`, push verified |
| 18 | Forks cloned with `origin`/`upstream`, push to upstream disabled, local identity with GitHub noreply address. Commit `78fe75464a59be83f2b5e0782ef2f211d4ab8bc6`, push verified |
| 19 | ADRs 0001–0003 accepted (workspace structure, Git strategy, worktrees). Empty directories removed, `/worktrees/` ignored. Baseline tags created and pushed to the forks' `origin`. Documentation translated into English. Closing commit `5c1cf99250dfbed1e95d048aef239c49e32b1cc8`, push verified |
| 20 | Completed on 4 December 2026. Root `CLAUDE.md` importing `AGENTS.md` and five subagents in `.claude/agents/`. `architect` smoke test passed; native worktree test stopped before execution and deferred. Capabilities in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md), decisions in [docs/DECISIONS.md](docs/DECISIONS.md), worktree fallback in [ADR-0003](docs/adr/0003-git-worktrees.md) |
| Visibility (4 December 2026) | Privacy audit and history remediation of the coordination repository (audit removed, personal and infrastructure details generalized, noreply commit email), published with one approved `--force-with-lease`. Backups and the original audit kept outside the repository. Made public again by the user during Step 23, before its completion. Details in [docs/DECISIONS.md](docs/DECISIONS.md) |
| 21 | Completed on 4 December 2026, approved. Granular project permissions, `PreToolUse` guard hook with regression tests, user-invoked `status-update` skill; no rules, no sandbox; confidential paths only in ignored local files. Details in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) |
| 22 | Completed on 4 December 2026, approved. Claude Code 2.1.336; context, model, effort, usage and memory policy and "Compact Instructions" in CLAUDE.md; empty `attribution.commit` and `attribution.pr` (sole human authorship); negative security tests only with synthetic inputs (AGENTS.md). `reviewer` tools and guard enforcement on subagent calls observed. Details in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) and [docs/DECISIONS.md](docs/DECISIONS.md) |
| 23 | Completed on 4 December 2026, approved after the final ChatGPT review. `scripts/review_export.py` exports explicitly selected files, diffs, baseline comparisons, repository state and local evidence as one verbatim Markdown artifact under the ignored `exports/`; tests in `tests/`. Review corrections: repository directories that are symlinks refused, output restricted to `exports/` with symlink checks, protected paths and `exports/` hidden in diffs and comparisons, renames of protected files detected, content exports require the local confidentiality configuration; the guard denies committing or pushing `exports/` of the coordination repository. Documentation duplication reduced as approved. Decisions in [docs/DECISIONS.md](docs/DECISIONS.md) |

## Repositories

| Repository | Path | Branch and tracking | Reference |
|---|---|---|---|
| `simoneperrotta001/dagonstar-adaptive-workflows` (public) | `.` | `main` → `origin/main` | Step 23 commit "Add deterministic review export for ChatGPT synchronization" on top of `952d250`, pushed. SHAs refer to the rewritten history |
| `simoneperrotta001/dagonstar`, upstream `DagOnStar/dagonstar` | `dagonstar/` | `main` → `origin/main` | HEAD `c5ae84a`, clean |
| `simoneperrotta001/DAGonWeb`, upstream `DagOnStar/DAGonWeb` | `DAGonWeb/` | `main` → `origin/main` | HEAD `efcf77b`, clean |

No development branch or worktree exists yet.

## Baseline

The canonical baseline SHAs and tags (`thesis-baseline-2026-12-03` in both forks) are in [docs/BASELINE.md](docs/BASELINE.md).

## Approved decisions

Recorded in [docs/DECISIONS.md](docs/DECISIONS.md), with rationale and consequences in [docs/adr/](docs/adr/). Key points: public coordination repository (after remediation) with nested, ignored forks; confidential material outside version control; fork `main` mirrors upstream; development on `feature/*`, `fix/*`, `experiment/*` and `docs/*` branches; worktrees only for parallel work; English for all technical and scientific artifacts, Italian for conversations and operational reports.

## Open decisions

- Target branch of future upstream pull requests (`main` or `development`).
- Institutional rules on declaring the use of AI tools in the thesis and in publications, to be verified. This is separate from the Git convention that commits carry Simone Perrotta as sole author.
- Supervisor confirmation of the scientific self-sufficiency of objective 1. Baseline, metrics and adaptive strategy remain open.
- Commits published before the history remediation may remain reachable on GitHub by direct SHA until GitHub's cleanup; a GitHub Support request is possible but not authorized.
- Sonnet assignments (`implementer`, `research-analyst`) not yet observed in a subagent.
- `/status-update` availability to be confirmed by the user typing it. Accepted guard limits are listed in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).
- Activation of the attribution setting in subsequent sessions (the Step 22 commit was created in the session that introduced it, with an explicit message and no trailer).
- Configuration scope when a session starts inside a nested repository (documented as not loading the root settings; not observed). Sessions start at the root.
- Defaults of `precomputeCompactionEnabled` and `autoDreamEnabled` not verified; neither is set.
- The fork's `py_compile` verification command does not cover `dagon/agentic/*.py` (`dagonstar/AGENTS.md:89`). Handoffs for agentic work must add it explicitly.
- Accepted limitations of the review exporter, listed in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md): pattern-based scan, untracked copies of protected files recognised only by content, worktrees not yet selectable, checks and writes not atomic against concurrent workspace changes.

## Operational and security constraints

The full constraints are in [AGENTS.md](AGENTS.md). The most relevant for the next session:

- Manual approval mode. Commits, pushes, merges and pull requests only with explicit approval. Explicit prohibitions also cover `--dry-run` and simulations.
- No push to upstream. No installation, global configuration changes or `sudo`.
- Do not touch the previous thesis repositories, existing environments or the existing LLM services.
- The original workstation audit stays unchanged byte for byte (SHA-256 `de92cfeddcae1a5f2966c07133b77896629ca16cfadc84b73f25467ba3d72319`), outside version control, and is never published.
- Before every push to any of the three repositories, run the confidentiality check required by AGENTS.md.
- No massive documentation checks through subagents.

## Resuming the next session

1. `CLAUDE.md` now loads `AGENTS.md` automatically. Read this file and `docs/DECISIONS.md`.
2. Check the state: `git status -sb` in the three repositories. Expect the forks clean at their baseline tags and the coordination repository clean at the Step 23 commit, aligned with `origin/main`.
3. On the first authorized commit, confirm that no Claude trailer is added.
4. Wait for the authorization of Step 24.
