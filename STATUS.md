# Project status

**Last update:** 4 December 2026  
**Current state:** Steps 14–22 completed. Step 22 (context compaction, memory, model selection and Claude Pro quota optimization) was approved after the ChatGPT review, committed and pushed. The repository is still private, pending republication by the user.  
**Next action:** Step 23, selective synchronization with ChatGPT. Not started; it requires explicit authorization.

## Completed steps

| Step | Outcome |
|---|---|
| 14 | GitHub SSH authentication |
| 15 | Claude account privacy settings "Location metadata" and "Help improve our AI models" disabled |
| 16 | Claude Code migration plan approved with clarifications |
| 17 | Private repository initialized. First commit `e2895957cfa37bc09ff88c77b8ecb43ae162e410`, push verified |
| 18 | Forks cloned with `origin`/`upstream`, push to upstream disabled, local identity with GitHub noreply address. Commit `78fe75464a59be83f2b5e0782ef2f211d4ab8bc6`, push verified |
| 19 | ADRs 0001–0003 accepted (workspace structure, Git strategy, worktrees). Empty directories removed, `/worktrees/` ignored. Baseline tags created and pushed to the forks' `origin`. Documentation translated into English. Closing commit `5c1cf99250dfbed1e95d048aef239c49e32b1cc8`, push verified |
| 20 | Completed on 4 December 2026. Root `CLAUDE.md` (imports `AGENTS.md`) and five subagents in `.claude/agents/` created. Claude Code 2.1.335 capabilities verified and recorded in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md). Native worktree isolation targets the session's repository, so the fallback is recorded in ADR-0003 and CLAUDE.md. Second session, same day, after the ChatGPT review: CLAUDE.md and its AGENTS.md import were loaded and all five agents were discovered. `reviewer` was restricted to Read, Grep and Glob, which takes effect at the next session start. The read-only `architect` smoke test passed (the `dagon/agentic/` handoff); it quoted the project instructions, kept the repository boundaries, changed no files, and its cited lines were spot-checked. The worktree test was approved but stopped before execution, because the default `worktree.baseRef: fresh` fetches from `origin`. The empirical verification is deferred until needed and `worktree.baseRef` is unchanged. The persistent `reviewer` definition contains only Read, Grep and Glob |
| Visibility (4 December 2026) | Coordination repository made public by the user, then temporarily private again. Read-only privacy audit, then history remediation in an isolated local clone: original workstation audit removed, personal and unnecessary infrastructure details generalized in all historical documents, commit email replaced by the GitHub noreply address, messages, author names and dates preserved. Published with one approved `--force-with-lease`. The workspace was migrated without restoring removed content and the Step 20 changes were preserved exactly. Verified backups and the original audit are kept outside the repository. Public-repository policy recorded in AGENTS.md, DECISIONS and ADRs 0001–0003. Step 23 renamed |

| 21 | Completed on 4 December 2026, approved after the ChatGPT review. Project settings with granular permissions, `PreToolUse` guard hook with tests, `status-update` skill, no rules, sandbox not enabled. Ignored local files hold confidential paths. Details in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md). The hook was observed active in the running session; permission rules and the skill need a new session for full observation. Final validation (4 December 2026), with corrections to the guard only: fallback for a missing local configuration and blocking on an invalid one, tamper protection for the guard and settings, push validation on the actual remote and refspecs (the remote was previously not resolved when omitted, and only `HEAD` was scanned), deny for local-only files in commits and pushes, prompts for redirections, `git -c` and behaviour-changing environment variables, deny before ask, no absolute paths in messages. 17 guard tests pass (7 added as regressions), with synthetic inputs and temporary repositories only. Allow rules unchanged. Forks unchanged |
| 22 | Completed on 4 December 2026, approved after the ChatGPT review. Running Claude Code verified as 2.1.336 (2.1.335 no longer installed). Policy for context, models, effort, usage and auto memory, plus a "Compact Instructions" section, added to CLAUDE.md; verified capabilities in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md); decisions in [docs/DECISIONS.md](docs/DECISIONS.md). `attribution.commit` and `attribution.pr` set to empty strings in `.claude/settings.json` (user decision: sole human authorship; history unchanged). Subagents, permissions and guard unchanged. Step 21 runtime checks: `reviewer` listed with Read, Grep and Glob only; a single `test-runner` smoke test showed the guard denying a subagent's `git stash drop` and the agent reporting Haiku; `/status-update` is user-invoked only and hidden from the model's skill list, so its availability needs the user to type it. Local permissions: `~/.claude` `700`, transcripts `600`, no change needed. After the review, two clarifications: session resumption is preferred but not mandatory (CLAUDE.md), and negative security tests use only synthetic inputs or controlled fixtures (AGENTS.md); the smoke test's real `git stash drop` is not to be repeated. Guard tests pass. Modified files: `AGENTS.md`, `.claude/settings.json`, `CLAUDE.md`, `STATUS.md`, `docs/DECISIONS.md`, `docs/ENVIRONMENT.md`, `docs/ROADMAP.md`. Forks unchanged |

## Repositories

| Repository | Path | Branch and tracking | Reference |
|---|---|---|---|
| `simoneperrotta001/dagonstar-adaptive-workflows` (private, to be republished) | `.` | `main` → `origin/main` | Step 21 commit "Configure Claude Code permissions, guard hook and status skill" on top of `f886a4c`, pushed to `origin/main`. SHAs refer to the rewritten history |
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

Recorded in [docs/DECISIONS.md](docs/DECISIONS.md), with rationale and consequences in [docs/adr/](docs/adr/). Key points: public coordination repository (after remediation) with nested, ignored forks; confidential material outside version control; fork `main` mirrors upstream; development on `feature/*`, `fix/*`, `experiment/*` and `docs/*` branches; worktrees only for parallel work; English for all technical and scientific artifacts, Italian for conversations and operational reports.

## Open decisions

- Target branch of future upstream pull requests (`main` or `development`).
- Institutional rules on AI use, including disclosure in public commits, and constraints on scientific publication.
- Supervisor confirmation of the scientific self-sufficiency of objective 1. Baseline, metrics and adaptive strategy remain open.
- Republication of the coordination repository by the user. Commits previously published may remain reachable on GitHub by direct SHA until GitHub's cleanup; a GitHub Support request is possible but not authorized.
- Sonnet assignments (`implementer`, `research-analyst`) not yet observed in a subagent.
- `/status-update` availability to be confirmed by the user typing it. Accepted guard limits are listed in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).
- Activation of the attribution setting in subsequent sessions (the Step 22 commit was created in the session that introduced it, with an explicit message and no trailer).
- Configuration scope when a session starts inside a nested repository (documented as not loading the root settings; not observed).
- Defaults of `precomputeCompactionEnabled` and `autoDreamEnabled` not verified; neither is set.
- The fork's `py_compile` verification command does not cover `dagon/agentic/*.py` (`dagonstar/AGENTS.md:89`). Handoffs for agentic work must add it explicitly.
- Step 23 (next activity): selective synchronization with ChatGPT. Not started.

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
2. Check the state: `git status -sb` in the three repositories. Expect the forks clean at their baseline tags and the coordination repository clean at the Step 22 commit, aligned with `origin/main`.
3. On the first authorized commit, confirm that no Claude trailer is added.
4. Wait for the authorization of Step 23.
