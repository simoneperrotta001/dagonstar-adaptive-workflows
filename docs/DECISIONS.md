# Decision log

This log lists decisions and approvals in concise form. Architectural decisions that need context, alternatives and consequences are described in the ADRs in [adr/](adr/).

## Architecture Decision Records

| ADR | Title | Status |
|---|---|---|
| [0001](adr/0001-workspace-structure.md) | Workspace structure | Accepted |
| [0002](adr/0002-git-branching-and-baseline.md) | Git strategy and baseline preservation | Accepted |
| [0003](adr/0003-git-worktrees.md) | Worktrees for parallel activities | Accepted |

## Decisions consolidated on 2 December 2026

| Decision | Rationale or origin |
|---|---|
| Scientific scope extended to the DAGonStar ecosystem | Assisted creation covers tasks and workflows and considers DAGonWeb |
| Objective 1 mandatory, objective 2 optional | Ensure a self-contained contribution with separate evaluation and possible integration |
| Open methodology | Choose the algorithm based on the problem and the evidence |
| Personal forks of DAGonStar and DAGonWeb starting from `main` | Confirmed with the supervisor for both official repositories. `origin` points to the personal fork, `upstream` to the official one, dedicated branches and possible pull requests to upstream. Changes will depend on the components involved in the chosen solution |
| Initial deterministic examples and mocks | Reproducibility and a start independent of LLM services |
| Phase limited to documentation | Explicit user instruction, with manual approvals. Superseded by the per-step authorization of 3 December 2026 |

## Decisions approved on 3 December 2026 (Step 16 review)

| Decision | Rationale or origin |
|---|---|
| Claude Code replaces Codex as the agentic development environment | User instruction. ChatGPT keeps the scientific coordination |
| Private repository `dagonstar-adaptive-workflows`, which remains private. Superseded on 4 December 2026: the repository becomes public | Scientific coordination, documentation, benchmarks and selected results |
| Forks nested in the root directory, independent and excluded by `.gitignore`. No submodules | Independent versioning without submodule complexity. Fork SHAs must be recorded in result manifests and exports |
| Git strategy: private repository `main` with short-lived branches; fork `main` mirrors upstream with no own contributions; development on dedicated branches following upstream conventions ([ADR-0002](adr/0002-git-branching-and-baseline.md)) | Simplicity proportionate to a single author and compatibility with upstream. GitFlow not adopted |
| Public development of the thesis code in the forks authorized. Every push requires approval | User instruction. No private mirror, Git bundle or dedicated backup system |
| Git identity only local to each repository, `user.name` "Simone Perrotta". Public email for the forks defined in Step 18 | Prohibition on modifying the global Git configuration |
| No installation of GitHub CLI or GitHub MCP for now | Git and SSH are sufficient. Redundant integrations are avoided |
| Step 16 multi-agent architecture as a starting point, with gradual activation of subagents. Agent Teams initially disabled, not ruled out | Token cost and experimental feature |
| No massive documentation checks through subagents | A single check consumed about 265k tokens |
| Native automatic compaction. Manual compaction is not mandatory at every milestone | Avoid rigid procedures without demonstrated benefit |
| Manual mode as default. Auto Mode not enabled | Keep manual approvals |
| No changes to global Claude Code configuration or system permissions | Shared workstation |
| `venv` environments with the system Python, without installing `uv` | No additional installation |
| Lightweight CI/CD for the coordination repository, to be built in Step 24 | Originally: limited GitHub Actions minutes for private repositories. The repository has been public since 4 December 2026 |
| Step numbering 14–25 kept | Continuity with the agreed roadmap |
| DAGonWeb baseline with DAGonStar `f62ceea`, separate from the development environment with DAGonStar `c5ae84a`, whose compatibility is not assumed | DAGonWeb `main` declares the dependency on `f62ceea` |
| The audit's "Decisioni da concordare" concern the bachelor's thesis and are out of the current scope | The audit stays unchanged. The clarification is recorded in [ENVIRONMENT.md](ENVIRONMENT.md) |

## Decisions approved on 3 December 2026 (Step 17 review)

| Decision | Rationale or origin |
|---|---|
| Original audit included in the private repository, with content and SHA-256 unchanged. Excluded from automatic exports to ChatGPT and from the public repositories. Superseded on 4 December 2026: the audit is kept outside version control | It contains workstation infrastructure information, without secrets |
| Local `user.email` in the private repository equal to the existing global Git value. Global configuration unchanged. Superseded on 4 December 2026 by the GitHub noreply address | Local-only identity |
| Empty directories kept without `.gitkeep`, to be handled in Step 19 | Avoid placeholder files before the structure is defined |
| Note in the local Claude Code memory kept. Versioned documentation remains the official source. Automatic memory management in Step 22 | Separate local operational preferences from shared decisions |
| First commit and first push authorized only for the private repository | Explicit user approval |

## Decisions approved on 3 December 2026 (Step 15 and Step 18)

| Decision | Rationale or origin |
|---|---|
| Claude account settings "Location metadata" and "Help improve our AI models" disabled | Step 15, carried out and confirmed by the user |
| Forks cloned via SSH into `dagonstar/` and `DAGonWeb/`; `upstream` over HTTPS for fetch only, with an invalid push URL | Protection against accidental pushes to the official repositories |
| Local fork `user.email` set to the account's GitHub noreply address | User preference: do not expose the personal email in public commits. Address derived from the account's public ID using GitHub's documented format. The user confirmed it matches the GitHub settings |
| Explicit prohibitions also cover simulations and `--dry-run`. Rule added to [AGENTS.md](../AGENTS.md) | In Step 18 a `git push --dry-run upstream` was run despite the prohibition. It stopped locally with no effect, but it remains a deviation |
| Local exclusions in the forks' `.git/info/exclude` for personal Claude Code files, worktrees and virtual environments | Do not modify the forks' official files |
| Initial scientific reference: DAGonStar `c5ae84a`, DAGonWeb `efcf77b` (DAGonWeb baseline with DAGonStar `f62ceea`) | SHAs agreed and verified at cloning. Future upstream updates do not update the baseline automatically |

## Decisions approved on 3 December 2026 (Step 19)

| Decision | Rationale or origin |
|---|---|
| ADRs 0001–0003 accepted: workspace structure, Git strategy and worktree strategy | User approval after review with ChatGPT |
| Annotated tags `thesis-baseline-2026-12-03` created in both forks and pushed only to their `origin` | Keep the baseline commits reachable. The full SHAs remain the definitive reference |
| English is the official language of technical and scientific artifacts. Conversations and operational reports stay in Italian. Both thesis titles are kept. The audit and the forks' official documents are not translated. Details in [AGENTS.md](../AGENTS.md) | User instruction, for consistency with upstream conventions and potential publication |

## Decisions approved on 4 December 2026 (Step 20)

| Decision | Rationale or origin |
|---|---|
| Root `CLAUDE.md` imports `AGENTS.md` and adds only Claude-specific rules, including the orchestration protocol and the worktree fallback | AGENTS.md stays canonical. The import is required because a CLAUDE.md disables native AGENTS.md loading |
| Five project subagents in `.claude/agents/`: `architect` (opus, read-only tools), `implementer` (sonnet), `test-runner` (haiku, no edit tools), `reviewer` (opus, read-only tools Read, Grep, Glob after the correction requested in the ChatGPT review, effective from the next session start), `research-analyst` (sonnet, read-only tools, no web tools) | Roles approved in the Step 16 plan. Minimum tools for each role. No `permissionMode`, `memory`, `isolation` or Agent tool, so the session's Manual mode applies and delegation cannot recurse |
| `implementer` does not use native worktree isolation | Native isolation targets the session's repository (the coordination repository) and not the forks |
| Empirical verification of native worktree targeting deferred until needed. `worktree.baseRef` unchanged | The approved test was stopped because the default `fresh` base fetches from `origin` ([ADR-0003](adr/0003-git-worktrees.md)) |

## Decisions approved on 4 December 2026 (repository visibility)

| Decision | Rationale or origin |
|---|---|
| The coordination repository becomes public after privacy remediation. It contains only material authorized for public release. Made public again by the user during Step 23, before its completion | User decision after review with ChatGPT. ChatGPT reviews published commits directly on GitHub |
| The original workstation audit and other confidential local material stay outside version control. The audit stays unchanged byte for byte | It contains infrastructure information about a shared workstation |
| History rewritten to remove the audit, personal and unnecessary infrastructure details and the personal commit email, preserving messages, author names and dates. Published with a single approved `--force-with-lease` on `main`. Commit SHAs in this repository's documentation refer to the rewritten history | Privacy remediation. A verified local backup is kept outside the repository |
| GitHub noreply address as local `user.email` in all three repositories | Do not expose the personal email in public commits |
| Pre-push confidentiality check for all three repositories ([AGENTS.md](../AGENTS.md)) | Public visibility of the whole workspace |
| `research/`, `prototypes/`, `experiments/` and `results/` contain only material authorized for public release. Publishing unpublished scientific results requires explicit approval ([ADR-0001](adr/0001-workspace-structure.md)) | Public repository |
| Step 23 renamed "Selective synchronization with ChatGPT", with numbering unchanged | Direct GitHub access replaces exports of published documentation |

## Decisions taken in Step 21 (4 December 2026, approved)

| Decision | Rationale or origin |
|---|---|
| Project permissions in `.claude/settings.json`: Manual mode, bypass and auto modes disabled, narrow `allow` for read-only inspection, `ask` for consequential operations, `deny` for forbidden ones | Increase autonomy for routine inspection while keeping explicit approval ([ENVIRONMENT.md](ENVIRONMENT.md)) |
| Deterministic `PreToolUse` guard hook with a confidentiality scan before commits and pushes | Enforce repository boundaries and the public-repository policy. It never allows and is not a security boundary |
| Confidential paths, service names and strings only in ignored local files | They must not be published |
| A missing local guard configuration keeps the built-in checks and makes commits and pushes prompt; an invalid one blocks all tool calls | Essential protections must not be disabled silently |
| The guard validates pushes on the resolved remote and refspecs, and asks when they cannot be resolved | A scan of `HEAD` alone can miss what is actually published |
| Changes to the guard and project settings prompt; changes to user-level Claude Code configuration are denied | Tamper protection without blocking legitimate maintenance |
| No project rules, one user-invoked skill (`status-update`), no sandbox, no new integrations | Minimal configuration. The sandbox lacks prerequisites on this workstation |

## Decisions taken in Step 22 (4 December 2026, approved)

| Decision | Rationale or origin |
|---|---|
| Native automatic compaction, with compaction guidance in a "Compact Instructions" section of CLAUDE.md. No custom summarization scripts, compaction hooks or extra LLM calls | Native mechanism supported by version 2.1.336, without duplicating the documentation |
| Context, model, effort and usage policy in CLAUDE.md; verified capabilities in [ENVIRONMENT.md](ENVIRONMENT.md). Subagent definitions and model assignments unchanged. No `opusplan`, custom router or Agent Teams | Minimal configuration; per-task model selection already belongs to the main session |
| Auto memory kept enabled with the native default, limited to operational feedback not yet in the versioned documentation. No subagent memory. Existing entries kept | Low overhead; the versioned documentation stays canonical |
| Commits in the three repositories carry Simone Perrotta as sole author with the noreply identity, without Claude trailers or promotional PR text. `attribution.commit` and `attribution.pr` empty in the project settings. History unchanged | Explicit user decision. It concerns Git identity only; any institutional obligation to declare the use of AI tools in the thesis or publications is a separate open question |
| Resume a session to continue the same activity; start a fresh one for an independent activity, excessive context or updated configuration. `/resume` is not mandatory | Clarification from the ChatGPT review |
| Negative security tests use synthetic inputs or controlled fixtures only ([AGENTS.md](../AGENTS.md)) | Clarification from the ChatGPT review: the Step 22 smoke test issued a real `git stash drop`, harmless only because no stash existed |
| Local Claude Code file permissions left unchanged | `~/.claude` is `700` and transcripts are `600`; no access by other users identified |

## Decisions taken in Step 23 (4 December 2026, approved)

| Decision | Rationale or origin |
|---|---|
| Evidence for ChatGPT is exported by `scripts/review_export.py`, a standard-library CLI with tests in `tests/`: explicit `REPOSITORY:PATH` selections, verbatim files, staged, unstaged and baseline diffs, repository state and SHA-256 hashes, in one Markdown artifact. No LLM, network, summaries or automatic test runs | ChatGPT cannot reach the workstation, and GitHub access depends on visibility. Deterministic, reviewable evidence |
| Conservative selection: repository boundaries and canonical paths enforced; traversal, symlinks, binary and non-UTF-8 files refused; local-only, credential, environment, cache, archive and Git-internal paths refused; untracked files need `--allow-untracked`, ignored files and untracked data need `--evidence`; size limit without truncation | Prevent accidental export of confidential or unauthorized material |
| The content scan reuses the confidential strings and protected paths of the ignored `guard.local.json` by reading its JSON format only, without importing guard code; any finding aborts the export without printing the value. Content exports require that file; without it only a status report is produced | Single local list of confidential values, minimal coupling. Pattern-based, not a guarantee |
| Exports are written only under the ignored `exports/` directory of the coordination repository (mode 600, no symbolic links in the path) or to standard output, and are inspected by the user before upload. Diffs and comparisons hide protected paths, `exports/` and renames or copies of protected files; repository directories must not be symbolic links | ChatGPT review corrections |
| The guard denies committing or pushing files under `exports/` of the coordination repository, even when force-added | Scoped guard change authorized in the ChatGPT review |
| Exporter limitations accepted: pattern-based scan, untracked copies of protected files recognised only by content, worktrees not yet selectable, checks and writes not atomic against concurrent workspace changes ([ENVIRONMENT.md](ENVIRONMENT.md)) | Final ChatGPT review; no further functionality |
| Documentation duplication reduced: STATUS keeps outcomes and references, baseline SHAs only in BASELINE.md, ENVIRONMENT capability tables consolidated by version | Proposals approved in the ChatGPT review |

## Decisions taken in Step 24 (5 December 2026)

| Decision | Rationale or origin |
|---|---|
| Three reference environments with system CPython 3.12.3, each in its own ignored `venvs/<id>/`: `dagonstar-c5ae84a` (A), `dagonweb-baseline-efcf77b` (B), `dagonweb-integrated-c5ae84a` (C). Quality and CWL environments deferred until justified | Step 24.2 design, accepted in the ChatGPT review with corrections. C is an integrated compatibility environment, not a decision about where the thesis implementation lives |
| DAGonStar installed non-editable from Git, pinned to a full commit. Package version 3.0.0 is never evidence of the commit; identity comes from `direct_url.json` and from comparing the installed files with the Git tree. Editable installs only for development in fork worktrees ([ADR-0003](adr/0003-git-worktrees.md), amended) | Both DAGonStar commits declare version 3.0.0 |
| B installs the fork's `requirements-dev.txt` unchanged. C's requirements are derived by `scripts/environment_spec.py` from the original DAGonWeb files at the pinned commit, replacing only the DAGonStar declaration and failing on any unexpected source difference; all application dependencies resolve together | No modification of upstream requirement or packaging files |
| Separate artifacts: direct specifications, resolved constraints, normalized provenance manifests (in `environments/`, published) and raw local evidence (`exports/evidence/step24/<id>/`, ignored, never published, shared only through the unchanged review exporter). Constraints and manifests are recorded only from real installation evidence; build-backend pins are provisional; no claim of binary reproducibility | ChatGPT review correction: raw `pip freeze` is not a constraints file, and raw pip output and direct URL metadata can contain local paths |
| Test isolation controls are defense in depth, not a sandbox. No blanket upstream test-suite execution; only reviewed test groups with controlled fixtures, in a later authorized testing phase. External requests to ipinfo.io are not authorized. Real SSH daemon, Slurm, Docker and Kubernetes integration tests, including `DAGonWeb/tests/test_hpc_sshd.py`, stay excluded. Only paths created by an authorized run are tracked and cleaned. Upstream code is not changed to make tests pass | ChatGPT review of the Step 24.2 testing plan, after verifying the context-script, Docker, Kubernetes and scratch findings against the published source |
| `fabric3` pinned to the source distribution 1.10.2.post3 by URL and SHA-256 (`environments/fabric3-pin.txt`), with a source-build exception for that archive only, besides DAGonStar. A second installation attempt of A used new `-attempt2` paths, preserving the failed one | Upstream metadata conflict between `paramiko==3.4.1` and every `fabric3` wheel. Accepted in the ChatGPT review as a resolver solution, not as evidence of functional compatibility |
| Environment A accepted: installation, dependency consistency, provenance, smoke, constraints and manifest. Its full functional baseline validation remains pending. B and C are resolved independently of A's constraints | Independent ChatGPT review, reported by the user, and the instructions for preparing B and C |
| `scripts/environment_record.py`, the per-environment `record.json` files and the shared B/C installation procedure accepted. B installed with that procedure, resolved without A's constraints | Independent ChatGPT review and user authorization, 5 December 2026 |
| Environment B installation accepted; its bounded smoke authorized, with constraints and manifest generated only after a pass | Independent ChatGPT review and user authorization, 5 December 2026 |
| Environment B definitively accepted (installation, consistency, provenance, smoke, constraints and manifest). C installed from the verified derived requirements, resolved without the constraints of A or B | Independent ChatGPT review and user authorization, 5 December 2026 |
| Environment C installation accepted; its bounded smoke, constraints, manifest and the Step 24.3 checkpoint authorized. Next activity: Step 24.4 (Testing), not yet authorized | Independent ChatGPT review and user authorization, 5 December 2026 |
| Step 24.3 definitively approved. Step 24.4 (Testing) is the next activity and is not started; no preliminary phase of it is authorized | Positive conclusion of the independent ChatGPT review, reported by the user, 5 December 2026 |
| The selective preservation and cleanup of local exports is an activity of Step 24.6. Evidence needed to verify and reproduce the environments is preserved, and every removal needs explicit approval | User instruction, 5 December 2026 |

## Decisions taken in Step 24.4 (6–7 December 2026, approved)

| Decision | Rationale or origin |
|---|---|
| Testing runs only controlled, explicitly reviewed selections, test by test, with pinned harness files and allowlist; one authorized execution, stop at the first failure, no relaxation of controls to obtain a pass | User authorizations and ChatGPT reviews of Phases 2–5 |
| Reference environments and forks are preserved; tests run from `git archive` copies and every execution is checked by before and after snapshots | Reproducibility of the baselines |
| Providers are replaced by deterministic mocks and synthetic local HTTP fixtures owned by the test process | No real LLM or existing service is needed for infrastructure testing |
| The safeguards (environment built from nothing, shims, audit guard also in Python children, timeouts, survivor cleanup) are defence in depth, not an OS-level sandbox | Unprivileged network namespaces are unavailable; native code and non-Python children are not observed |
| Network and real service access require a justified purpose and specific authorization. This is not a general prohibition: real local execution, including Batch, Slurm and agentic runs, remains a legitimate later target | User statement, 7 December 2026 |
| Shell execution controls are targeted safeguards for explicitly selected tests (expected command and script forms, refusal of anything else), not an OS-level sandbox or a guarantee of complete network or filesystem isolation. No generic shell sandbox is built | ChatGPT review of the Phase 6 proposal |
| The Step 24 exclusions stay in force (ipinfo.io; real SSH daemon, Slurm, Docker and Kubernetes integration tests). The previous decision is not an authorization to run them | Phase 6 instructions |
| Residual limitations of the Phase 6 safeguards accepted strictly for the eight selected executions | User execution authorization after ChatGPT review, 7 December 2026 |
| Phase 6 results accepted; no further infrastructure testing campaign is required at this stage. Step 24.4 is closed with 193 successful executions of 156 distinct tests (Phases 4–6). This is not full upstream coverage, real Slurm validation or scientific baseline validation, which remains Step 25 | Independent ChatGPT review of the exported results, reported by the user, 7 December 2026 |
| The test harness and detailed evidence stay local and ignored. Reusable CI test infrastructure is decided in Step 24.5; evidence inventory, private backup and selective cleanup belong to Step 24.6 | User instruction, 7 December 2026 |

## Decisions taken in Step 24.5 (7 December 2026, approved)

| Decision | Rationale or origin |
|---|---|
| CI is introduced in stages. Only `Coordination CI` is implemented. `Reference CI` stays a staged proposal (R0: reconstruction and provenance of A, B and C; R1: selected Phase 4 `strict` tests); neither stage is authorized | Design reviewed positively with corrections by ChatGPT; user authorization limited to the coordination layer |
| `Coordination CI` runs the synthetic coordination and guard tests and the static specification checks: explicit `ubuntu-24.04`, system Python 3.12 with the version recorded and no patch requirement, `actions/checkout` pinned by full SHA, canonical forks at full baseline SHAs with verified HEADs, `contents: read`, no persisted credentials, package installation, cache or deployment | Review corrections to the design. A GitHub-hosted runner has no access to the original environments or local evidence |
| Test counts are not workflow requirements. `check-spec` is not presented as validation of installation evidence or provenance manifests | Counts change with the tests; the evidence exists only on the workstation |
| `feature/ci-coordination` integrated into `main` by fast-forward, without merge commit; the branch is kept | User authorization after the pull request run |
| `Coordination CI` accepted as completed and validated. Step 24.5 remains in progress | Independent ChatGPT verification of the integration and of runs `47871212863` and `47871826022`, reported by the user |
| R0 design accepted: reconstruction from the recorded constraints compared with the manifests; one versioned script `reference_check.py` reusing `environment_record.py` unchanged, instead of publishing the shell harness; manual dispatch plus a pull request trigger limited to the workflow and the script; no artifact upload. Local implementation with synthetic and static checks authorized; no run on GitHub Actions | Positive independent ChatGPT review and user approval, 7 December 2026 |
| R0 additions: platform and pip verified before dependency installation; the path and symbolic link rules of `environment_record.py` respected; the protections of the original smoke preserved; limits of the trigger and of the reconstruction documented; report, manifest, installed metadata and provenance cross-checked, without locally built wheel hashes | User instruction with the R0 authorization |
| The archive download of R0 uses the `curl` command of the original installation script: HTTPS, no inherited proxy, no redirect following, time and size limits, mandatory SHA-256 | Correction required by the independent review of the implementation |
| `feature/ci-reference` integrated into `main` by fast-forward at `39e27c8`, without merge commit; the branch is kept | User authorization after the pull request runs |
| `Reference CI` R0 accepted as completed and technically validated: reconstruction from the recorded constraints, correspondence with the manifests, provenance, consistency and compatibility smoke. Not binary reproducibility, functional validation or scientific baseline validation. Recorded artifacts stay unchanged. R1 is not authorized | Independent ChatGPT verification of runs `47905353068` and `47906469579`, reported by the user, 7 December 2026 |

## Decisions taken in Step 24.5, R1 (8 December 2026, approved)

| Decision | Rationale or origin |
|---|---|
| R1 runs the three Phase 4 `strict` groups (46 distinct tests, 64 executions) as one more step of the `Reference CI` jobs, on the environments rebuilt by R0 | Positive independent ChatGPT review and user approval of the four design decisions |
| Only a reduced guard, a runner, the test selection and synthetic tests are published; the rest of the Phase 4 harness stays local | Same |
| `sudo` is authorized in the workflow only to create namespaces on the ephemeral GitHub-hosted runner, with system programs at absolute paths and controlled arguments; no repository Python runs as root; never on the workstation or any other project machine. Actually executing it needs the separate authorization of the first run | User instruction |
| All capability sets are dropped; identity, groups, capabilities, `no_new_privs` and namespace separation are verified by inspection before tests; no fallback without isolation | User instruction |
| Executed identifiers must equal the selection; expected failures, unexpected successes, xfail, xpass and deselection are rejected | User instruction |
| The Python guard is documented as not being a complete filesystem sandbox | User instruction |
| The guard denies every bind other than a loopback ephemeral one, and a run is accepted only if its guard log is exactly the Phase 4 bind | Correction required by the independent review of the implementation |
| `sudo` stays in `reference_test.py`, invoked by the workflow step | User approval after review |
| `feature/ci-reference-r1` integrated into `main` by fast-forward at `ba4fcc2`, without merge commit; the branch is kept | User authorization after the pull request #3 runs |
| `Reference CI` R1 and Step 24.5 accepted as completed. Technical validation only, not functional or scientific validation of the baseline (Step 25). Step 24.6 is the next activity and is not authorized | Independent ChatGPT verification of runs `48038876976`, `48038876972`, `48040665403` and `48042519628`, reported by the user, 8 December 2026 |

## Decisions taken in Step 24.6 (8 December 2026, approved)

| Decision | Rationale or origin |
|---|---|
| Only regenerable material in test run directories is removed: source copies identical to a pinned fork commit and harness-generated shims and links. Verification inputs, harnesses, evidence, review exports and the unused Fabric3 archives are kept; nothing outside `exports/` is part of the removal | Positive independent ChatGPT review of the plan and user approval |
| One private compressed archive outside the workspace, verified by controlled extraction, with a second copy on the user's computer; no repository or service for backups | User approval; second copy confirmed by the user |
| Removal by a reviewed script pinned to the approved list and archive digests, with synthetic tests, a synchronized log and no automatic resume | Independent review of the script |
| The temporary verification extraction is left for the user to remove: the project guard denies recursive deletion outside the project and is not bypassed | Applied during Step 24.6.3 |
| Step 24 closed. Its results are technical; functional and scientific baseline validation is Step 25, not authorized | Positive independent ChatGPT review of Step 24.6.3, reported by the user, 8 December 2026 |

## Proposals and open issues

- Explore a modular, reusable solution for adaptive workflow creation, usable independently of the DAGonWeb interface. After studying the original architecture, evaluate placing it in the DAGonStar engine, in DAGonWeb or in an independent module.
- Confirm with the supervisor the scientific self-sufficiency of objective 1, and agree on metrics, baseline and benchmarks.
- Target branch of future upstream pull requests: `main` or `development`.
- Institutional rules on declaring the use of AI tools in the thesis and in publications, to be verified; separate from the sole-author Git convention. Possible constraints on scientific publication.
- Sandbox not enabled (prerequisites missing, see [ENVIRONMENT.md](ENVIRONMENT.md)). Transcript permissions verified in Step 22.
- Authorized LLM backends, if any, to be chosen in a later phase.
