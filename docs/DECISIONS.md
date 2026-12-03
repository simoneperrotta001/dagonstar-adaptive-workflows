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
| Private repository `dagonstar-adaptive-workflows`, which remains private | Scientific coordination, documentation, benchmarks and selected results |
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
| Lightweight CI/CD for the private repository, to be built in Step 24 | Limited GitHub Actions minutes for private repositories |
| Step numbering 14–25 kept | Continuity with the agreed roadmap |
| DAGonWeb baseline with DAGonStar `f62ceea`, separate from the development environment with DAGonStar `c5ae84a`, whose compatibility is not assumed | DAGonWeb `main` declares the dependency on `f62ceea` |
| The audit's "Decisioni da concordare" concern the bachelor's thesis and are out of the current scope | The audit stays unchanged. The clarification is recorded in [ENVIRONMENT.md](ENVIRONMENT.md) |

## Decisions approved on 3 December 2026 (Step 17 review)

| Decision | Rationale or origin |
|---|---|
| Original audit included in the private repository, with content and SHA-256 unchanged. Excluded from automatic exports to ChatGPT and from the public repositories | It contains workstation infrastructure information, without secrets |
| Local `user.email` in the private repository equal to the existing global Git value. Global configuration unchanged | Local-only identity |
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

## Proposals and open issues

- Explore a modular, reusable solution for adaptive workflow creation, usable independently of the DAGonWeb interface. After studying the original architecture, evaluate placing it in the DAGonStar engine, in DAGonWeb or in an independent module.
- Confirm with the supervisor the scientific self-sufficiency of objective 1, and agree on metrics, baseline and benchmarks.
- Target branch of future upstream pull requests: `main` or `development`.
- Institutional rules on AI use, including any disclosure in public commits, and possible constraints on scientific publication.
- Permissions of local Claude Code transcripts, sandbox and Claude Code features not yet confirmed, including `isolation: worktree` with nested repositories, to be verified in the relevant steps.
- Authorized LLM backends, if any, to be chosen in a later phase.
