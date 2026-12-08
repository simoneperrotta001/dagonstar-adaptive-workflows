# Roadmap

Every step requires the user's explicit authorization. Detailed acceptance criteria are defined when each step is authorized.

## Infrastructure and working method

| Step | Activity | Status |
|---|---|---|
| 14 | GitHub SSH authentication | Completed |
| 15 | Privacy and initial permissions | Completed: Claude account privacy settings disabled. Permissions of local transcripts verified in Step 22 |
| 16 | Claude Code migration and planning | Completed on 3 December 2026, plan approved with clarifications |
| 17 | Private repository initialization | Completed on 3 December 2026, first commit `e289595` |
| 18 | Fork cloning and `origin`/`upstream` configuration | Completed on 3 December 2026, approved |
| 19 | Professional structure, branching and worktrees | Completed on 3 December 2026: ADRs 0001–0003 accepted, baseline tags created |
| 20 | Multi-agent architecture and custom subagents | Completed on 4 December 2026: CLAUDE.md and five agents, `architect` smoke test passed, native worktree verification deferred. Coordination repository history remediated for public visibility |
| 21 | Skills, hooks, rules and granular permissions | Completed on 4 December 2026 |
| 22 | Compaction, memory, models and Pro quota optimization | Completed on 4 December 2026, approved |
| 23 | Selective synchronization with ChatGPT: direct review of published commits on GitHub, selective sharing of uncommitted changes, deterministic local test evidence, repository-state reports, confidentiality checks before sharing | Completed on 4 December 2026, approved |
| 24 | Isolated environments, testing and CI/CD | In progress: 24.1–24.3 completed and approved on 5 December 2026; 24.4 completed on 7 December 2026; 24.5 in progress. Phases below |
| 25 | Study and validation of the original baseline | Not started |

## Step 24 phases

| Phase | Activity | Status |
|---|---|---|
| 24.1 | Read-only inspection | Completed, reviewed |
| 24.2 | Design of environments, testing and CI | Completed, reviewed with corrections |
| 24.3 | Reference environments A, B and C, constraints and provenance manifests, import-level smoke validation | Completed on 5 December 2026, approved. Full functional baseline validation not included |
| 24.4 | Testing | Completed on 7 December 2026: Phases 1–6 reviewed through exported evidence; 193 successful executions of 156 distinct tests, selected tests only, mock scheduler. Full functional and scientific baseline validation not included (Step 25) |
| 24.5 | CI/CD, including the decision on reusable CI test infrastructure | In progress: design reviewed and `Coordination CI` completed and validated on 7 December 2026. `Reference CI` R0 (reconstruction and provenance of A, B and C) completed and technically validated on 7 December 2026, not a functional validation; R1 (46 selected upstream tests on the R0 environments) implemented locally on 8 December 2026, awaiting review, never run |
| 24.6 | Final consolidation, including the selective preservation and cleanup of local exports: inventory with checksums, preservation of the inputs needed to verify the environments and of the evidence behind decisions, private backup, then removal only of the approved items | Not started |

## Subsequent scientific phases

1. Agree on research questions, baseline, benchmarks and evaluation criteria for objective 1. Define the mock-based cases before choosing a strategy.
2. Design, implement and evaluate the main contribution. Document limitations, experimental conditions and selected results.
3. Evaluate whether to start objective 2 based on the results of the first, time and available resources.

The thesis scope does not expand without approval. The original baseline must be studied and validated before introducing adaptive strategies.
