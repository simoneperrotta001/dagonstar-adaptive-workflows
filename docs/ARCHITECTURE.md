# Architecture to verify

Official repositories selected for the upcoming study:

- [DAGonStar](https://github.com/DagOnStar/dagonstar), `main` at `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b`
- [DAGonWeb](https://github.com/DagOnStar/DAGonWeb), `main` at `efcf77b4ebe9dd63debb762349c0c0c57b9f1f29`

On 3 December 2026 the presence of the paths below was verified on the remote, without a checkout. Their behaviour remains to be reconfirmed on the checkouts.

| Element | Behaviour to reconfirm on the checkouts |
|---|---|
| `TaskType.LLM`, `dagon/llm.py` | `LLMTask` sends a single request to an OpenAI-compatible provider and stores the response in the workflow |
| `TaskType.AGENTIC`, `dagon/agentic/` | `AgenticTask` runs a decision loop with budget, tools, evaluation, feedback and guardrails |
| DAGonWeb assistant, `app/agents/` (`assistant.py`, `llm.py`, `tools.py`, `routes.py`) | Edits and validates a workflow draft through tool calling. According to the upstream `AGENTS.md`, the assistant only edits drafts and the user applies them |
| `examples/llm/`, `examples/agentic/` | Identify the deterministic fixtures and verify how to run them |

## Elements verified on the remote

- Both repositories have their own `AGENTS.md` with agent constraints, which must be followed in the forks.
- DAGonStar: tests with `unittest`, `ruff` and `mypy` checks on a defined set of files, Python 3.8 to 3.13 support, mandatory CWL interoperability and optional FAIR metadata. Release 3.0 also introduces `TaskType.META` and `TaskType.VOLUME`. The repository contains `AUDIT_REPORT_AGENTIC_TASK_2026-11-14.md`, useful for the baseline study.
- DAGonWeb: tests with `pytest`, Alembic migrations, accessibility and GDPR constraints. `app/task_specs.py` is the single registry of task types. `requirements.txt` declares DAGonStar at commit `f62ceea`.
- Upstream branches: DAGonStar `main`, `development`, `testing`; DAGonWeb `main`, `development` and `feature/*` branches. Recent pull requests merge into `main`.

## Operational constraints from the official `AGENTS.md` files

The `AGENTS.md` files were read on the local checkouts on 3 December 2026, at the reference SHAs. Constraints relevant to the thesis:

- DAGonStar, Agentic Task and LLM Task: provider and agent configuration lives in `dagon.ini` profiles. Keys are read from environment variables and must never be persisted, logged or exported. Tests and examples use the deterministic `mock` adapter or a loopback server and do not require a live model. A change requires consistent updates to `tests/test_agentic_*.py`, the interoperability tests, `examples/agentic/`, the tutorial lessons, `docs/agentic_*.md`, the CWL/FAIR/JSON documentation and `coverage.json`.
- DAGonStar in general: CWL export must be preserved, FAIR metadata stays optional, minimum compatibility is Python 3.8. Changes to structured `workflow://` traversal require regression tests for FaaS, LLM, Web and Native tasks. Documentation must describe only implemented behaviour.
- DAGonWeb: the LLM assistant only edits drafts, which the user applies. `app/task_specs.py` is the single registry of task types. The DAGonStar JSON document format must be preserved, and DAGonWeb metadata goes only in the `dagonweb` extension. Every model change requires an Alembic migration. Interface changes must be checked against WCAG 2.1 AA and GDPR.

These constraints affect the cost of any upstream contribution and must be considered when choosing where the adaptive module lives.

## Study guidelines

The supervisor suggested studying DAGonWeb and the AI task types. Record SHAs, branches, actual paths and observed interfaces. As a design hypothesis, evaluate an integration point for the creation phase and a separate interface for future adaptation during execution. The integration points depend on the code analysis.
