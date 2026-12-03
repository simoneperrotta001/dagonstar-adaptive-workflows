# Experiments

Initial state. No thesis experiment has been run. The GPU checks in the audit document the workstation.

For each experiment, record question, hypothesis, baseline, changed variable, authorized fixture or dataset, split if applicable, seed, versions and SHAs of the three repositories, environment, commands, metrics, outcome and limitations. Define success criteria and aggregation method in advance.

As a proposal for objective 1, compare on the same deterministic cases the validity of the workflows, compliance with task requirements and cost in interactions. Agree on rubrics and metrics before measuring. Objective 2, if activated, will have a separate protocol.

Each experiment will have the directory `experiments/<EXP-NNN-slug>/` and its selected results in `results/<EXP-NNN-slug>/` ([ADR-0001](adr/0001-workspace-structure.md)). Store in `results/` only selected results and reproducible metadata. Use `results/raw/` or `results/runs/` for local raw outputs.
