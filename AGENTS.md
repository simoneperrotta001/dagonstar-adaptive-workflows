# Agent instructions

Before every activity, read this file, [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md), [STATUS.md](STATUS.md) and [docs/DECISIONS.md](docs/DECISIONS.md). Consult other documents only when relevant. In the `dagonstar/` and `DAGonWeb/` forks, also follow that repository's own `AGENTS.md`.

## Roles

- ChatGPT supports scientific research, design, review and critical analysis.
- Claude Code analyses the actual code, implements, runs tests, debugs and conducts experiments.
- The versioned documentation in this repository is the shared source of truth. ChatGPT reviews published commits directly on GitHub. Uncommitted changes, local test evidence and repository-state reports are shared selectively, as verbatim exports produced by `scripts/review_export.py` (examples in its `--help`) and inspected by the user before upload.

## Repositories

- `dagonstar-adaptive-workflows`: public scientific coordination repository. It contains only material authorized for public release. Confidential local material, including the original workstation audit, stays outside version control.
- `dagonstar/` and `DAGonWeb/`: public forks, cloned in the root directory, versioned independently and excluded from this repository through `.gitignore`. Their `main` mirrors upstream and receives no own contributions. Development happens on dedicated branches ([ADR-0002](docs/adr/0002-git-branching-and-baseline.md)).

## Language

- English is the official language of all technical and scientific artifacts: documentation (including this file, README, PROJECT_CONTEXT, STATUS, ADRs, ROADMAP and DECISIONS), agent configuration (subagents, skills, rules, hooks), code, comments, docstrings, commits, issues, pull requests, tests, benchmarks, notebooks and experimental protocols.
- Conversations with the user and operational reports are in Italian.
- The thesis keeps both official titles, Italian and English.
- The original workstation audit stays in its original form, unchanged byte for byte. The forks' official documents are never translated, and are modified only when an authorized contribution requires it, following upstream conventions.

## Documentation

After every significant activity, update STATUS.md with date, objective, completed activities, modified files, affected repositories/branches/commits, tests and outcomes, motivated decisions, open issues, next activity and required approvals. Update other documents when relevant, without duplicating content. Distinguish verified facts, hypotheses, proposals and approved decisions. Follow upstream conventions for code, comments, commits and documentation intended for the forks.

## Authorizations and constraints

- Execute only the step explicitly authorized by the user and recorded in STATUS.md. Keep the manual approval mode.
- Follow explicit prohibitions strictly, even when an operation seems harmless: simulations, `--dry-run` and alternative checks fall under the prohibition. When in doubt, ask before acting.
- Negative security tests use synthetic inputs or controlled fixtures. Never attempt a prohibited real operation merely to verify that a guard blocks it.
- Commits, pushes, merges and pull requests require explicit approval.
- Before every push to any of the three repositories, check that it contains no credentials, personal data, unnecessary infrastructure information or unauthorized unpublished scientific results.
- Without explicit authorization it is forbidden to: modify the repositories of the previous bachelor's thesis; modify existing Python or Conda environments; install software or global dependencies; use `sudo`; modify NVIDIA drivers, CUDA or system configuration; terminate other users' processes; modify global Git configuration or global agent configuration.
- Do not read, export or publish credentials, secrets, personal data or unnecessary infrastructure information. Do not publish unpublished scientific results without authorization.
- The existing LLM services on the workstation are excluded from any use, query, modification and shutdown.
- Preserve the original workstation audit report in full. It is kept outside version control and is never published.
