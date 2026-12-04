# Environment

Workspace on a shared workstation, accessed through VS Code Remote SSH.

## Resources

A read-only workstation audit of 2 December 2026, kept outside version control, reports an RTX 4080 SUPER with 16 GB nominal VRAM shared with other processes, 12 logical CPUs, 46 GiB of RAM and 504 GiB of disk available at sampling time. Three PyTorch installations passed a minimal CUDA check. The system compiler is CUDA 12.0 and the driver reports support up to CUDA 13.2. On 3 December 2026, 36 GiB of RAM and 479 GiB of disk were available. All measurements are point-in-time.

The audit's "Decisioni da concordare" (decisions to agree on) concern the historical pipeline of the bachelor's thesis, which is not the master's thesis fork. They are out of the current scope. The audit remains unchanged.

## Tools

| Tool | Status verified on 3 December 2026 |
|---|---|
| Claude Code | Official VS Code extension, Claude Pro authentication. CLI not on `PATH` |
| Git | 2.43.0. GitHub SSH authentication working. Identity configured only locally in each repository, with the GitHub noreply address in all three (in the coordination repository since 4 December 2026) |
| Python | System `python3` 3.12. Thesis environments will use `venv` inside the repositories |
| Docker | Present. Usage permissions not verified |
| Node.js | Absent. The DAGonWeb CI JavaScript check cannot run locally |
| GitHub CLI, `uv` | Not installed, by decision |

Claude account privacy (Step 15): "Location metadata" and "Help improve our AI models" are disabled.

## Claude Code capabilities (Step 20)

The session runs extension 2.1.335. Version 2.1.336 is also installed but was not active on 4 December 2026. Sources: **B** = strings in the installed 2.1.335 binary, **D** = official documentation, **O** = observed in this workspace.

| Capability | Finding | Source |
|---|---|---|
| Project subagents | `.claude/agents/*.md`, read when a session starts. There is no in-session reload, and the `/agents` command is marked removed. A session already running reported the new agents as "not found". In a new session on 4 December 2026, all five agents were listed among the available agent types. An edit made during that session, removing Bash from `reviewer`, was not reflected in the listing, so it takes effect only at the next session start | B, O |
| Subagent fields | `name`, `description`, `prompt`, `tools`, `disallowedTools`, `model`, `effort`, `permissionMode`, `mcpServers`, `hooks`, `maxTurns`, `autoCompactWindow`, `skills`, `initialPrompt`, `memory`, `background`, `omitClaudeMd`, `isolation` | B |
| Models | Aliases `opus`, `sonnet`, `haiku`, `fable` or `inherit`. Opus is confirmed in use on this Pro account. In the smoke test, `architect` (alias `opus`) reported running as `claude-opus-5-5`. That is the agent's own report, not an independent measurement. Sonnet (`implementer`, `research-analyst`) and Haiku (`test-runner`) have not been observed in a subagent | D, O |
| Tool restriction | The `tools` allowlist is enforced by the runtime. Without the Agent tool, a subagent cannot delegate further. Command-level and path-level limits for Bash, Edit and Write are not enforced until the permission rules of Step 21 | D |
| Permission inheritance | Without `permissionMode`, subagents run under the session's mode (Manual), so writes and shell commands still require user approval | D |
| Instructions | `CLAUDE.md` supports `@` imports. The default AGENTS.md mode is `claude-md-or-agents-md`: AGENTS.md is loaded only when the project has no CLAUDE.md. Before Step 20 the root AGENTS.md was loaded natively. Now it is loaded through `@AGENTS.md`. On 4 December 2026 a new session received both CLAUDE.md and the imported AGENTS.md in its context. Automatic loading of the forks' nested AGENTS.md is not guaranteed, so it is read explicitly | B, D, O |
| Subagent context | Subagents receive CLAUDE.md unless `omitClaudeMd` is set. Confirmed by the `architect` smoke test: it quoted a CLAUDE.md rule and applied the AGENTS.md rules. It also received the user's local auto-memory | B, O |
| Native worktrees | `isolation: worktree`, `EnterWorktree` and `--worktree` create a worktree of the Git root of the session's start path, under `.claude/worktrees/`, on a new branch. With `worktree.baseRef` set to `fresh` (default) the base is `origin/<default-branch>`, which the runtime fetches from `origin` first. Repository selection has not been tested empirically (ADR-0003). From the workspace root this targets the coordination repository. A per-agent `cwd` override exists in the binary but is not exposed by this session's Agent tool, and it is incompatible with worktree isolation | B, D |

## Constraints

The previous thesis repositories, the existing Python and Conda environments, drivers and toolkits must be preserved. The existing LLM services are excluded from use, query, modification and shutdown. The first phase will use deterministic examples and mocks. A second workstation or other authorized backends may be evaluated later. Reproducible environment specifications will go in `environments/`.
