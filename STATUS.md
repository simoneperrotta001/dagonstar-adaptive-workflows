# Project status

**Last update:** 3 December 2026 (end-of-day checkpoint)  
**Current state:** Steps 14–19 completed. No step is currently authorized.  
**Next step:** Step 20 — Multi-agent architecture and custom subagents, to start only after explicit authorization.

## Completed steps

| Step | Outcome |
|---|---|
| 14 | GitHub SSH authentication |
| 15 | Claude account privacy settings "Location metadata" and "Help improve our AI models" disabled |
| 16 | Claude Code migration plan approved with clarifications |
| 17 | Private repository initialized. First commit `e2895957cfa37bc09ff88c77b8ecb43ae162e410`, push verified |
| 18 | Forks cloned with `origin`/`upstream`, push to upstream disabled, local identity with GitHub noreply address. Commit `78fe75464a59be83f2b5e0782ef2f211d4ab8bc6`, push verified |
| 19 | ADRs 0001–0003 accepted (workspace structure, Git strategy, worktrees). Empty directories removed, `/worktrees/` ignored. Baseline tags created and pushed to the forks' `origin`. Documentation translated into English. The closing commit is the one that introduces this version of the file; its SHA will be recorded at the next update |

## Repositories

| Repository | Path | Branch and tracking | Reference |
|---|---|---|---|
| `simoneperrotta001/dagonstar-adaptive-workflows` (private) | `.` | `main` → `origin/main` | Step 19 closing commit, after `78fe754` |
| `simoneperrotta001/dagonstar`, upstream `DagOnStar/dagonstar` | `dagonstar/` | `main` → `origin/main` | HEAD `c5ae84a`, clean |
| `simoneperrotta001/DAGonWeb`, upstream `DagOnStar/DAGonWeb` | `DAGonWeb/` | `main` → `origin/main` | HEAD `efcf77b`, clean |

No development branch or worktree exists yet.

## Baseline SHAs

| Repository | Full SHA | Git reference |
|---|---|---|
| DAGonStar | `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b` | Annotated tag `thesis-baseline-2026-12-03` (object `380c51a5`), local and on `origin` |
| DAGonWeb | `efcf77b4ebe9dd63debb762349c0c0c57b9f1f29` | Annotated tag `thesis-baseline-2026-12-03` (object `78390f2b`), local and on `origin` |
| DAGonStar declared by DAGonWeb | `f62ceea7757ae313ce8d7fc6130896c9e7e83326` | Upstream tag `v3.0.0` |

The DAGonWeb baseline (with DAGonStar `f62ceea`) is separate from the integrated development environment (with DAGonStar `c5ae84a`), whose compatibility is not assumed. Details in [docs/BASELINE.md](docs/BASELINE.md).

## Approved decisions

Recorded in [docs/DECISIONS.md](docs/DECISIONS.md), with rationale and consequences in [docs/adr/](docs/adr/). Key points: private coordination repository with nested, ignored forks; fork `main` mirrors upstream; development on `feature/*`, `fix/*`, `experiment/*` and `docs/*` branches; worktrees only for parallel work; English for all technical and scientific artifacts, Italian for conversations and operational reports.

## Open decisions

- Target branch of future upstream pull requests (`main` or `development`).
- Institutional rules on AI use, including disclosure in public commits, and constraints on scientific publication.
- Supervisor confirmation of the scientific self-sufficiency of objective 1. Baseline, metrics and adaptive strategy remain open.
- To verify in later steps: Claude Code `isolation: worktree` with nested repositories (Step 20), permissions of local transcripts and sandbox (Step 22).

## Operational and security constraints

The full constraints are in [AGENTS.md](AGENTS.md). The most relevant for the next session:

- Manual approval mode. Commits, pushes, merges and pull requests only with explicit approval. Explicit prohibitions also cover `--dry-run` and simulations.
- No push to upstream. No installation, global configuration changes or `sudo`.
- Do not touch the previous thesis repositories, existing environments or the existing LLM services.
- The audit stays unchanged byte for byte (SHA-256 `de92cfeddcae1a5f2966c07133b77896629ca16cfadc84b73f25467ba3d72319`) and is excluded from exports and public repositories.
- No massive documentation checks through subagents.

## Resuming the next session

1. Read `AGENTS.md`, `PROJECT_CONTEXT.md`, this file and `docs/DECISIONS.md`.
2. Check the state: `git status -sb` and `git log -1` in the three repositories, plus `git -C dagonstar rev-parse thesis-baseline-2026-12-03^{commit}` and the same command in `DAGonWeb`.
3. Record the SHA of the Step 19 closing commit in this file.
4. Wait for the user's authorization of Step 20 (multi-agent architecture and custom subagents). Its first task is to verify the behaviour of `isolation: worktree` with the nested forks before any subagent configuration.
