# ADR-0001 — Workspace structure

- **Status:** accepted on 3 December 2026
- **Date:** 3 December 2026

## Context

The workspace hosts the coordination repository (private until 4 December 2026, then public) and the two public forks, nested and ignored. The layout decision is recorded in [DECISIONS.md](../DECISIONS.md). A structure is needed that separates upstream code, experimental prototypes and scientific documentation, without empty directories or placeholder files.

## Decision

Target structure. Each directory is created only when it receives its first content with a concrete purpose.

| Path | Content | Planned creation |
|---|---|---|
| `docs/` | Project status, decisions, architecture, environment, baseline | Existing |
| `docs/adr/` | Numbered Architecture Decision Records (`NNNN-title.md`) | Step 19 |
| `research/` | Literature, research questions, hypotheses, methodology | With the first scientific notes |
| `experiments/<EXP-NNN-slug>/` | Protocol (`README.md`), configurations and analysis of one experiment | With the first experiment |
| `prototypes/` | Independent prototypes not yet assigned to a fork or a package | With the first independent prototype |
| `results/<EXP-NNN-slug>/` | Selected results with a reproducible manifest (SHAs of the three repositories, environment, commands, seed) | With the first results |
| `environments/` | Reproducible environment specifications, one directory per reference environment: direct dependency specifications, derivations, and, after authorized installations, resolved constraints and normalized provenance manifests. No raw evidence ([environments/README.md](../../environments/README.md)) | Step 24 |
| `venvs/` | Local virtual environments of the reference configurations, ignored, one per environment identifier | Step 24, at the first authorized installation |
| `exports/` | Ignored local review exports, and raw local evidence under `exports/evidence/` | Step 23 |
| `scripts/` | Deterministic automation, with no LLM calls | Step 23 |
| `tests/` | Tests for `scripts/` and `prototypes/`. Fork tests stay in the forks | Steps 23–24 |
| `.claude/` | Versionable agent configuration | Steps 20–22 |
| `dagonstar/`, `DAGonWeb/` | Independent forks, ignored | Existing |
| `worktrees/` | Local worktrees, ignored ([ADR-0003](0003-git-worktrees.md)) | Only for parallel activities |

Content separation:

- Upstream code and its modifications live only in the forks, on dedicated branches ([ADR-0002](0002-git-branching-and-baseline.md)).
- Prototypes that modify DAGonStar or DAGonWeb live in `experiment/*` branches of the forks. Independent prototypes live in `prototypes/` until their placement is decided.
- Scientific documentation lives in `docs/` and `research/`. Raw outputs stay local in `results/raw/` and `results/runs/`, which are already ignored.

When `research/` and `experiments/` receive content, `docs/LITERATURE.md` and the protocol in `docs/EXPERIMENTS.md` will be moved there to avoid duplication.

## Consequences

- The pre-existing empty directories `research/`, `results/` and `environments/` have been removed and will be recreated with their first content.
- Tools launched from the root (linters, tests) must exclude `dagonstar/`, `DAGonWeb/`, `worktrees/`, `venvs/` and `exports/`.
- Amendment of 4 December 2026: the coordination repository is public. `research/`, `prototypes/`, `experiments/` and `results/` may contain only material authorized for public release. Publishing unpublished scientific results requires explicit approval. Material not yet authorized stays local and untracked.
- The final placement of the adaptive module (engine, DAGonWeb or independent package) remains open until the baseline study.
