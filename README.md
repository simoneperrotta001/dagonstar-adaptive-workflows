# DAGonStar Adaptive Workflows

**Design and Evaluation of AI-Based Adaptive Strategies for Agentic Workflows in DAGonStar**

*Progettazione e valutazione di strategie adattive basate sull'Intelligenza Artificiale per workflow agentici in DAGonStar* (official Italian title)

Private scientific coordination repository of the master's thesis. The thesis studies the DAGonStar ecosystem, including DAGonWeb, LLM Task and Agentic Task. The main contribution concerns assisted workflow creation and task definition. Adaptation during execution is an optional second contribution.

- [Scientific context](PROJECT_CONTEXT.md), [status](STATUS.md) and [working protocol](AGENTS.md)
- [Decisions](docs/DECISIONS.md), [roadmap](docs/ROADMAP.md) and [architecture](docs/ARCHITECTURE.md)
- [Environment](docs/ENVIRONMENT.md)
- [Baseline](docs/BASELINE.md), [experiments](docs/EXPERIMENTS.md) and [literature](docs/LITERATURE.md)

## Organization

| Repository | Visibility | Local location |
|---|---|---|
| `simoneperrotta001/dagonstar-adaptive-workflows` | Private | Root directory |
| `simoneperrotta001/dagonstar`, fork of `DagOnStar/dagonstar` | Public | `dagonstar/`, ignored by this repository |
| `simoneperrotta001/DAGonWeb`, fork of `DagOnStar/DAGonWeb` | Public | `DAGonWeb/`, ignored by this repository |

The three repositories are versioned independently. The workspace structure, the Git strategy and the use of worktrees are described in the [ADRs](docs/adr/). Directories are created only when they receive content.
