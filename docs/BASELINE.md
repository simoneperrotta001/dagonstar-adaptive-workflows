# Baseline

The objective 1 baseline remains to be selected and measured. The candidates are the existing DAGonWeb assistant at the reference commit and a fixed procedure on deterministic mock-based cases. Verify that every comparison uses the same inputs, validation criteria and applicable budgets.

The LLM and Agentic examples identified by the preliminary analysis are candidates for component behaviour checks. Reconfirm their presence on the checkouts and document fixtures, expected output and execution commands.

## Canonical references

| Repository | SHA | Git reference |
|---|---|---|
| DAGonStar | `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b` | Annotated tag `thesis-baseline-2026-12-03`, local and on `origin` |
| DAGonWeb | `efcf77b4ebe9dd63debb762349c0c0c57b9f1f29` | Annotated tag `thesis-baseline-2026-12-03`, local and on `origin` |
| DAGonStar declared by DAGonWeb | `f62ceea7757ae313ce8d7fc6130896c9e7e83326` | Upstream tag `v3.0.0`, ancestor of `c5ae84a` |

The full SHAs are the definitive scientific reference. They do not change with upstream updates. The preservation rules are in [ADR-0002](adr/0002-git-branching-and-baseline.md).

The DAGonWeb baseline uses the configuration declared by the repository: DAGonWeb `efcf77b` with DAGonStar `f62ceea`. It is specified as the reference environment `dagonweb-baseline-efcf77b`, installed on 5 December 2026 from the fork's unchanged requirements plus the Fabric3 pin, and smoke-validated at import and signature level ([manifest](../environments/dagonweb-baseline-efcf77b/manifest.json)); its functional validation is pending. The integrated environment `dagonweb-integrated-c5ae84a`, with DAGonStar `c5ae84a`, is separate, and its compatibility with DAGonWeb must be verified, not assumed. It was installed and smoke-validated at import and signature level on 5 December 2026 ([manifest](../environments/dagonweb-integrated-c5ae84a/manifest.json)); this is not functional compatibility. Specifications, constraints and provenance manifests are in [environments/](../environments/README.md); manifests are recorded only from real installation evidence.

For the chosen baseline, record repository, SHA, parameters, environment, limitations and results. A baseline for adaptation during execution, if any, belongs to objective 2.
