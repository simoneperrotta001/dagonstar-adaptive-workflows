# Environment

Workspace on a shared workstation, accessed through VS Code Remote SSH.

## Resources

A read-only workstation audit of 2 December 2026 reports an RTX 4080 SUPER with 16 GB nominal VRAM shared with other processes, 12 logical CPUs, 46 GiB of RAM and 504 GiB of disk available at sampling time. Three PyTorch installations passed a minimal CUDA check. The system compiler is CUDA 12.0 and the driver reports support up to CUDA 13.2. On 3 December 2026, 36 GiB of RAM and 479 GiB of disk were available. All measurements are point-in-time.

The audit's "Decisioni da concordare" (decisions to agree on) concern the historical pipeline of the bachelor's thesis, which is not the master's thesis fork. They are out of the current scope. The audit remains unchanged.

## Tools

| Tool | Status verified on 3 December 2026 |
|---|---|
| Claude Code | Official VS Code extension, Claude Pro authentication. CLI not on `PATH` |
| Git | 2.43.0. GitHub SSH authentication working. Identity configured only locally in each repository: global email in the private repository, GitHub noreply address in the public forks |
| Python | System `python3` 3.12. Thesis environments will use `venv` inside the repositories |
| Docker | Present. Usage permissions not verified |
| Node.js | Absent. The DAGonWeb CI JavaScript check cannot run locally |
| GitHub CLI, `uv` | Not installed, by decision |

Claude account privacy (Step 15): "Location metadata" and "Help improve our AI models" are disabled.

## Constraints

The previous thesis repositories, the existing Python and Conda environments, drivers and toolkits must be preserved. The existing LLM services are excluded from use, query, modification and shutdown. The first phase will use deterministic examples and mocks. A second workstation or other authorized backends may be evaluated later. Reproducible environment specifications will go in `environments/`.
