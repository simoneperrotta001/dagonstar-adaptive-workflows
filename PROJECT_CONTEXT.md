# Scientific context

The Italian and English titles are given in the [README](README.md). The scope covers the whole DAGonStar ecosystem.

## Objective 1 — Main and mandatory

Design, implement and evaluate AI-based adaptive strategies for assisted workflow creation and task definition, also considering the DAGonWeb assistant. The contribution must be able to sustain a self-contained master's thesis, subject to the supervisor's scientific confirmation.

The direction to explore is a modular, reusable solution for adaptive workflow creation, usable independently of the DAGonWeb interface. Where the logic lives remains open. After studying the original architecture, the DAGonStar engine, DAGonWeb and an independent module will be evaluated.

## Objective 2 — Secondary and optional

Study adaptation during workflow execution. Its activation depends on time, resources and the results of objective 1. Contributions must be modular, separately evaluable and potentially integrable.

## Reference repositories

The public personal forks of DAGonStar and DAGonWeb start from the official `main` branch of each repository, as agreed with the supervisor: `DagOnStar/dagonstar@c5ae84a` and `DagOnStar/DAGonWeb@efcf77b`, recorded on 3 December 2026. Public development of the thesis code in the forks is authorized. Changes will concern only the components required by the chosen solution. Organization and remotes are described in the [README](README.md).

DAGonWeb `main` declares DAGonStar at commit `f62ceea` (release 3.0.0) as its dependency, which differs from the current DAGonStar `main`. The DAGonWeb baseline uses the declared configuration. The development environment with DAGonStar `c5ae84a` is separate, and its compatibility is not assumed.

## Scientific requirements

Rigor, modularity, reproducibility and potential interest for a publication. The methodological choice remains open. Reinforcement Learning, Contextual Bandits, supervised learning and hybrid approaches are candidates to be evaluated according to the problem, the evidence and the available data.
