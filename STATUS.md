# Project status

**Last update:** 8 December 2026  
**Current state:** Steps 14–24 completed. Step 24 (isolated environments, testing and CI/CD) closed on 8 December 2026 after a positive independent review of Step 24.6.3 (reported by the user): reference environments A, B and C, controlled testing (193 successful executions of 156 distinct tests), `Coordination CI` and `Reference CI` (technical validation), and selective cleanup of local evidence after a verified private backup. Full functional and scientific baseline validation remains pending under Step 25. Steps 25.1 (preflight and preliminary static mapping), 25.2 (focused static study of task definition and validation) and 25.3 (static study of assisted creation) completed and approved on 8 December 2026. They are a static study, not experimental validation.  
**Next action:** Step 25.4 (validation protocol design), not authorized. Steps 25.5 and 25.6 are not authorized.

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

## Step 24 progress (5 December 2026)

The entries below are chronological: expressions such as "uncommitted" or "awaiting review" describe the state at the time of each entry. The current state is given by the closures of Steps 24.3 and 24.4 and by the header.

| Phase | Outcome |
|---|---|
| 24.1 | Read-only verification of repository state, prerequisites, dependencies and tests. All references match [docs/BASELINE.md](docs/BASELINE.md); the three repositories were clean and aligned with their remote-tracking branches. Findings in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) |
| 24.2 | Design and static inspection, accepted by ChatGPT with corrections. It identified the context-script request to ipinfo.io, the Docker and Kubernetes constructors, the `/tmp` scratch base and checkout imports in the upstream tests |
| 24.3 | Specification preparation, coordination repository only, uncommitted. New: `environments/` (README, A specification, C derivation and derived requirements, provisional build constraints), `scripts/environment_spec.py`, `tests/test_environment_spec.py`. Amended: ADR-0001, ADR-0003, ENVIRONMENT, DECISIONS, BASELINE, ROADMAP, this file. Review correction: `environment_spec.py` now requires the repository directory to be its own Git top level, with a regression test. No environment, installation, upstream test run, fork change or commit |

Coordination test evidence for Step 24.3 (synthetic fixtures only; no upstream tests or examples):

| Where | Python | Command | Result |
|---|---|---|---|
| ChatGPT environment, before the review correction | 3.12.16 | `python3 -m unittest discover -s tests -p 'test_environment_spec.py' -v` | 25 tests passed, 1.193 s, exit 0 |
| Workstation, after the review correction | 3.12.3 | same command | 26 tests passed, 1.081 s reported by unittest, exit 0 |
| Workstation | 3.12.3 | `python3 -m unittest discover -s tests -v` | 48 tests passed (review exporter and environment specification), 4.103 s, exit 0 |
| Workstation | 3.12.3 | `python3 scripts/environment_spec.py check environments/dagonweb-integrated-c5ae84a/derivation.json` | Output matches the derivation, exit 0 |

Installation of environment A (authorized phases 0–5, 5 December 2026) **failed** in phase 2. Preflight and environment phases passed: CPython 3.12.3, pip 24.0, `include-system-site-packages = false`, user site disabled, `sys.path` limited to the system standard library and the venv. DAGonStar `c5ae84a` was cloned from GitHub at the pinned commit and its metadata built with the constrained backend. pip then stopped with `ResolutionImpossible` after 8.9 s: DAGonStar requires `paramiko==3.4.1` and the unpinned `fabric3`, but every `fabric3` version available as a wheel (1.11.1.post1 to 1.14.post1) requires `paramiko<3.0`. Under the binary-only policy, sdist-only `fabric3` versions were not considered; whether any of them would resolve is unverified. Nothing was installed beyond pip. As authorized, `venvs/dagonstar-c5ae84a/`, the temporary directory and the evidence in `exports/evidence/step24/dagonstar-c5ae84a/` are kept, not removed. The installation script is `exports/proposals/step24-env-a-install.sh` (local, ignored).

Authorized read-only investigation of the conflict (5 December 2026): public PyPI and GitHub requests, source archives under the ignored `exports/investigations/step24-fabric3/` read without execution. Findings summarized in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) and `findings.md` there. Proposed, not executed: pin `fabric3` 1.10.2.post3 by URL and SHA-256, retry script `exports/proposals/step24-env-a-retry.sh` and pin draft `exports/proposals/step24-fabric3-pin.txt` (only `bash -n` and static parsing of the embedded Python). The failed environment and evidence are preserved; the retry uses `-attempt2` paths.

Second installation of environment A (authorized, 5 December 2026): `environments/fabric3-pin.txt` created, `--use-pep517` added to the script, phases 0–7 all exit 0.

| Level | Result for `dagonstar-c5ae84a` (`venvs/dagonstar-c5ae84a-attempt2/`) |
|---|---|
| Installation | CPython 3.12.3, pip 24.0, isolated venv; 34 resolved items (32 PyPI wheels, DAGonStar from Git, the approved Fabric3 archive); install phase 19.0 s; exactly two source builds, both with setuptools 79.0.1 as wheel generator |
| Dependency consistency | `pip check` clean; 35 distributions (pip included), none outside the venv, no duplicates; Fabric3 1.10.2.post3, paramiko 3.4.1 |
| Provenance | DAGonStar `commit_id` `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b`, 87 of 87 expected files identical to the Git tree (`dagon/pyshm.so` not packaged), 3 console scripts present; Fabric3 27 of 27 modules identical to the verified archive, top-level `fabric` and `fabfile` only |
| Functional compatibility | Not verified at installation time (see the smoke checkpoint below; tests and examples not run) |

First attempt environment and evidence unchanged; forks clean at their baselines.

Smoke validation and reproducibility checkpoint of environment A (authorized, 5 December 2026), after ChatGPT accepted the installation, consistency and provenance results:

- The smoke script was strengthened (before and after snapshots of paths, file SHA-256 and link targets, recorded also on failure; closed proxy port checked). `bash -n` passed; SHA-256 `0fb761d84dff51ee9fd70f9cc8d1b217c4fb81fcf88492daa3d71e34a04e91d4`.
- Smoke passed: 12 modules imported from the venv, `fabric` not imported, `--help` of the three console scripts exit 0, venv unchanged (7989 entries), temporary home left empty. These protections are not a sandbox and network access was not monitored.
- Recorded `environments/dagonstar-c5ae84a/constraints.txt` (32 index distributions) and `manifest.json`, derived from the evidence without reinstalling and cross-checked against the installation report, the raw freeze and the 35 installed distributions. No binary reproducibility or verified reinstallation is claimed.

ChatGPT approved A's installation, dependency consistency, provenance, smoke, constraints and manifest (reported by the user, 5 December 2026).

Preparation of environments B and C (authorized, 5 December 2026; coordination repository only, uncommitted, nothing installed or smoke-run). Objective: reusable recording of constraints and provenance, and reviewable B and C procedures.

- Checkpoint verified: coordination `871572f` with the expected uncommitted changes, forks clean at `c5ae84a` and `efcf77b`, A, its evidence and the failed first attempt preserved, B and C absent.
- New `scripts/environment_record.py` (standard library; `check-spec`, `check-report`, `generate`, `verify`) with a `record.json` per environment and `tests/test_environment_record.py`. It replaces the one-off `exports/evidence/step24/record_env_a.py` (kept). `verify` reproduces A's approved `constraints.txt` and `manifest.json` byte for byte from the existing evidence; they were not rewritten.
- Proposed, not executed: `exports/proposals/step24-env-web-install.sh` and `step24-env-web-smoke.sh`, each taking `baseline` (B) or `integrated` (C); only `bash -n`. SHA-256 `11b4e7fc260a697bdf68bc96b4bc5f0f23399f15233ce7de242239160b095fce` and `ebf041620c57116dfd4896eb186384198e15e4de8919f34feaca0a5dcc0e8024`. Their embedded Python for the smoke has never run.
- Static findings in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md). No substantive incompatibility found statically; resolution of B and C is unverified.

| Command (workstation, Python 3.12.3, synthetic fixtures or read-only checks) | Result |
|---|---|
| `python3 -B -m unittest discover -s tests -p 'test_environment_record.py' -v` | 16 tests passed, exit 0 |
| `python3 -B -m unittest discover -s tests -v` | 64 tests passed, exit 0 |
| `python3 -B -m unittest discover -s .claude/hooks -v` | 18 tests passed, exit 0 |
| `python3 -B scripts/environment_spec.py check environments/dagonweb-integrated-c5ae84a/derivation.json` | Matches, exit 0 |
| `environment_record.py verify` on A; `check-spec` on B and C | Identical to the approved files; inputs verified, exit 0 |

ChatGPT approved `environment_record.py`, the three records and the B/C installation procedure, after checking the 16 export digests and reproducing the 16 new tests (reported by the user, 5 December 2026).

Installation of environment B (authorized, 5 December 2026): `bash exports/proposals/step24-env-web-install.sh baseline`, script SHA-256 `11b4e7fc260a697bdf68bc96b4bc5f0f23399f15233ce7de242239160b095fce`, one attempt, all phases exit 0.

| Level | Result for `dagonweb-baseline-efcf77b` (`venvs/dagonweb-baseline-efcf77b/`) |
|---|---|
| Installation | CPython 3.12.3, pip 24.0, isolated venv; 67 resolved items (65 PyPI wheels, DAGonStar from Git, the approved Fabric3 archive, hash verified); install phase 20.2 s; exactly two source builds, both with setuptools 79.0.1 as wheel generator |
| Declarations | 22 requested distributions equal the 22 declared; 20 of 20 `==` pins satisfied; DAGonWeb requirement files identical to their pinned blobs |
| Dependency consistency | `pip check` clean; 68 distributions (pip included), none outside the venv, no duplicates; installed metadata, report and raw freeze agree |
| Provenance | DAGonStar `commit_id` `f62ceea7757ae313ce8d7fc6130896c9e7e83326`, 87 of 87 expected files identical to the Git tree (`dagon/pyshm.so` not packaged), 3 console scripts; Fabric3 27 of 27 modules identical to the archive |
| Preservation | Forks unchanged and clean (ignored files included); A's two venv directories (paths, sizes, times), three evidence directories (contents) and approved artifacts unchanged; `verify` on A passes |
| Functional compatibility | Not verified: B's smoke has not run |

- Resolved independently of A: of 32 index distributions shared with A, only `requests` differs (2.32.3, pinned by DAGonWeb; A 2.34.2). Transitive dependencies that DAGonWeb does not pin resolved to current releases (for example SQLAlchemy 2.1.10, click 8.5.1, numpy 2.5.5, alembic 1.20.1); `pip check` covers declared metadata only, so their compatibility is unverified.
- B's `constraints.txt` and `manifest.json` are not generated: the mechanism requires smoke evidence.
- Evidence in `exports/evidence/step24/dagonweb-baseline-efcf77b/` (sanitized copies in `sanitized/`); temporary directory (listed in `created-paths.txt`) and the environment kept.

ChatGPT approved B's installation after checking the 18 export artifacts, dependency consistency and provenance (reported by the user, 5 December 2026).

Smoke validation of environment B (authorized, 5 December 2026): `bash exports/proposals/step24-env-web-smoke.sh baseline`, script SHA-256 `ebf041620c57116dfd4896eb186384198e15e4de8919f34feaca0a5dcc0e8024`, verified before the run; one attempt, nine phases exit 0.

- 31 third-party and DAGonStar modules imported from B's venv; 41 DAGonWeb modules (all `.py` files under `app/`) imported from an archive of `efcf77b`; `Workflow` accepts the parameters DAGonWeb passes and 21 of 21 DAGonWeb task types resolve to a DAGonStar class with an inspectable signature; Flask 3.0.3, gunicorn 22.0.0, pytest 8.3.4; `--help` of the three console scripts; `fabric` not imported.
- B's venv unchanged (13599 entries), both forks unchanged, temporary home and working directory left empty. A's venv directories, evidence and approved artifacts unchanged. These protections are not a sandbox and network access was not monitored.
- Before generation, three observed facts were added to the limitations in B's `record.json` (wheel build constraint not observed, unpinned dependencies at current releases, `dagon/pyshm.so` not packaged). `environment_record.py generate` then wrote `environments/dagonweb-baseline-efcf77b/constraints.txt` (65 index distributions) and `manifest.json`; `verify` passes on B and on A. No reinstallation or binary reproducibility is claimed.
- Evidence in `exports/evidence/step24/dagonweb-baseline-efcf77b-smoke/` (sanitized copies in `sanitized/`); temporary directory (listed in `created-paths.txt`) kept.

ChatGPT definitively approved environment B (installation, consistency, provenance, smoke, constraints and manifest), after checking the 22 export digests, the 65 dependencies across constraints, manifest and installation report, and that the `record.json` changes are limited to the limitations (reported by the user, 5 December 2026).

Installation of environment C (authorized, 5 December 2026): `bash exports/proposals/step24-env-web-install.sh integrated`, script SHA-256 `11b4e7fc260a697bdf68bc96b4bc5f0f23399f15233ce7de242239160b095fce`, verified before the run, as was the derivation; one attempt, all phases exit 0.

| Level | Result for `dagonweb-integrated-c5ae84a` (`venvs/dagonweb-integrated-c5ae84a/`) |
|---|---|
| Installation | CPython 3.12.3, pip 24.0, isolated venv; 67 resolved items (65 PyPI wheels, DAGonStar from Git, the approved Fabric3 archive, hash verified); install phase 21.7 s; exactly two source builds, both with setuptools 79.0.1 as wheel generator |
| Declarations | Derived requirements verified and unchanged; 22 requested distributions equal the 22 declared; 20 of 20 `==` pins satisfied |
| Dependency consistency | `pip check` clean; 68 distributions (pip included), none outside the venv, no duplicates; installed metadata, report and raw freeze agree |
| Provenance | DAGonStar `commit_id` `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b`, 87 of 87 expected files identical to the Git tree (`dagon/pyshm.so` not packaged), 3 console scripts; Fabric3 27 of 27 modules identical to the archive |
| Preservation | Forks unchanged and clean (ignored files included); venvs of A and B (content), their five evidence directories and approved artifacts identical before and after; `verify` passes on A and B |
| Functional compatibility | Not verified: C's smoke has not run |

- B and C were resolved independently, without constraints of another environment, and have the same 65 index distributions with identical versions, artifact names and SHA-256. They differ in the DAGonStar commit (`f62ceea`, `c5ae84a`). Locally built wheel SHA-256 differ between installations from identical sources (Fabric3 in A, B and C; DAGonStar `c5ae84a` in A and C): they are not artifact provenance.
- C's `constraints.txt` and `manifest.json` are not generated: the mechanism requires smoke evidence.
- Before the run, the guard hook blocked one read-only preparation command because a helper shell function was named like the `snap` package manager; nothing of that command ran. The function was renamed; the guard is unchanged.
- Evidence in `exports/evidence/step24/dagonweb-integrated-c5ae84a/` (sanitized copies in `sanitized/`); temporary directory (listed in `created-paths.txt`) and the environment kept.

ChatGPT approved C's installation after checking the 18 export digests and independently confirming that the 65 index dependencies of B and C are identical in versions, artifacts and SHA-256 (reported by the user, 5 December 2026).

Smoke validation of environment C (authorized, 5 December 2026): `bash exports/proposals/step24-env-web-smoke.sh integrated`, script SHA-256 `ebf041620c57116dfd4896eb186384198e15e4de8919f34feaca0a5dcc0e8024`, verified before the run; one attempt, nine phases exit 0.

- 31 third-party and DAGonStar modules imported from C's venv; 41 DAGonWeb modules from an archive of `efcf77b`; `Workflow` signature accepted and 21 of 21 task types resolved against DAGonStar `c5ae84a`; expected tool versions and `--help` texts; `fabric` not imported. All eleven phase and fork-state outputs are identical to B's.
- C's venv unchanged (13599 entries), both forks unchanged, temporary home and working directory left empty. Venvs and evidence of A and B, C's installation evidence and approved artifacts unchanged. Not a sandbox; network access not monitored.
- Before generation, four observations were added to the limitations in C's `record.json`. `generate` wrote `environments/dagonweb-integrated-c5ae84a/constraints.txt` (65 index distributions) and `manifest.json`; `verify` passes on A, B and C and the derivation check passes. B's and C's constraint lines are identical, and their manifests list the same index versions, artifacts and SHA-256.
- Evidence in `exports/evidence/step24/dagonweb-integrated-c5ae84a-smoke/` (sanitized copies in `sanitized/`); temporary directory (listed in `created-paths.txt`) kept.
- Coordination tests were not rerun in this checkpoint: scripts and tests are unchanged since their last run (64 tests and 18 guard tests passed).

### Step 24.3 checkpoint (5 December 2026)

| Environment | DAGonStar | DAGonWeb | Index distributions | State |
|---|---|---|---|---|
| A `dagonstar-c5ae84a` | `c5ae84a` | not used | 32 | Installed and smoke-validated; constraints and manifest recorded |
| B `dagonweb-baseline-efcf77b` | `f62ceea` | `efcf77b` | 65 | Installed and smoke-validated; constraints and manifest recorded |
| C `dagonweb-integrated-c5ae84a` | `c5ae84a` | `efcf77b` | 65, identical to B | Installed and smoke-validated; constraints and manifest recorded |

| Item | State |
|---|---|
| A, B and C | Installed, verified and smoke-validated; approved |
| Constraints and provenance manifests | Recorded for all three environments; approved |
| Full functional baseline validation | Pending |
| Step 24.4 — Testing | Next activity, not started |
| Step 24.5 — CI/CD | Not started |
| Step 24.6 — Final consolidation, including the selective preservation and cleanup of local exports | Not started |
| Step 25 | Not started |

The smokes establish imports, signature-level compatibility (B, C), versions and help output. They are not functional validation, and no reinstallation from the constraints has been verified. The wheel build constraint has not been observed in use in any environment and remains provisional.

### Closure of Step 24.3 (5 December 2026)

ChatGPT concluded the independent review of Step 24.3 positively, after verifying the artifacts of A, B and C (reported by the user). Authorized: this record, the coordination and guard tests, the manifest verifications, the confidentiality checks, one commit and a normal push to `origin/main` of the coordination repository. Not authorized: any phase of Step 24.4, including a network namespace (`unshare`) check; fork changes; removals.

| Check before the commit (workstation, Python 3.12.3) | Result |
|---|---|
| `python3 -B -m unittest discover -s tests -v` | 64 tests passed, exit 0 |
| `python3 -B -m unittest discover -s .claude/hooks -v` | 18 tests passed, exit 0 |
| `environment_record.py verify` for A, B and C | Identical to the recorded files, exit 0 |
| `environment_spec.py check` for C | Matches the derivation, exit 0 |

The commit contains the documentation changes of Step 24, `environments/`, `scripts/environment_spec.py`, `scripts/environment_record.py` and their tests. Local review exports, raw evidence, installation and smoke scripts under `exports/`, virtual environments and local configuration are not published. The forks are unchanged. Open issues: the Step 24.4 design must address network isolation (proxy settings do not block direct connections) and the `/tmp` scratch base of the upstream DAGonStar test helper; the earlier Step 24.2 test commands are superseded where they conflict with the approved testing decision.

Required approvals: any activity of Step 24.4 and later.

## Step 24.4 — Testing (6–7 December 2026)

Objective: establish a controlled, reproducible way to run selected upstream tests without changing the forks or the reference environments. Coordination checkpoint `a3448abf0ff9ac89ad3066ecad49b367362cbdf8` on `main`; forks `main` at DAGonStar `c5ae84a` and DAGonWeb `efcf77b`. Each phase was separately authorized by the user.

| Environment | `venvs/` directory | DAGonStar installed | DAGonWeb tested |
|---|---|---|---|
| A | `dagonstar-c5ae84a-attempt2` | `c5ae84a` | not used |
| B | `dagonweb-baseline-efcf77b` | `f62ceea` (declared by DAGonWeb) | `efcf77b` |
| C | `dagonweb-integrated-c5ae84a` | `c5ae84a` | `efcf77b` |

| Phase | Outcome |
|---|---|
| 1 — Preflight (6 December) | Repositories at the checkpoint; manifests of A, B, C and the derivation of C verified. Unprivileged `unshare` is installed but not usable (`Operation not permitted`), so no network namespace exists; no alternative attempted. ChatGPT review positive (reported by the user), and the limitation accepted for preliminary design |
| 2 — Static classification (7 December) | Upstream tests classified from source, without execution or collection, into deterministic, controllable, real local integration and external. Accepted by ChatGPT as a preliminary classification, not a safety certification (reported by the user) |
| 3 — Safeguards (7 December) | Local harness: run directory per group, environment built from nothing, command shims, source copy from `git archive`, in-process audit guard, timeouts; explicit allowlist. Validated with synthetic fixtures; no upstream test |
| 4 preparation (7 December) | Harness gaps found on review and fixed: commands did not stop on every failure, runner paths never exercised, pytest not confined to the copy. Final synthetic validation 63 of 63; guarded import probe in A, B, C; canary of the real context discovery in A, B, C |
| 4 — Execution (7 December) | One authorized run of `harness/phase4.py`, exit 0, with no retry and no change to harness, allowlist or profiles. ChatGPT review of the results positive (reported by the user) |

Findings from Phases 2 and 3 that affect later testing:

- Non-emulated command tasks run context discovery, which requests an external IP service and also queries local services and generates a key. Present at both `f62ceea` and `c5ae84a`.
- Constructing a Docker task queries the Docker daemon, also in portable emulation.
- One DAGonWeb template test requests an external site, and one cluster test would query the real local scheduler. Neither was selected.
- Some upstream helpers use the shared temporary directory as scratch base, and running from a checkout imports `dagon` from the checkout instead of the installed distribution.
- The supervisor agreed to make the external IP request optional upstream (reported by the user). On 7 December upstream `main` was still `c5ae84a` (checked by ChatGPT, reported by the user). The change does not exist in the tested commits and would not remove the other effects of context discovery.

Phase 4 results:

| Group | Environment | Content | Passed | Failed or skipped | Exit |
|---|---|---|---|---|---|
| `A-definition` | A | DAGonStar definition, dependencies, references, configuration, staging text | 28 of 28 | 0 | 0 |
| `B-definition` | B | DAGonWeb graph validation, serialization, DAGonStar alignment, Python import | 18 of 18 | 0 | 0 |
| `C-definition` | C | Same cases as B | 18 of 18 | 0 | 0 |
| `B-assistant` | B | Assistant with a fake LLM transport, shell syntax check | 4 of 4 | 0 | 0 |
| `C-assistant` | C | Same cases as B | 4 of 4 | 0 | 0 |

These are 50 distinct tests and 72 executions. No guard violation, shim call, timeout or leftover process. Permitted events: one local ephemeral-port bind per group, without traffic, and `bash -n` nine times in each assistant group. Repository state, the `venvs/` listing and the manifest verifications were identical before and after the run.

Coverage limits:

- Not verified: task execution, staging transfers, local Batch or Slurm, containers, SSH, agentic execution, a real LLM, the web interface in a browser, and every upstream test outside the allowlist. This is not a functional baseline, and no upstream suite was run in full.
- The safeguards are defence in depth, not a sandbox: no network or filesystem isolation; native code and child processes are not seen by the guard; command shims can be bypassed by absolute paths or a replaced `PATH`.
- The canary shows interception of context discovery only. The restricted `PATH` lacks tools a command-executing group would need, and the long run paths exceed the Unix-socket path limit.
- Blocking network connections belongs to the profiles of these five groups, none of which needs one. It is not a project-wide ban: network and API access are allowed when needed and specifically authorized (user statement, 7 December).
- Real local Batch, Slurm and agentic validation remains eligible under later authorization.

Modified versioned files in Phases 1–4: this file only. No fork or environment change, installation, commit or push during those phases; this describes the execution phases before their documentation commits (`3a0c14679846feeaaa5f7b48446448f134466274` and `d05351095cfc3a6f6db892c38594268d4aaabd7b`, later pushed to `origin/main` with authorization). Harness, allowlist, logs and review exports are local and ignored, under `exports/evidence/step24/testing/` (`preflight/`, `classification/`, `safeguards/`), and are kept. Review export SHA-256:

| Export | SHA-256 |
|---|---|
| `preflight/review-export-phase1.md` | `0c34c4126b893a0e3cba479a9d3270eaf6bf07f6fd26af33b0b0fcf6a7c3005c` |
| `classification/review-export-phase2.md` | `83f65c120be5af2e397dd5b4fd4f5edddf7e6ba1588e38b9d2988165c9156371` |
| `safeguards/review-export-phase3.md` | `7be13a6286b5a2fc6de9fce1691c675e8121b1c063290bc82d48adaea7510b84` |
| `safeguards/review-export-phase4-plan.md` | `0f5bcdfe2f8fccc40add90352934d76b8a82d4bf29355f37658daf78fadcf9be` |
| `safeguards/review-export-phase4-results.md` | `97a0a62f51fa9cb19ac4a49b6cc3286c3ed617d97a38bcee9edd65068a0005c9` |

### Phase 5 — Controlled functional testing (7 December 2026)

Coordination checkpoint `d05351095cfc3a6f6db892c38594268d4aaabd7b`; forks and environments as above. Objective: extend controlled testing to LLM tasks, agentic tasks and assisted creation. Infrastructure-level testing, not the Step 25 baseline validation.

| Stage | Outcome |
|---|---|
| Preparation | 113 executions in 11 groups selected test by test; no test of Phase 4 repeated. A copy of the harness adds three agentic profiles in which the guard is also installed in Python child processes. Synthetic validation only |
| Review and revision | ChatGPT accepted the selection and requested a corrective pass on the multiprocess safeguards: process identity before signalling, cleanup on handled interruption, bounded survivor verification, all new profiles exercised with the venv interpreter, proof of guard installation in children. Done and validated synthetically; allowlist unchanged |
| Execution | After approval of the revision, one run of `phase5/harness/phase5.py`, exit 0, no retry and no change |
| Review of results | Approved by ChatGPT (reported by the user): 23 artifact checksums, 113 test identifiers against the allowlist, harness hashes and preservation evidence |

| Groups | Environment | Content | Passed |
|---|---|---|---|
| `A-llm`, `A-agentic-static`, `A-interop` | A | LLM tasks with mocked provider; agentic declarations, configuration, guardrails, metrics; cross-type contracts | 46 of 46 |
| `B-definition`, `C-definition` | B, C | LLM and agentic definition, import and export, settings | 10 of 10 each |
| `B-dryrun`, `C-dryrun` | B, C | Guest dry run | 3 of 3 each |
| `A-agentic-worker`, `A-containment`, `A-containment-descendants` | A | Agent loop, tools, checkpoint, timeout and cancellation containment | 35 of 35 |
| `A-provider-loopback` | A | Built-in adapter against a test-owned loopback server | 6 of 6 |

87 Python child processes were started and all installed the guard; the dry runs started only `bash -n`. Nine connections, all to listeners owned by the test process. No violation, shim call, timeout, unguarded child or surviving process. Repository state, `venvs/` listing and manifest verifications identical before and after.

Combined with Phase 4: 185 successful executions, 150 distinct tests.

Scope limits: mocked or loopback providers only; no live LLM, Batch, Slurm, container, SSH or portable shell execution; not a full upstream suite and not a functional baseline; one run does not establish the stability of timing-sensitive tests. The safeguards are defence in depth, not an OS-level sandbox.

| Export (`testing/phase5/`) | SHA-256 |
|---|---|
| `review-export-phase5-plan.md` | `c5194ed64f954e292b11578e0fbf9980277efe29e7fc6c1a55f810c6de5aa14b` |
| `review-export-phase5-revised-plan.md` | `691e9444d5af7153394f89260833900ded9ede0c47b08157a83bc77dd2e8f814` |
| `review-export-phase5-results.md` | `d824124cc9a54dfcf3ba6e051d1d30d86b11a6bba66d4bba530a2f6bc2e0fd4d` |

No fork or environment change, installation, removal, commit or push in Phase 5. Harness, evidence and exports are local and ignored.

### Phase 6 — Targeted local execution (7 December 2026, preparation)

Authorized: this documentation update and a static proposal for local execution coverage, under `exports/evidence/step24/testing/phase6/` (local, ignored). Not authorized: test execution, commit, push. Static finding: upstream provides a canned context script and a mock scheduler, so a small real launcher and staging pipeline can be tested without context discovery or Slurm. At the end of this preparation the proposal was awaiting review and no harness change had been implemented.

Modified versioned files: this file, `docs/DECISIONS.md`, `docs/ROADMAP.md` (uncommitted). Open at that time: review of the Phase 6 proposal (since accepted, see below); whether the harness is proposed for versioned integration; size of the local run directories. Required approvals then: any execution, commit or push, and Step 24.5.

### Phase 6 — Implementation and synthetic validation (7 December 2026)

ChatGPT accepted the eight selected executions (six distinct tests) and required a targeted safety revision of the `local-shell` profile. Implemented under `exports/evidence/step24/testing/phase6/harness/` (local, ignored; Phase 4 and 5 harnesses unchanged): every shell start is reviewed beforehand, generated scripts must equal the expected text byte for byte, and links in the test scratch tree are refused. Synthetic validation: 23/23 new checks and 110/110 inherited checks. No upstream test was executed, collected or imported; no installation, removal, commit or push.

The shell controls are targeted safeguards, not an OS-level sandbox, and do not guarantee complete network or filesystem isolation. The stage-in and compute script forms were derived statically and had not yet been compared with real output (see the execution below). Plan and limitations: `phase6/revision/phase6-revised-plan.md`; review export `phase6/review-export-phase6-revised-plan.md`. The plan was then reviewed positively (see below).

### Phase 6 — Controlled execution (7 December 2026)

The revised plan was reviewed positively and one execution authorized. Result: exit 0; 8/8 passed in six groups (B, C and A); no skip, violation, shim call, timeout, unguarded child or survivor; 6/6 mock children guarded; repositories, venvs and manifests unchanged. All reviewed scripts matched the expected forms. The scheduler was the upstream mock; no real Slurm, LLM or external service. Results and limitations: `phase6/results/phase6-results.md`; export `phase6/review-export-phase6-results.md` (local, ignored). No commit or push. ChatGPT then reviewed the results export, its SHA-256, embedded artifact checksums, group results, guard logs, process counts and preservation evidence, and the results were accepted (reported by the user).

| Export (`testing/phase6/`) | Content | SHA-256 |
|---|---|---|
| `review-export-phase6-plan.md` | Proposal | `0e6239a09345a9e4e3100f4203878464c40cb71d753ef808ccd6d6a6606542aa` |
| `review-export-phase6-revised-plan.md` | Revised plan, implementation, synthetic validation | `4e739598a88bc31b7d1fb7082e801a520845f1929787219dadebd8f261c3184e` |
| `review-export-phase6-results.md` | Execution results | `55f7bf3652fbbe3adc25426993904fe81d0649ee8b8068366b6f1401d42bd501` |

### Closure of Step 24.4 (7 December 2026)

Phases 1–6 are completed and were independently reviewed through exported evidence. No further infrastructure testing campaign is required at this stage.

| Phase | Upstream test executions | Passed | Failed or skipped |
|---|---|---|---|
| 4 | 72 | 72 | 0 |
| 5 | 113 | 113 | 0 |
| 6 | 8 | 8 | 0 |
| Total | 193 (156 distinct tests) | 193 | 0 |

Phases 1–3 (preflight, classification, safeguards) ran no upstream test suite or test group.

Coverage achieved, only for the selected tests:

| Area | A (DAGonStar `c5ae84a`) | B (DAGonWeb, DAGonStar `f62ceea`) | C (DAGonWeb, DAGonStar `c5ae84a`) |
|---|---|---|---|
| Definition, graph, serialization, import and export, configuration | yes | yes | yes |
| LLM, agentic and assistant paths with mock or loopback providers | LLM, agentic, provider adapter | assistant, definition, dry run | assistant, definition, dry run |
| Local shell execution | portable emulation and launcher pipeline | Slurm template in portable emulation | Slurm template in portable emulation |
| Scheduler-aware staging with the upstream mock scheduler | yes | no | no |

Limitations and residual risks:

- This is a reviewed selection, not full upstream coverage; every test outside the allowlists is unverified.
- No real Slurm queue, allocation or `sbatch`; no live LLM or real context discovery; no SSH or remote tasks, containers, Kubernetes, browser interface, LINK, parallel or Slurm stagers, checkpoint resume of pre-staged tasks, or pipeline failure paths.
- The safeguards are targeted, not an OS-level sandbox: no network or filesystem isolation; native code and shell processes are not observed; script review and execution are not atomic.
- One run of each selection does not establish the stability of timing-sensitive tests.
- Guard log details are truncated at 300 characters, so full process arguments are not preserved.
- The harness and detailed evidence exist only on the workstation (local, ignored), without a private backup yet.

This is infrastructure testing, not a scientific baseline: full baseline validation remains pending under Step 25.

Deferred: whether to build reusable CI test infrastructure (Step 24.5); evidence inventory, private backup and selective cleanup (Step 24.6). Modified versioned files: this file, `docs/DECISIONS.md`, `docs/ROADMAP.md`. No fork or environment change, installation or removal. The independent ChatGPT review of this closure was positive (export SHA-256 `5cd329a5dc6449133dc97e0927d06286f057a52633159546e594dfab8de16352`, reported by the user), and the user authorized one commit and a normal push to `origin/main` of the coordination repository. The start of Step 24.5 needs explicit authorization.

## Step 24.5 — CI/CD (7–8 December 2026, completed)

Starting checkpoint: coordination `88a9456af68a9761bbaa7e027adae931132fec78`, forks at the baseline SHAs, all three clean. The entries below are chronological; the current state is given by the last entry and by the header.

### Phase 1 — Read-only inspection and design

Design reported in the session, without file changes or test execution. The independent ChatGPT review was positive with corrections (reported by the user). Proposed layers: `Coordination CI`, then a staged `Reference CI` (R0: reconstruction and provenance of A, B and C; R1: 46 distinct tests of the Phase 4 `strict` groups, 64 executions). R0 and R1 are not authorized.

Upstream workflow findings, from source: DAGonWeb `docker-publish.yml` publishes a container image on every push to `main`, on `v*` tags and on manual dispatch; the DAGonStar `ci.yml` has release and PyPI jobs on `v*` tags. Whether Actions is enabled on the forks has not been verified.

### Phase 2 — Coordination CI

Objective: run the synthetic coordination tests and the static specification checks on a GitHub-hosted runner. Authorized: the workflow, local synthetic validation, this record and a review export.

New file `.github/workflows/coordination-ci.yml`:

- Triggers: push and pull request targeting `main`, with path filters on the workflow, `.claude/hooks/`, `environments/`, `scripts/` and `tests/`; manual dispatch.
- `ubuntu-24.04`, system `/usr/bin/python3.12` with the actual version recorded and no patch requirement, `contents: read`, `persist-credentials: false`, `actions/checkout` pinned to `3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1, verified by ChatGPT, reported by the user), concurrency, 10-minute job timeouts.
- Job `unit`: the two `unittest` suites. Job `spec-consistency`: both forks checked out at the baseline SHAs, actual HEADs verified, `check-spec` for A, B and C and the derivation check of C.
- No package installation, cache, artifact, external service or deployment. Test counts are not hard-coded.

Local validation (workstation, CPython 3.12.3):

| Command | Result |
|---|---|
| `/usr/bin/python3.12 -B -m unittest discover -s tests -v` | 64 tests passed, exit 0 |
| `/usr/bin/python3.12 -B -m unittest discover -s .claude/hooks -v` | 18 tests passed, exit 0 |
| `environment_record.py check-spec` for A, B and C (`-I -B`) | Declared inputs verified, exit 0 |
| `environment_spec.py check` for C (`-I -B`) | Matches the derivation, exit 0 |
| `exports/evidence/step24/cicd/phase2/static_check.py` | YAML, structure, pins and `bash -n` of every `run` block; no failure, exit 0 |

References, working trees and the Phase 4 harness checksums were identical before and after the tests and specification checks.

Limitations:

- The workflow has never run. `actionlint` and `yamllint` are not installed: the Actions schema and `${{ }}` expressions are not validated.
- The local checks used the workstation checkouts, not fresh runner checkouts of the forks.
- `check-spec` verifies declared inputs only: not the installation or smoke evidence, the recorded constraints or the provenance manifests.
- The runner's Python patch release and Git version follow the image and may differ from the workstation.
- Documentation-only changes do not trigger the workflow. The fork SHAs in the workflow are maintained by hand.

Modified versioned files: the workflow (new) and this file. Forks, environments, manifests, harnesses, agent configuration and earlier evidence unchanged. No installation, commit, push, merge, pull request, settings change or Actions run. Evidence in `exports/evidence/step24/cicd/phase2/` and review export `exports/step24-5-phase2-review.md` (local, ignored).

Open: `docs/ROADMAP.md` still lists 24.5 as not started and `docs/DECISIONS.md` has no Step 24.5 entry (not in this authorization); the Actions settings of the three repositories.

Required approvals: commit and push of a `feature/*` branch; opening the pull request (first Actions run); merge (second run); documentation of ROADMAP and DECISIONS; R0 and R1.

### Coordination CI — integration and validation (7 December 2026)

Each operation was separately authorized by the user.

| Event | Outcome |
|---|---|
| Review of Phase 2 | ChatGPT review positive without corrections (reported by the user): export checksum, its 10 items, the 82 test identifiers against the published code, the four specification checks, the 37 static assertions and the STATUS diff |
| Branch and commit | `feature/ci-coordination` created; commit `6d1f3e90f7e3fdcee7e52a1fad6fbfe1ca695e3e` "Add lightweight coordination CI workflow" on `88a9456`, with the workflow and this file only, sole author and committer with the noreply identity; branch pushed |
| Pull request #1 | Run `47871212863`: both jobs passed. ChatGPT verified the pull request and the logs (reported by the user) |
| Integration | `main` fast-forwarded to `6d1f3e9`, without merge commit or rewrite, and pushed to `origin/main` |
| Push on `main` | Run `47871826022` |
| Independent verification | ChatGPT verified the fast-forward, the merged state of pull request #1 and the logs of both runs (reported by the user) |

Results of both runs: 82 of 82 synthetic tests and 4 of 4 specification checks passed, with no warning or error in the logs; Ubuntu 24.04, CPython 3.12.3, Git 2.56.1. The run results were observed in the independent review, not by the implementing session.

`Coordination CI` is completed and validated. Step 24.5 as a whole remains in progress.

Limitations:

- It covers the synthetic coordination and guard tests and the consistency of declared specification inputs. It runs no upstream test, installs no environment and does not validate installation or smoke evidence, resolved constraints or provenance manifests.
- Manual dispatch has not been exercised.
- Python and Git follow the runner image: Git 2.56.1 differs from the workstation's 2.43.0, and the Python patch release is not pinned.
- Changes outside the path filters, documentation included, do not trigger it. The fork SHAs in the workflow are maintained by hand.

Modified versioned files: this file, `docs/ROADMAP.md` and `docs/DECISIONS.md` (uncommitted). `feature/ci-coordination` is kept, locally and on `origin`. Forks, environments, manifests and earlier evidence unchanged. No test execution or workflow change in this documentation activity. Review export `exports/step24-5-coordination-ci-docs-review.md` (local, ignored).

Open: the design of R0 and R1; whether Actions is enabled on the forks, to be checked before any push to them because of the DAGonWeb image publication.

Required approvals: commit and push of this documentation; R0 and R1; deletion of the feature branch, if wanted.

### Reference CI, R0 — inspection and design (7 December 2026)

Authorized: static inspection, a design proposal and a review export. Starting checkpoint `e8fb8f1334a48bcfe77b5aba7b9bdd54ad5ce283`, forks at the baseline SHAs, all three clean.

Verified, read-only: the SHA-256 recorded in the three manifests for specifications, constraints and scripts match the current files. No static incompatibility with an `ubuntu-24.04` runner was found; reconstruction is not verified.

Proposed, not approved: reconstruct A, B and C from their recorded constraints and compare with the manifests; a `reference-ci.yml` workflow (manual dispatch, plus a pull request trigger limited to its own files) and one small versioned script with synthetic tests, porting the local verification checks and reusing `environment_record.py` unchanged. R0 runs no upstream test.

Main open points: `venv` creation on the runner image is unverified; the constraints have never been used for a reinstallation.

No implementation, installation, test execution, commit, push or Actions run. Forks, environments, manifests and `Coordination CI` unchanged. Modified versioned files: this file (uncommitted). Plan `exports/evidence/step24/cicd/r0/plan.md` and review export `exports/step24-5-r0-design-review.md` (local, ignored).

Required approvals: R0 implementation after review; then commit, push and pull request (first run); R1.

### Reference CI, R0 — local implementation (7 December 2026)

The design review was positive and its four decisions approved (reported by the user). Authorized: local implementation with additions ([docs/DECISIONS.md](docs/DECISIONS.md)) and the synthetic and static checks of the plan (section 6, points 1–4). Checkpoint `e8fb8f1`, forks at the baseline SHAs.

- New: `.github/workflows/reference-ci.yml`, `scripts/reference_check.py`, `tests/test_reference_check.py`. Updated: `environments/README.md` (limits), this file, `docs/DECISIONS.md`, `docs/ROADMAP.md`. All uncommitted.
- Differences from the plan: the two original provenance programs run verbatim and their output is validated by `Record.provenance()`, which the plan did not reuse; the venv and fork snapshots of the original smoke are kept; besides `GITHUB_ACTIONS`, a GitHub-hosted runner is required; the runner distribution (Ubuntu 24.04) is also checked.

| Check (workstation, CPython 3.12.3) | Result |
|---|---|
| `python3 -B -m unittest discover -s tests -v` | 85 tests passed (21 new), exit 0 |
| `python3 -B -m unittest discover -s .claude/hooks -v` | 18 tests passed, exit 0 |
| `exports/evidence/step24/cicd/r0/static_check.py` | Workflow assertions, `bash -n`, fidelity to the local scripts; 0 failures |
| `reference_check.py inputs` for A, B, C | Passed |
| `environment_record.py verify` for A, B, C; derivation check | Identical to the recorded files; matches |

Deviation: after these checks, `reference_check.py install dagonstar-c5ae84a` was also invoked on the workstation to show the refusal. `AGENTS.md` forbids attempting a prohibited operation to verify its guard; the synthetic tests already cover this. It stopped at the runner check (exit 1), before creating or installing anything; the `venvs/` listing is unchanged.

Not verified: any real installation, upstream import or smoke; the Actions schema and expressions (`actionlint` is not installed); `venv` creation on the runner image. The independent review of fidelity is pending. No installation, GitHub Actions run, commit, push or pull request. Forks, environments, manifests and `Coordination CI` unchanged. Review export `exports/step24-5-r0-implementation-review.md` (local, ignored).

### Reference CI, R0 — review correction (7 December 2026)

The independent review was positive subject to one correction (reported by the user): 9 export checksums verified, the 21 new tests reproduced and the fidelity check rerun. Authorized: the correction, mocked tests, the synthetic and static checks, this record and an incremental export.

`fetch_archive()` used `urllib`, which inherits proxies, follows redirects and limits only single socket operations. It now runs the `curl` command of the original installation script: HTTPS only, clean environment without proxies, no curl configuration, redirects not followed, 120 s total and 180 s outer timeout, 1,000,000-byte limit, mandatory SHA-256; the URL scheme and host are also checked first. No other change in behaviour.

| Check (workstation, CPython 3.12.3) | Result |
|---|---|
| `python3 -B -m unittest discover -s tests -v` | 90 tests passed (5 new, `curl` mocked), exit 0 |
| `python3 -B -m unittest discover -s .claude/hooks -v` | 18 tests passed, exit 0 |
| `r0/fix1/fetch_check.py` and `r0/static_check.py` | 0 failures |
| `reference_check.py inputs` and `environment_record.py verify` for A, B, C; derivation check | All exit 0 |

No network request, installation, upstream import, guarded command, GitHub Actions run, commit, push or pull request. `curl` on the runner and the real download are not verified. Modified versioned files: `scripts/reference_check.py`, `tests/test_reference_check.py`, this file. Incremental export `exports/step24-5-r0-fix1-review.md` (local, ignored).

### Reference CI, R0 — integration and validation (7 December 2026)

Each operation was separately authorized by the user.

| Event | Outcome |
|---|---|
| Final review of R0 | Positive (reported by the user): 5 checksums of the incremental export, the diff applied, the 26 new synthetic tests and the static checks reproduced |
| Branch and commit | `feature/ci-reference` from `e8fb8f1`; commit `39e27c81a96c857f5a80df0837ba6d2f1670a53c` "Add reference environment reconstruction CI" with seven files, sole author and committer with the noreply identity; branch pushed |
| Pull request #2 | `Coordination CI` run `47905352648`, `Reference CI` run `47905353068` |
| Integration | `main` fast-forwarded to `39e27c8`, without merge commit or rewrite, and pushed to `origin/main` |
| After integration | `Coordination CI` run `47905793577`; `Reference CI` run `47906469579`, manual dispatch on `main` |

Independently verified by ChatGPT (reported by the user); the runs were not observed by the implementing session:

- `Coordination CI`: 108 of 108 synthetic tests and 4 of 4 specification checks in each run.
- `Reference CI`: 3 of 3 jobs passed at the first attempt in both runs. A, B and C match their manifests; provenance, `pip check` and the compatibility smoke passed. No upstream test was run.

This resolves, for these runs, the earlier open points on `venv` creation on the runner, reconstruction from the recorded constraints, the real archive download and manual dispatch of `Reference CI`.

Limits of the validation:

- Technical validation of reconstruction and provenance only: no upstream test, task or workflow execution, functional or scientific baseline validation (Step 25).
- Not binary reproducibility. Hashes of the locally built DAGonStar and Fabric3 wheels are not compared; artifact hashes are compared after installation.
- Reconstruction resolves with the recorded constraints, unlike the original installations, and says nothing about the state of the workstation environments.
- The build-backend pins stay provisional; the `wheel` pin has not been observed in use.
- Two runs on one date do not establish later success: releases, upstream availability and the runner image can change. Nothing runs on a schedule, and the pull request trigger covers only the workflow and its script.
- The runner is not a sandbox, and the smoke covers imports, signatures, versions and `--help` only.

The constraints, records and manifests are unchanged and keep their statements as of 5 December 2026, including that no reinstallation had been verified. Forks and environments unchanged. Both feature branches are kept. Manual dispatch of `Coordination CI` has still not been exercised.

Modified versioned files: this file, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `environments/README.md` (uncommitted). No code or workflow change, test execution, commit, push or new run in this activity. Review export `exports/step24-5-r0-closure-docs-review.md` (local, ignored).

Required approvals: commit and push of this documentation; R1; deletion of the feature branches, if wanted.

### Reference CI, R1 — inspection and design (8 December 2026)

Authorized: inspection, design and a review export. Checkpoint `1dca3c9a58dce54ed0f28fe017ac656ed73bb94d`, forks at the baseline SHAs. `Coordination CI` run `47907323285` passed (reported by the user).

Verified, read-only: the four reviewed Phase 4 harness files match their checksums; the three `strict` groups give 64 executions of 46 distinct tests, all present at the pinned commits.

Proposed, not approved: one more step in the `Reference CI` jobs running that selection on the R0 environments, with a reduced version of the Phase 4 guard and, newly, network and process isolation on the hosted runner. The isolation needs `sudo` there and therefore an explicit decision.

No implementation, installation, test execution, commit, push or Actions run. Forks and environments unchanged. Modified versioned files: this file (uncommitted). Plan `exports/evidence/step24/cicd/r1/plan.md` and review export `exports/step24-5-r1-design-review.md` (local, ignored).

Required approvals: the four decisions of the plan and the R1 implementation; then commit, push and pull request (first run).

### Reference CI, R1 — local implementation (8 December 2026)

The design review was positive (reported by the user: 7 export items and the 46 tests at the pinned commits verified) and the four decisions approved, with additions ([docs/DECISIONS.md](docs/DECISIONS.md)). Authorized: local implementation, synthetic and static checks, documentation and one export.

- New: `scripts/reference_test.py`, `scripts/reference_guard.py`, `environments/reference-tests.json`, `tests/test_reference_test.py`. Updated: `.github/workflows/reference-ci.yml` (one step, three trigger paths, comments), `environments/README.md`, this file, `docs/DECISIONS.md`, `docs/ROADMAP.md`. All uncommitted.
- Differences from the plan: the guard is named `reference_guard.py` (a `test_guard.py` exists among the hook tests); the group is fixed at 65534 instead of the runner's, whose primary group may give access to services (not verified); the guard no longer allows a connection to the synthetic Docker socket; any guard event other than the loopback ephemeral bind rejects the run.

| Check (workstation, CPython 3.12.3) | Result |
|---|---|
| `/usr/bin/python3.12 -B -m unittest discover -s tests -v` | 108 tests passed (18 new), exit 0 |
| `/usr/bin/python3.12 -B -m unittest discover -s .claude/hooks -v` | 18 tests passed, exit 0 |
| `exports/evidence/step24/cicd/r1/static_check.py` | Workflow, preservation, fidelity to Phase 4; 0 failures |
| `environment_record.py verify` for A, B, C; derivation check | All exit 0 |

Not verified: `sudo`, `unshare`, `ip` and `setpriv` behaviour on the runner; the isolation checks against a real namespace (an extra interface created by the runner kernel would stop the run); real pytest hooks, replaced here by a stand-in; the guard with the runner's directory layout; the Actions schema (`actionlint` not installed). The R0 static check was not rerun: its trigger, step and no-`sudo` assertions describe R0 only, and the R1 check covers the preservation of the R0 steps.

No `sudo`, namespace, installation, upstream execution, commit, push, pull request or Actions run. `reference_check.py`, `Coordination CI`, environments, forks and manifests unchanged. Review export `exports/step24-5-r1-implementation-review.md` (local, ignored).

Required approvals: commit, push and pull request, which is the first run and the first execution of `sudo`.

### Reference CI, R1 — review correction (8 December 2026)

The independent review was positive subject to one correction (reported by the user: 12 export items verified, the 18 new synthetic tests reproduced, selection and preservation of the R0 steps checked). The position of `sudo` in `reference_test.py` is approved. Authorized: the correction, synthetic tests, the checks, this record and an incremental export.

- The guard now denies and records every bind other than a loopback ephemeral one; the unrecorded permission for Unix sockets inside the run directory is removed.
- `judge()` requires the guard log to be exactly one event, the Phase 4 bind (`allowed-loopback-ephemeral`, `socket.bind`, `('::1', 0)`): a missing, empty, malformed or different log rejects the run.

| Check (workstation, CPython 3.12.3) | Result |
|---|---|
| `/usr/bin/python3.12 -B -m unittest discover -s tests -v` | 109 tests passed (1 new, others extended), exit 0 |
| `/usr/bin/python3.12 -B -m unittest discover -s .claude/hooks -v` | 18 tests passed, exit 0 |
| `r1/static_check.py` | 0 failures |
| `environment_record.py verify` for A, B, C; derivation check | All exit 0 |

Modified versioned files: `scripts/reference_guard.py`, `scripts/reference_test.py`, `tests/test_reference_test.py`, this file (all uncommitted). No `sudo`, installation, upstream execution, commit, push or Actions run. Incremental export `exports/step24-5-r1-fix1-review.md` (local, ignored).

Required approvals: commit, push and pull request (first run and first execution of `sudo`).

### Reference CI, R1 — integration, validation and closure of Step 24.5 (8 December 2026)

Each operation was separately authorized by the user.

| Event | Outcome |
|---|---|
| Final review of R1 | Positive (reported by the user): 6 items of the incremental export, the checksums of the 3 corrected files and the 19 new synthetic tests |
| Branch and commit | `feature/ci-reference-r1` from `1dca3c9`; commit `ba4fcc2b35d6abbc77ba11092197068738a0bf5f` "Add isolated reference CI test selection" with nine files, equal to the reviewed versions, sole author and committer with the noreply identity; branch pushed |
| Pull request #3 | `Coordination CI` run `48038876976`, `Reference CI` run `48038876972` |
| Integration | `main` fast-forwarded to `ba4fcc2`, without merge commit or rewrite, and pushed to `origin/main` |
| After integration | `Coordination CI` run `48040665403` on `main`; `Reference CI` run `48042519628`, manual dispatch on `main` |

Verified independently by ChatGPT (reported by the user); the runs were not observed by the implementing session. All four succeeded at the first attempt, without artifacts.

- `Coordination CI`: 109 synthetic tests, 18 guard hook tests and the 4 specification checks passed.
- `Reference CI`, in each of its two runs: A 28 of 28, B 18 of 18, C 18 of 18 (64 executions of 46 distinct upstream tests); reconstruction, provenance, compatibility smoke and isolation verified in the three environments.

For these runs this resolves the points not verifiable locally: `sudo`, `unshare`, `ip` and `setpriv` on the runner, the isolation checks against real namespaces, the real pytest hooks, the guard with the runner's directory layout and the acceptance of the workflow by Actions.

Limits:

- Technical validation only. It is not functional validation or scientific validation of the baseline, which remain Step 25.
- Definition-level tests selected for safety, not full upstream coverage: no task or workflow execution, staging transfer, scheduler, container, SSH, LLM, agentic, assistant or browser coverage.
- Neither the namespaces nor the Python guard is a complete filesystem sandbox: native code is not observed, the filesystem is not isolated, and filesystem sockets accessible to the user remain reachable.
- `sudo` is used on the ephemeral GitHub-hosted runner only, to create the namespaces and drop privileges.
- Results refer to the reconstructed environments, not to the workstation ones; no binary reproducibility. Build-backend pins stay provisional.
- Runs on one date do not establish later success. Nothing runs on a schedule, and the path filters do not cover every input of `Reference CI`.

Step 24.5 is completed. Its three feature branches are kept. Whether Actions is enabled on the forks is still unverified and must be checked before any push to them. Manual dispatch of `Coordination CI` has not been exercised.

Modified versioned files: this file, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `environments/README.md` (uncommitted). No code or workflow change, test execution, commit, push, new run, backup or removal in this activity. Review export `exports/step24-5-r1-closure-docs-review.md` (local, ignored).

Required approvals: commit and push of this documentation; Step 24.6.

## Step 24.6 — Final consolidation (8 December 2026, completed)

### 24.6.1 — Inventory and cleanup planning

Authorized: inventory, dependency analysis, backup and removal proposal, report and export. Checkpoint `c6579c1274bfbd6d2f677ad2efe9ec748e2b47b5`, forks at the baseline SHAs; `Coordination CI` run `48043589963` passed (reported by the user).

Read-only inventory of 43,920 entries under `exports/`. Candidates: 1,064.6 MiB of regenerable source copies and harness shims in test run directories. Verification inputs, harnesses, evidence and review exports are all proposed to stay.

Nothing deleted, copied, compressed or backed up; no installation, test or manifest verification. Modified versioned files: this file (uncommitted). Report and lists in `exports/evidence/step24/consolidation/`, review export `exports/step24-6-1-review.md` (local, ignored).

Required approvals: the removal categories, the backup destination and phase 24.6.2.

### 24.6.2 — Private backup and integrity verification

The 24.6.1 review was positive and the plan approved (reported by the user): only D1 and D2 may be deleted later; O1, K1, K2 and A1–A3 are kept; T1 and everything outside `exports/` are excluded. Authorized: recheck, private backup, verification and a deletion script proposal.

- The approved lists match the reviewed export and all 43,920 inventoried entries are unchanged.
- One private archive outside the workspace: 24,650,621 bytes, SHA-256 `bb46a1c2f3e8c197f26d90f99c40b74fd969caa163ced3277a23eb9d411aa121`, modes 700/600; 4,273 files, 48 links and 9,791 directories. Controlled extraction matched every path, type, checksum and link target.
- Deletion script proposed, only syntax-parsed, never executed.

Pending: the second copy on the user's computer. Nothing deleted; no installation, commit or push. Modified versioned files: this file (uncommitted). Record and scripts in `exports/evidence/step24/consolidation/phase2/`, review export `exports/step24-6-2-review.md` (local, ignored).

Required approvals: tests of the deletion script, then the removal itself, and removal of the verification extraction.

The backup review was positive and the user confirmed the second copy on the Mac, verified by SHA-256 (reported by the user). Authorized: corrections and synthetic tests of the deletion script only. The approved archive digest is now fixed in the code and the deletion log is synchronized at every step; 14 synthetic tests passed; the selection is still the 39,609 D1/D2 entries. Limit: verification and removal are not atomic against concurrent writes. The approved plan has not been executed; backup and `verify-extraction/` untouched. Export `exports/step24-6-2-fix1-review.md` (local, ignored).

### 24.6.3 — Selective removal and closure of Step 24

The review of the corrected script was positive (reported by the user). Authorized: one run of the script on the 39,609 D1/D2 entries, checks, removal of `verify-extraction/`, closure documentation and a final export.

- Script, lists and archive checksums verified; no process was using `exports/`.
- One run, exit 0: 39,609 entries and 4,283 emptied directories removed, equal to the approved list.
- All kept entries unchanged (4,311 of them also against the approved inventory); `environment_record.py verify` for A, B, C and the derivation check passed.
- Recovered 1,123,840,000 bytes of disk blocks (about 1.05 GiB). The private backup and its second copy are kept.
- `verify-extraction/` was verified but **not removed**: the project guard denies recursive deletion outside the project and was not bypassed. Removal is left to the user.

Modified versioned files: this file, `docs/DECISIONS.md`, `docs/ROADMAP.md` (uncommitted). Forks, environments, branches, workflows, audit and protected configuration unchanged. Evidence in `exports/evidence/step24/consolidation/` and export `exports/step24-6-3-final-review.md` (local, ignored); these later files are not in the backup.

Required approvals: commit and push of this documentation; Step 25.

## Step 25 — Study and validation of the original baseline

### 25.1 — Preflight and preliminary architectural mapping (8 December 2026)

Authorization (user): Step 25 is started, limited to inspection, study and protocol design; this session covers Step 25.1 only. Not authorized: Step 25.2 and later, adaptive strategies, experiments, upstream imports, tests or execution, installations, network access, commit and push.

Objective: verify the starting state and map the components relevant to assisted workflow creation (Objective 1) and the AI task types.

| Check | Outcome |
|---|---|
| Repositories | Coordination `main` at `ccb0af9`, DAGonStar `c5ae84a`, DAGonWeb `efcf77b`, all clean before this activity and matching their remote-tracking refs (no fetch); baseline tags and `v3.0.0` (`f62ceea`) as recorded; no extra worktree |
| Environments | `environment_record.py verify` for A, B, C and the derivation check of C, all exit 0; no reinstallation or smoke |

Completed: static reading of selected sources of both forks, after reading their `AGENTS.md`; inventory of upstream tests, examples, documentation and Step 24 evidence; a local report with proposed focus for 25.2 and 25.3. Its findings are static, unreviewed and not published.

Modified versioned files: this file only (uncommitted). Forks, environments, harnesses and agent configuration unchanged. No upstream tests were run. Report and preflight record in `exports/evidence/step25/phase1/`, review export `exports/step25-1-review.md` (local, ignored).

Open: `docs/ROADMAP.md` still lists Step 25 as not started (not in this authorization); the open questions of the report.

Required approvals at that time: independent review and user indication before Step 25.2; commit and push of this record.

Review (reported by the user): the independent ChatGPT review of 25.1 was positive, after verifying the export SHA-256, the digests of its contents, the applicability of the STATUS diff and the main findings against the published code. The user approved it. Clarifications were applied to the local report; the reviewed export is preserved unchanged.

### 25.2 — Focused baseline study (8 December 2026)

Authorization (user): targeted static study only, of workflow and task definition, validation and configuration, LLM and Agentic tasks, and their integration in workflows created through DAGonWeb, with priority to Objective 1. Not authorized: Step 25.3, imports, tests, collection, examples, experiments, servers, installations, LLM calls, network access, changes to forks, environments, safeguards or agent configuration, branches, worktrees, commit, push and cleanup.

For this study B is the reference for characterising assisted creation, A for the engine and C for integrated compatibility. This does not decide the baselines of a future scientific comparison.

Completed: static reading of selected sources, upstream documentation and tests and parts of the upstream agentic audit; local report on definition contracts, validation boundaries, implications for assisted creation, existing evidence and open questions. Its findings are static, unreviewed and not published.

Verification: lightweight repository check only (forks clean at `c5ae84a` and `efcf77b`, coordination at `ccb0af9` with the uncommitted 25.1 record); the environment verifications of 25.1 were not repeated. No tests were run.

Modified versioned files: this file and `docs/ROADMAP.md` (uncommitted). Local reports in `exports/evidence/step25/`, review export `exports/step25-2-review.md` (ignored).

Open: the validation questions of the report.

Required approvals at that time: independent review and user indication before Step 25.3; commit and push of this documentation.

Review (reported by the user): the independent ChatGPT review of 25.2 was positive, with non-blocking clarifications, applied to the local reports. The reviewed export is preserved unchanged.

New division of Step 25 (user): 25.3 assisted creation study; 25.4 validation protocol design; 25.5 controlled experimental validation; 25.6 baseline analysis and consolidation. The earlier proposals for the content of later phases are superseded.

### 25.3 — Assisted creation study (8 December 2026)

Authorization (user): static study of assisted workflow creation in DAGonWeb, from the user request to generation, change, validation, application and saving, with B as the original reference. Not authorized: Steps 25.4–25.6, tests, imports, workflows, servers, LLM calls, installations, changes to forks or environments, branches, commit and push.

Completed: static reading of the assistant, editor and related templates; local report on model context, tools and interaction, error feedback, task information, human intervention, observable data and questions for 25.4. Its findings are static, unreviewed and not published.

Verification: essential Git state only (forks clean at `c5ae84a` and `efcf77b`, coordination at `ccb0af9` with the uncommitted Step 25 records); environment verifications not repeated. No tests were run.

Modified versioned files: this file and `docs/ROADMAP.md` (uncommitted). Local reports in `exports/evidence/step25/`, review export `exports/step25-3-review.md` (ignored).

Required approvals at that time: independent review and authorization before Step 25.4; commit and push of this documentation.

### Consolidation of Steps 25.1–25.3 (8 December 2026)

The user approved the positive independent review of Step 25.3, with one clarification applied to the local report. Steps 25.1–25.3 are approved as a static study: no behaviour was verified by execution, and no experimental or scientific validation of the baseline was performed.

Authorized: this record, the update of `docs/ROADMAP.md`, and one commit "Complete Step 25 static baseline study" with these two files, pushed to `origin/main` of the coordination repository. Before editing, both diffs were identical to those of the reviewed export. Local reports, review exports and unpublished findings stay local. No fork, environment or configuration change.

Required approvals: Step 25.4.

## Repositories

| Repository | Path | Branch and tracking | Reference |
|---|---|---|---|
| `simoneperrotta001/dagonstar-adaptive-workflows` (public) | `.` | `main` → `origin/main` | Step 24.1–24.3 commit "Complete isolated reference environments and smoke validation" on top of `871572f`. SHAs refer to the rewritten history. Step 24.4 closure: commit "Record Step 24.4 Phases 5-6 and close testing" on top of `d053510`. Step 24.5: `6d1f3e9` "Add lightweight coordination CI workflow" on top of `88a9456`; `feature/ci-coordination` kept at the same commit. Reference CI R0: `39e27c8` "Add reference environment reconstruction CI" on top of `e8fb8f1`; `feature/ci-reference` kept at the same commit. Reference CI R1: `ba4fcc2` "Add isolated reference CI test selection" on top of `1dca3c9`; `feature/ci-reference-r1` kept at the same commit |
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

1. Start at the workspace root. Read `AGENTS.md` (loaded through `CLAUDE.md`), `PROJECT_CONTEXT.md`, this file and `docs/DECISIONS.md`; for fork work, also the fork's `AGENTS.md`.
2. Check the state with `git status -sb` in the three repositories. Expected: coordination `main` clean and aligned with `origin/main`, at the commit "Record Step 24.4 Phases 5-6 and close testing" or later; `dagonstar` clean at `c5ae84a`; `DAGonWeb` clean at `efcf77b`.
3. Check the environments without reinstalling or repeating any smoke, from the workspace root, for each `<id>` of `dagonstar-c5ae84a`, `dagonweb-baseline-efcf77b` and `dagonweb-integrated-c5ae84a`: `/usr/bin/python3.12 -I -B scripts/environment_record.py verify environments/<id>/record.json`. Then `python3 -B scripts/environment_spec.py check environments/dagonweb-integrated-c5ae84a/derivation.json`.
4. Keep unchanged the local, ignored inputs of `verify`: `venvs/` (A uses `dagonstar-c5ae84a-attempt2`; `dagonstar-c5ae84a` is the preserved failed attempt), `exports/evidence/step24/` and `exports/proposals/` (script hashes are recorded in the manifests). They are not published and exist only on the workstation. The temporary directories listed in the `created-paths.txt` files are not inputs. Remove nothing without approval. Step 24.6 removed only regenerable source copies and shims from the test run directories.
5. Step 24 is completed; start Step 25 only as explicitly authorized, and keep the local evidence under `exports/evidence/step24/testing/` and `cicd/`. Testing constraints that stay recorded: no blanket upstream test-suite execution; only reviewed test groups with controlled fixtures; no ipinfo.io requests; no real SSH daemon, Slurm, Docker or Kubernetes tests, `DAGonWeb/tests/test_hpc_sshd.py` included; tests must not change upstream code or the reference environments without approval.
