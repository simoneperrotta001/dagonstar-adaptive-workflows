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

## Claude Code capabilities

The installed and running version is 2.1.336 (`claude --version` on the running native binary, Step 22). The rows in this section were verified in Step 20 on 2.1.335 and updated where Step 22 observed otherwise; version-specific findings for 2.1.336 are in the Step 22 section. Sources: **B** = strings in the installed binary, **D** = official documentation, **O** = observed in this workspace. B and D are documented or inferred capabilities; only O is verified behaviour.

| Capability | Finding | Source |
|---|---|---|
| Project subagents | `.claude/agents/*.md`, read when a session starts. There is no in-session reload, and the `/agents` command is marked removed. A session already running reported the new agents as "not found". In a new session on 4 December 2026, all five agents were listed among the available agent types. An edit made during that session, removing Bash from `reviewer`, was not reflected in the listing, so it takes effect only at the next session start | B, O |
| Subagent fields | `name`, `description`, `prompt`, `tools`, `disallowedTools`, `model`, `effort`, `permissionMode`, `mcpServers`, `hooks`, `maxTurns`, `autoCompactWindow`, `skills`, `initialPrompt`, `memory`, `background`, `omitClaudeMd`, `isolation` | B |
| Models | Aliases `opus`, `sonnet`, `haiku`, `fable` or `inherit`. Opus is confirmed in use on this Pro account. In the smoke test, `architect` (alias `opus`) reported running as `claude-opus-5-5`. That is the agent's own report, not an independent measurement. Sonnet (`implementer`, `research-analyst`) and Haiku (`test-runner`) have not been observed in a subagent | D, O |
| Tool restriction | The `tools` allowlist is enforced by the runtime. Without the Agent tool, a subagent cannot delegate further. Command-level and path-level limits come from the Step 21 permission rules and guard hook, which also apply to subagent tool calls. Since Step 22 the agent listing shows `reviewer` with Read, Grep and Glob only | D, O |
| Permission inheritance | Without `permissionMode`, subagents run under the session's mode (Manual), so writes and shell commands still require user approval | D |
| Instructions | `CLAUDE.md` supports `@` imports. The default AGENTS.md mode is `claude-md-or-agents-md`: AGENTS.md is loaded only when the project has no CLAUDE.md. Before Step 20 the root AGENTS.md was loaded natively. Now it is loaded through `@AGENTS.md`. On 4 December 2026 a new session received both CLAUDE.md and the imported AGENTS.md in its context. Automatic loading of the forks' nested AGENTS.md is not guaranteed, so it is read explicitly | B, D, O |
| Subagent context | Subagents receive CLAUDE.md unless `omitClaudeMd` is set. Confirmed by the `architect` smoke test: it quoted a CLAUDE.md rule and applied the AGENTS.md rules. It also received the user's local auto-memory | B, O |
| Native worktrees | Documented and inferred from binary strings, not verified empirically: `isolation: worktree`, `EnterWorktree` and `--worktree` create a worktree of the Git root of the session's start path, under `.claude/worktrees/`, on a new branch. With `worktree.baseRef` set to `fresh` (default) the base is `origin/<default-branch>`, which the runtime fetches from `origin` first. The approved empirical test was stopped before execution ([ADR-0003](adr/0003-git-worktrees.md)), so none of this is observed. From the workspace root this targets the coordination repository. A per-agent `cwd` override exists in the binary but is not exposed by this session's Agent tool, and it is incompatible with worktree isolation | B, D |

## Claude Code configuration (Step 21)

Sources as above, plus **T** = tested with synthetic inputs and temporary fixtures.

| Element | Finding | Source |
|---|---|---|
| Settings scope | `.claude/settings.json` (versioned) and `.claude/settings.local.json` (ignored) apply to sessions started at the workspace root, including their tool calls in the nested forks and in `worktrees/`. A session started inside a fork loads none of them, so sessions start at the root. Arrays merge across user, project and local settings, and `deny` takes precedence over `ask`, which takes precedence over `allow` | D |
| Permission model | Manual mode (`defaultMode: default`); bypass and auto modes disabled. `allow` covers read-only Git inspection, `ls`, `wc`, `sha256sum` and the guard tests. `ask` pins commits, pushes, merges, network commands, installations, branch, tag and worktree creation, `rm` and web tools, so a later broad allow cannot silence them. `deny` covers `sudo`, global Git configuration, force pushes, pushes to upstream, `reset --hard`, `clean`, `filter-branch`, credential files and global configuration files. Everything else prompts. The wildcards in the `allow` rules can also match options that write files or run programs, such as `--output`, output redirection, `git -c` or `--ext-diff` driven by `GIT_EXTERNAL_DIFF`. The guard forces a prompt for each of these, so the rules were kept unchanged | D, T |
| Local confidential entries | Paths of confidential archives and of the previous thesis repositories, local service names and confidential strings are kept in ignored local files (`.claude/settings.local.json`, `.claude/hooks/guard.local.json`, mode 600) and are never versioned. If `guard.local.json` is missing, the guard keeps all built-in checks, including the credential paths `~/.ssh`, `~/.gnupg`, `~/.config/gh` and `~/.claude/.credentials.json`, and forces a prompt on every commit and push because its scan lacks the local entries. If the file is unreadable, is not valid JSON, has the wrong structure or contains an invalid pattern, the guard denies every tool call except a prompted repair of that file. Its messages never quote the file's content. The guard denies staged or outgoing files named `*.local.*` or `.env*`, and files under `exports/` of the coordination repository (Step 23), and asks before reading either local file | T, O |
| Guard hook | `.claude/hooks/guard.py`, a `PreToolUse` hook for Bash and the file tools, standard library only, `onFailure: block`. It never allows: it returns no decision, `ask` or `deny`. It tokenizes shell commands into segments, follows `cd`, `git -C`, wrappers and `sh -c`, and resolves Git repositories and branches. It denies privilege escalation, system service and GPU configuration changes, global Git configuration, pushes to upstream (dry runs included), force and deleting pushes, destructive Git operations, commits, merges and edits on a fork's `main`, recursive deletion outside the project, protected local paths and patterns, and malformed input. Before `git commit` it scans the staged changes and the `-m` message, and requires a noreply `user.email`. The scans look for credentials, non-noreply e-mail addresses, absolute home paths and local confidential strings. It forces a prompt for network, installation, process-signalling, branch-creation and discard operations, output redirection to files, `git -c`/`--config-env`, environment variables that change program behaviour (`GIT_*`, `LD_*`, pagers, editors) and unparsable commands. All checks run before a decision, so a deny always prevails over an ask | B, D, T, O |
| Push validation | The guard resolves what a `git push` would send instead of scanning `HEAD`. The remote comes from the command, `--repo`, `branch.<b>.pushRemote`, `remote.pushDefault`, `branch.<b>.remote` or `origin`. Its push and fetch URLs come from `git remote get-url`, which applies `insteadOf` rewriting, and from the raw configuration. Any upstream name or DagOnStar URL is denied, and so are mirror remotes. Each refspec source, or the current branch without refspecs, is resolved to a commit. The guard scans the commits not on any remote-tracking branch, together with their messages, authors, committers and file names, and the message and tagger of annotated tags. It asks when the target or the references cannot be resolved reliably: unknown remotes, explicit URLs or paths, URL rewriting rules, configured `remote.<r>.push`, `push.default` `matching` or `nothing`, detached `HEAD`, wildcard or unresolvable refspecs, `--all`, `--tags`, `--follow-tags` and `push.followTags`. Every push still asks. Verified only with synthetic hook inputs on temporary repositories; no push was executed | T |
| Tamper protection | Edits and shell commands that may change `.claude/settings.json`, `.claude/settings.local.json` or `.claude/hooks/` force a prompt; read-only inspection and the exact guard test command do not. Changes to the user-level `~/.claude/settings*.json` and `~/.claude.json` are denied. Detection relies on file-tool paths, command tokens resolved against the tracked working directory and textual matches of these names | T |
| Guard limits | A guard rail, not a sandbox. It can be bypassed by variables and aliases, generated or encoded commands, scripts written and then executed, interpreters running inline code, unusual executables and symlinks created at run time. Git operations that rewrite the working tree without naming paths (for example `stash`, `apply` or a branch switch) can change the guarded files without a guard-specific prompt; they still follow the normal permission rules. A local or URL-rewritten push target is only prompted, not identified. Remote-tracking refs are trusted as already published, so a stale or forged remote-tracking ref narrows the scan. The scan is pattern-based and cannot recognise every confidential datum. It cannot distinguish synthetic test data either, so the guard tests assemble their fake leaks at run time. Command substitution and `eval` only force a prompt. GPU workloads and costly experiments cannot be recognised and rely on the Manual prompt. On 4 December 2026 the hook was observed blocking a command in the running session after the settings file was created. In Step 22 it also denied a `git stash drop` issued by the `test-runner` subagent (no stash existed) | T, O |
| Rules | Not introduced. CLAUDE.md is short and already holds the fork instructions; a path-scoped rule in `.claude/rules/` would duplicate it. Applicability to the nested forks and worktrees was not tested | B, D |
| Skills | `status-update` (`.claude/skills/status-update/`), user-invoked only (`disable-model-invocation`), applies the AGENTS.md documentation rules without duplicating them | D |
| Sandbox | Not enabled. `bwrap` is installed, but `socat` is missing and unprivileged user namespaces are restricted by AppArmor, so enabling it would require installation and system changes | O |
| Integrations | No GitHub CLI or additional MCP server. Git and SSH cover the current needs; no capability gap identified | O |

## Context, memory, models and usage (Step 22)

Sources as above; findings refer to version 2.1.336.

| Element | Finding | Source |
|---|---|---|
| Compaction | Automatic compaction (`autoCompactEnabled`) and manual `/compact [instructions]`. The summarizer follows a "Compact Instructions" section in the loaded instructions, now in CLAUDE.md. `precomputeCompactionEnabled` (background precomputation) exists; its default was not verified and it is not set. `/compact` was not run | B |
| Context and sessions | `/context` shows context occupancy, `/clear` starts an empty session while keeping the old one in `/resume`, `/rewind` restores checkpoints. Transcripts are kept 30 days by default (`cleanupPeriodDays`, unchanged) | B |
| Prompt caching | Applied automatically by the client and controllable only by disabling it (`DISABLE_PROMPT_CACHING`). Cache hits are not observable from the session | B |
| Usage | `/usage` (aliases `/cost`, `/stats`) shows session cost and plan usage; `/status` shows version, account and model. Pro limits and per-model consumption ratios are not published in the client and are not estimated here | B |
| Auto memory | Enabled by default (`autoMemoryEnabled`), project directory under `~/.claude/projects/`, loaded into the main session and subagents. Three small entries, all already covered by AGENTS.md and DECISIONS. Background consolidation (`autoDreamEnabled`) exists; its server-side default was not verified. No subagent `memory` field is used | B, O |
| Models and effort | Aliases `opus`, `sonnet`, `haiku`, `fable`, `opusplan` (Opus in plan mode, Sonnet otherwise) and `[1m]` variants; `/model` and `/effort` (levels `low` to `xhigh`, plus a maximum cap). Subagents without `effort` inherit the session's. In the Step 22 smoke test `test-runner` reported running as Haiku (self-report). `opusplan` is not adopted: the main session already coordinates and selects models per task | B, O |
| Commit attribution | `attribution.commit` and `attribution.pr` set to the empty string in `.claude/settings.json` hide Claude's commit trailer and PR text (`includeCoAuthoredBy` is deprecated). Project scope; effective for new sessions. Not yet verified on a commit | B |
| Local file permissions | Home directory `750` with a private group, `~/.claude` `700`, transcripts `600`, no extended ACLs. Some project, memory and file-history entries inside `~/.claude` are group-writable or world-readable (umask `0002`), but the `700` parent prevents other users from reaching them. No change made | O |

## Review exports (Step 23)

| Element | Finding | Source |
|---|---|---|
| Tool | `scripts/review_export.py`, standard library only, read-only on the repositories (`GIT_OPTIONAL_LOCKS=0`). Usage and examples in `--help`. Tests: `python3 -m unittest discover -s tests -v` | T |
| Accepted limits | Pattern-based scan, not a guarantee. Untracked copies of protected files are recognised only by content. Worktrees under `worktrees/` are not selectable yet. Checks and writes are not atomic against concurrent changes to the workspace | T |

## Constraints

The previous thesis repositories, the existing Python and Conda environments, drivers and toolkits must be preserved. The existing LLM services are excluded from use, query, modification and shutdown. The first phase will use deterministic examples and mocks. A second workstation or other authorized backends may be evaluated later. Reproducible environment specifications will go in `environments/`.
