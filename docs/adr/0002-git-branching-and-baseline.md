# ADR-0002 — Git strategy and baseline preservation

- **Status:** accepted on 3 December 2026
- **Date:** 3 December 2026

## Context

The three repositories are versioned independently. The upstreams use `main`, a maintainers' `development` branch and `feature/*`, `fix/*` and `docs/*` branches (DAGonWeb), with commit messages written as imperative sentences in English. The initial scientific reference is DAGonStar `c5ae84a` and DAGonWeb `efcf77b`, with the DAGonWeb baseline on DAGonStar `f62ceea` (upstream tag `v3.0.0`). Upstream evolves quickly.

## Decision

**Coordination repository**

- `main` with short-lived branches (`docs/*`, `feature/*`, `experiment/*`) only when useful.
- Integration into `main` after review. Every push requires approval.
- Since 4 December 2026 the repository is public. The pre-push confidentiality check described for the forks applies here too.
- No force push on `main`. The only exception was a single approved `--force-with-lease` on 4 December 2026, to publish the history rewritten for privacy remediation.

**Forks**

- `main` mirrors `upstream/main` and receives no own commits. It is updated only with `git merge --ff-only upstream/main`. Pushing to `origin/main` requires approval.
- `feature/*`, `fix/*`, `experiment/*` and `docs/*` branches are created only for concrete activities. The name describes the activity in English, for example `feature/adaptive-task-suggestions`.
- The forks do not use a `development` branch, because it would be confused with `upstream/development`. If integration of several branches becomes necessary, `integration/<topic>` will be used, subject to a motivated decision.
- Scientific work starts from the baseline tag (below). A contribution intended for upstream is realigned to the target branch when the pull request is opened. The target branch is still to be decided.
- Commits follow the upstream style: English subject written as an imperative sentence of at most 72 characters, a body explaining why, small changes verifiable with the commands given in the official `AGENTS.md` files.
- Public development in the forks is authorized. Before every push, check that no confidential information and no unauthorized unpublished scientific results are included.
- No force push on `main`. On a personal branch only `--force-with-lease` is allowed, with approval.

**Baseline preservation**

1. The full SHAs are recorded in [BASELINE.md](../BASELINE.md) and are the canonical reference.
2. Each fork has the annotated tag `thesis-baseline-2026-12-03`: on `c5ae84a` in DAGonStar and on `efcf77b` in DAGonWeb. The tag keeps the commits reachable even if `main` moves forward or upstream rewrites history. For `f62ceea` the upstream tag `v3.0.0` is used, verified locally. Both baseline tags were pushed to their `origin` on 3 December 2026, with explicit approval.
3. Experiments and manifests record full SHAs, never moving references such as `main` or `upstream/main`.
4. Updating the baseline requires an explicit decision, a new dated tag and an entry in DECISIONS. Previous tags are kept.

## Rejected alternatives

- GitFlow with `develop` and `release/*`: disproportionate for a single author.
- Thesis work on the forks' `main`: it would prevent comparison with upstream and clean pull requests.

## Consequences

- Comparison with the baseline is always `git diff thesis-baseline-2026-12-03...<branch>`.
- Disclosure of AI use in public commits remains subject to the institutional rules.
