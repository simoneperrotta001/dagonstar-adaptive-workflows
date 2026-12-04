#!/usr/bin/env python3
"""PreToolUse guard for the DAGonStar adaptive-workflows workspace.

Deterministic, standard-library-only checks that complement the permission
rules in .claude/settings.json. The hook never allows anything: it either
returns no decision (the normal permission flow applies), "ask" (forces a
prompt) or "deny". Every check runs before a decision is returned, so a
deny always takes precedence over an ask.

Checks:
- privilege escalation, system services, global Git configuration;
- pushes to upstream, force pushes, remote ref deletion, destructive Git;
- commits, merges and edits on the `main` branch of a fork (a repository
  whose `upstream` remote points to the DagOnStar organization);
- confidentiality scan of staged changes and commit messages before
  `git commit`, and of the commits and annotated tags that a `git push`
  would send, resolved from its actual refspecs; unresolvable pushes ask;
- local-only files (`*.local.*`, `.env*`) in staged or outgoing changes, and
  generated review exports (`exports/`) of the coordination repository;
- changes to the guard, its configuration and the project settings (ask),
  and to the user-level Claude Code settings (deny);
- network, installation, process-signalling, output redirection, `git -c`
  and branch/worktree creation commands, which are forced to prompt;
- protected local paths and command patterns listed in the untracked
  `guard.local.json` next to this file, plus built-in credential paths.
  A missing file keeps every built-in check and makes commits and pushes
  prompt; an unreadable or invalid file blocks every tool call.

Limitations: this is a guard rail, not a sandbox. Shell indirection
(variables, aliases, eval of generated strings, encoded payloads, scripts
written and then executed), unusual executables and symlinks created at run
time can bypass it. See docs/ENVIRONMENT.md.
"""
import json
import os
import re
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
CLAUDE_DIR = os.path.dirname(HERE)
HOME = os.path.realpath(os.path.expanduser("~"))
LOCAL_CONFIG = os.path.realpath(os.environ.get("GUARD_LOCAL_CONFIG") or os.path.join(HERE, "guard.local.json"))
LOCAL_FILES = {LOCAL_CONFIG, os.path.join(HERE, "guard.local.json"), os.path.join(CLAUDE_DIR, "settings.local.json")}
GUARD_ROOTS = [HERE, os.path.join(CLAUDE_DIR, "settings.json"), os.path.join(CLAUDE_DIR, "settings.local.json")]
USER_CONFIG = [os.path.join(HOME, ".claude", "settings.json"), os.path.join(HOME, ".claude", "settings.local.json"),
               os.path.join(HOME, ".claude.json")]
BUILTIN_PROTECTED = ["~/.ssh", "~/.gnupg", "~/.config/gh", "~/.claude/.credentials.json"]
CONFIG_KEYS = ("protected_paths", "denied_command_patterns", "confidential_strings")
UPSTREAM_ORG = re.compile(r"github\.com[:/]+dagonstar/", re.IGNORECASE)
NOREPLY = re.compile(r"@users\.noreply\.github\.com$", re.IGNORECASE)
SEPARATORS = {";", "&&", "||", "|", "&", "|&", "\n", "(", ")", "{", "}"}
WRAPPERS = {"env", "command", "builtin", "nice", "nohup", "time", "exec", "stdbuf", "ionice"}
SHELLS = {"sh", "bash", "dash", "zsh"}
WRITE_TOOLS = ("Edit", "Write", "NotebookEdit", "MultiEdit")
RISKY_ENV = re.compile(r"^(GIT_|LD_|PAGER=|LESS|BASH_ENV=|ENV=|PYTHON|PERL5|RUBY|NODE_OPTIONS=|EDITOR=|VISUAL=)")
TAMPER_TEXT = re.compile(r"\.claude/(settings(\.local)?\.json|hooks\b)|\bguard(\.local)?\.(py|json)\b|\btest_guard\.py\b")
LOCAL_TEXT = re.compile(r"\b(settings|guard)\.local\.json\b")
LOCAL_NAME = re.compile(r"(^|/)([^/]*\.local\.[^/]*|\.env(\.[^/]*)?)$")
METADATA_PROGS = {"ls", "stat", "wc", "sha256sum", "md5sum", "file", "du"}
READER_PROGS = METADATA_PROGS | {"cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "diff", "cmp"}
RECURSIVE_PROGS = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "tar", "zip", "cp", "rsync", "find", "scp"}
DESTRUCTIVE_PROGS = {"rm", "mv", "cp", "chmod", "chown", "chgrp", "ln", "find", "rsync", "tar", "unzip", "install",
                     "truncate", "shred", "tee", "sed", "perl", "dd", "touch", "rmdir"}
GIT_READERS = {"status", "diff", "log", "show", "blame", "grep", "rev-parse", "ls-files", "check-ignore"}
SECRET_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"BEGIN [A-Z ]*PRIVATE KEY",
        r"ghp_[A-Za-z0-9]{20,}",
        r"github_pat_[A-Za-z0-9_]{20,}",
        r"sk-ant-[A-Za-z0-9_-]{10,}",
        r"\bsk-[A-Za-z0-9]{20,}",
        r"AKIA[0-9A-Z]{16}",
        r"xox[bp]-[A-Za-z0-9-]{10,}",
        r"(password|passwd|api[_-]?key|secret|token)\s*[:=]\s*['\"]?[^\s'\"]{8,}",
    )
]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_EMAILS = re.compile(r"(@users\.noreply\.github\.com|@anthropic\.com|@example\.(com|org)|^git@github\.com)$",
                            re.IGNORECASE)
HOME_PATH = re.compile(r"/home/[A-Za-z0-9._-]+/")
MISSING_CONFIG = ("guard.local.json is missing, so the confidentiality scan lacks the local strings and paths; "
                  "review the outgoing content separately before approving.")

_PENDING = []


class Decision(Exception):
    def __init__(self, kind, reason):
        super().__init__(reason)
        self.kind = kind
        self.reason = reason


def deny(reason):
    raise Decision("deny", reason)


def ask(reason):
    """Record a prompt request; the checks continue so that a later deny wins."""
    _PENDING.append(reason)


def load_local_config():
    """Return (config, state) with state "ok", "missing" or "broken"."""
    try:
        with open(LOCAL_CONFIG, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}, "missing"
    except (OSError, ValueError):
        return {}, "broken"
    if not isinstance(data, dict):
        return {}, "broken"
    for key in CONFIG_KEYS:
        value = data.get(key, [])
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            return {}, "broken"
    try:
        for p in data.get("denied_command_patterns", []):
            re.compile(p)
    except re.error:
        return {}, "broken"
    return data, "ok"


def expand(path, cwd):
    path = os.path.expandvars(os.path.expanduser(path))
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    return os.path.realpath(path)


def inside(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


def git(args, cwd):
    try:
        res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=5,
                             env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.SubprocessError):
        return None
    return res.stdout.strip() if res.returncode == 0 else None


def repo_info(path):
    """Return (toplevel, branch, is_fork) for the repository containing path."""
    d = path if os.path.isdir(path) else os.path.dirname(path)
    while d and not os.path.isdir(d):
        d = os.path.dirname(d)
    if not d:
        return None, None, False
    top = git(["rev-parse", "--show-toplevel"], d)
    if not top:
        return None, None, False
    branch = git(["symbolic-ref", "--short", "-q", "HEAD"], top)
    upstream = git(["config", "--get", "remote.upstream.url"], top) or ""
    return top, branch, bool(UPSTREAM_ORG.search(upstream))


class Context:
    def __init__(self, cwd, config, state):
        self.cwd = cwd
        self.missing = state == "missing"
        self.broken = state == "broken"
        paths = BUILTIN_PROTECTED + config.get("protected_paths", [])
        self.protected = [expand(p, HOME) for p in paths]
        self.patterns = [re.compile(p, re.IGNORECASE) for p in config.get("denied_command_patterns", [])]
        self.confidential = list(config.get("confidential_strings", []))


# ----------------------------------------------------------------- file tools

def check_path(path, ctx, writing):
    if not isinstance(path, str) or not path:
        return
    real = expand(path, ctx.cwd)
    for root in ctx.protected:
        if inside(real, root):
            deny("Access to a protected local path is not allowed.")
    if writing and real in USER_CONFIG:
        deny("Changing the user-level Claude Code configuration is not allowed.")
    if writing:
        top, branch, is_fork = repo_info(real)
        if is_fork and branch == "main":
            deny(f"Editing files on the main branch of a fork ({os.path.basename(top)}) is not allowed. "
                 "Fork main mirrors upstream; work on a dedicated branch or worktree.")
    if not writing and real in LOCAL_FILES:
        ask("Reading the confidential local configuration may expose its values.")
    if writing and any(inside(real, r) for r in GUARD_ROOTS):
        ask("Changing the guard, its configuration or the project settings requires explicit approval.")


def check_file_tool(name, tool_input, ctx):
    writing = name in WRITE_TOOLS
    for key in ("file_path", "notebook_path", "path"):
        check_path(tool_input.get(key), ctx, writing)


# ------------------------------------------------------------------ shell

def split_segments(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()<>{}\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    segment = []
    for tok in lexer:
        if tok in SEPARATORS or set(tok) <= set(";&|()\n{}"):
            if segment:
                yield segment
            segment = []
        else:
            segment.append(tok)
    if segment:
        yield segment


def strip_prefix(tokens):
    """Drop env assignments, redirections and wrapper commands."""
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            if RISKY_ENV.match(tok):
                ask("Environment variables that change program behaviour require explicit approval.")
            i += 1
        elif tok in ("<", ">", ">>", "2>", "&>") or re.match(r"^\d*[<>]", tok):
            i += 2 if tok in ("<", ">", ">>", "2>", "&>") else 1
        elif os.path.basename(tok) in WRAPPERS:
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        elif os.path.basename(tok) == "timeout":
            i += 1
            while i < len(tokens) and (tokens[i].startswith("-") or re.match(r"^\d", tokens[i])):
                i += 1
        else:
            break
    return tokens[i:]


def check_redirections(raw):
    for i, tok in enumerate(raw):
        if ">" not in tok or not re.fullmatch(r"\d*[<>&|]+", tok):
            continue
        target = raw[i + 1] if i + 1 < len(raw) else ""
        if target == "/dev/null" or (tok.endswith("&") and re.fullmatch(r"\d+-?|-", target)):
            continue
        ask("Redirecting output to a file requires explicit approval.")


def check_tamper(prog, args, raw, cwd):
    """Writes to the guard or settings ask; writes to user-level configuration are denied."""
    sub = parse_git(args, cwd)[0] if prog == "git" else None
    find_readonly = prog == "find" and not any(a in ("-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint",
                                                     "-fprintf", "-fls") for a in args)
    metadata = prog in METADATA_PROGS or find_readonly or sub in ("status", "ls-files", "check-ignore")
    reader = metadata or prog in READER_PROGS or sub in GIT_READERS or \
        (prog.startswith("python") and args[:3] == ["-m", "unittest", "discover"])
    text = " ".join(raw)
    local = bool(LOCAL_TEXT.search(text))
    guard = bool(TAMPER_TEXT.search(text))
    user = False
    for tok in raw:
        if not tok or tok.startswith("-") or tok in SEPARATORS:
            continue
        real = expand(tok, cwd)
        local = local or real in LOCAL_FILES or \
            (prog in RECURSIVE_PROGS and not find_readonly and any(inside(f, real) for f in LOCAL_FILES))
        user = user or real in USER_CONFIG
        guard = guard or any(inside(real, r) for r in GUARD_ROOTS) or \
            (prog in DESTRUCTIVE_PROGS and not find_readonly and any(inside(r, real) for r in GUARD_ROOTS + USER_CONFIG))
    if user and not reader:
        deny("Changing the user-level Claude Code configuration is not allowed.")
    if local and not metadata:
        ask("The command may read or change the confidential local configuration.")
    if guard and not reader:
        ask("The command may change the guard, its configuration or the project settings.")


def check_command(command, ctx, depth=0):
    if depth > 3:
        ask("Deeply nested shell invocation cannot be analysed.")
        return
    for pattern in ctx.patterns:
        if pattern.search(command):
            deny("The command matches a locally protected pattern.")
    for root in ctx.protected:
        variants = {root, root.replace(HOME, "~", 1), root.replace(HOME, "$HOME", 1)}
        if any(re.search(re.escape(v) + r"(?![\w.-])", command) for v in variants):
            deny("The command references a protected local path.")
    if re.search(r"\$\(|`|<\(|>\(", command):
        ask("Command or process substitution cannot be analysed reliably.")
    try:
        segments = list(split_segments(command))
    except ValueError:
        ask("The command could not be parsed.")
        return
    cwd = ctx.cwd
    for raw in segments:
        for tok in raw:
            if "/" in tok or tok.startswith("~"):
                real = expand(tok, cwd)
                if any(inside(real, r) for r in ctx.protected):
                    deny("The command references a protected local path.")
        check_redirections(raw)
        tokens = strip_prefix(raw)
        if not tokens:
            check_tamper("", [], raw, cwd)
            continue
        prog = os.path.basename(tokens[0])
        args = tokens[1:]
        if prog == "cd":
            cwd = expand(args[0], cwd) if args else HOME
            continue
        check_tamper(prog, args, raw, cwd)
        if prog in SHELLS and "-c" in args:
            idx = args.index("-c")
            if idx + 1 < len(args):
                check_command(args[idx + 1], ctx, depth + 1)
            continue
        if prog == "eval":
            ask("eval cannot be analysed reliably.")
            continue
        check_program(prog, args, cwd, ctx)


def check_program(prog, args, cwd, ctx):
    if prog in ("sudo", "su", "doas", "pkexec", "run0"):
        deny("Privilege escalation is not allowed.")
    if prog in ("systemctl", "service", "shutdown", "reboot", "halt", "poweroff", "mount", "umount",
                "apt", "apt-get", "dpkg", "snap", "update-alternatives", "modprobe"):
        deny("System configuration and services are outside the project scope.")
    if prog == "nvidia-smi" and any(a.startswith(("-r", "--gpu-reset", "-pm", "-pl", "-c", "-e", "-ac", "-rac", "--persistence",
                                                  "--power-limit", "--compute-mode", "--ecc"))
                                    for a in args):
        deny("Changing GPU configuration is not allowed.")
    if prog in ("kill", "pkill", "killall", "skill"):
        ask("Signalling processes requires explicit approval.")
    if prog in ("curl", "wget", "ssh", "scp", "sftp", "rsync", "nc", "ncat", "telnet", "ftp"):
        ask("Network operations require explicit approval.")
    if prog in ("pip", "pip3", "uv", "npm", "npx", "pnpm", "yarn", "conda", "mamba", "micromamba"):
        ask("Dependency and environment changes require explicit approval.")
    if prog.startswith("python") and len(args) >= 2 and args[0] == "-m" and args[1] in ("pip", "venv", "ensurepip"):
        ask("Dependency and environment changes require explicit approval.")
    if prog == "rm" and any(a.startswith("-") and ("r" in a.lower() or a == "--recursive") for a in args):
        project = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR", ctx.cwd))
        for a in args:
            if a.startswith("-"):
                continue
            real = expand(a, cwd)
            if real in ("/", HOME, project) or not inside(real, project):
                deny("Recursive deletion outside the project, or of the project itself, is not allowed.")
    if prog == "git":
        check_git(args, cwd, ctx)


# -------------------------------------------------------------------- git

def parse_git(args, cwd):
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-C" and i + 1 < len(args):
            cwd = expand(args[i + 1], cwd)
            i += 2
        elif a in ("-c", "--config-env", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(args):
            if a in ("-c", "--config-env"):
                ask("git -c can run configured programs and requires explicit approval.")
            elif a in ("--git-dir", "--work-tree"):
                ask("git with --git-dir or --work-tree cannot be verified.")
            i += 2
        elif a.startswith(("--config-env=", "--exec-path")):
            ask("git -c can run configured programs and requires explicit approval.")
            i += 1
        elif a.startswith(("--git-dir=", "--work-tree=")):
            ask("git with --git-dir or --work-tree cannot be verified.")
            i += 1
        elif a.startswith("-"):
            i += 1
        else:
            return a, args[i + 1:], cwd
    return None, [], cwd


def check_git(args, cwd, ctx):
    sub, rest, cwd = parse_git(args, cwd)
    if sub is None:
        return
    flags = set(rest)
    top, branch, is_fork = repo_info(cwd)
    name = os.path.basename(top) if top else "unknown"
    if any(r.startswith("--output") for r in rest):
        ask("git --output writes files and requires explicit approval.")

    if sub == "config":
        if flags & {"--global", "--system"} or any(f.startswith("--file") or f == "-f" for f in rest):
            deny("Global, system or external Git configuration changes are not allowed.")
        return
    if sub in ("filter-branch", "filter-repo", "replace"):
        deny("History rewriting requires a separately approved procedure.")
    if sub == "reset" and ("--hard" in flags or "--merge" in flags or "--keep" in flags):
        deny("git reset --hard/--merge/--keep is not allowed.")
    if sub == "clean":
        deny("git clean is not allowed.")
    if sub == "branch" and (flags & {"-D", "-M", "-C", "-f", "--force"}):
        deny("Forced branch deletion, renaming or moving is not allowed.")
    if sub == "branch" and (flags & {"-d", "--delete", "-m", "--move", "-c", "--copy"}):
        ask("Deleting, renaming or copying branches requires explicit approval.")
    if sub == "update-ref" and "-d" in flags:
        deny("Deleting references is not allowed.")
    if sub == "reflog" and rest and rest[0] in ("expire", "delete"):
        deny("Expiring the reflog is not allowed.")
    if sub in ("gc", "prune") and (sub == "prune" or any(f.startswith("--prune") for f in rest)):
        deny("Pruning objects is not allowed.")
    if sub == "stash" and rest and rest[0] in ("drop", "clear"):
        deny("Dropping stashes is not allowed.")
    if sub == "worktree" and rest and rest[0] in ("remove", "prune") and (flags & {"-f", "--force"} or rest[0] == "prune"):
        deny("Forced worktree removal and pruning are not allowed.")
    if sub == "push":
        check_push(rest, cwd, top, branch, is_fork, ctx)
        return
    if sub in ("commit", "merge", "rebase", "cherry-pick", "revert", "am", "pull", "reset") and is_fork and branch == "main":
        if sub == "merge" and "--ff-only" in flags and "upstream/main" in rest:
            ask("Fast-forwarding a fork's main to upstream/main requires explicit approval.")
            return
        deny(f"Fork main ({name}) mirrors upstream and receives no own changes. Use a dedicated branch.")
    if sub == "commit":
        scan_commit_message(rest, ctx)
        scan_staged(top or cwd, ctx)
        if ctx.missing:
            ask(MISSING_CONFIG)
        return
    if sub in ("fetch", "pull", "clone", "ls-remote", "submodule"):
        ask("Network Git operations require explicit approval.")
    if sub == "remote" and rest and rest[0] in ("add", "remove", "rm", "rename", "set-url", "set-head",
                                                 "set-branches", "prune", "update", "show"):
        ask("Remote changes and remote queries require explicit approval.")
    if sub == "worktree" and rest and rest[0] == "add":
        ask("Creating worktrees requires explicit approval.")
    if (sub == "branch" and rest and not any(f.startswith("-") for f in rest)) or \
            (sub in ("checkout", "switch") and flags & {"-b", "-B", "-c", "-C", "--orphan"}):
        ask("Creating branches requires explicit approval.")
    if (sub == "checkout" and ("--" in flags or "-f" in flags or "." in flags)) or \
            (sub == "restore" and "--staged" not in flags):
        ask("Discarding working-tree changes requires explicit approval.")


def resolve_remote(remote, top, branch):
    """Return (name_or_url, urls, configured) for the push target."""
    if remote is None:
        remote = (branch and git(["config", "--get", f"branch.{branch}.pushRemote"], top)) or \
            git(["config", "--get", "remote.pushDefault"], top) or \
            (branch and git(["config", "--get", f"branch.{branch}.remote"], top)) or "origin"
    names = (git(["remote"], top) or "").split()
    if remote not in names:
        return remote, [remote], False
    urls = []
    for args in (["remote", "get-url", "--push", "--all", remote], ["remote", "get-url", "--all", remote],
                 ["config", "--get-all", f"remote.{remote}.url"], ["config", "--get-all", f"remote.{remote}.pushurl"]):
        urls += (git(args, top) or "").splitlines()
    return remote, urls, True


def check_push(rest, cwd, top, branch, is_fork, ctx):
    if not top:
        ask("A push outside a Git repository cannot be verified.")
        return
    positional, opts, repo_opt = [], [], None
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == "--":
            positional += rest[i + 1:]
            break
        if a.startswith("--repo="):
            repo_opt = a.split("=", 1)[1]
        elif a == "--repo" and i + 1 < len(rest):
            repo_opt = rest[i + 1]
            i += 1
        elif a in ("-o", "--push-option") and i + 1 < len(rest):
            i += 1
        elif a.startswith(("--receive-pack", "--exec")):
            ask("Custom receive-pack programs require explicit approval.")
            if a in ("--receive-pack", "--exec"):
                i += 1
        elif a.startswith("--"):
            opts.append(a.split("=", 1)[0])
        elif a.startswith("-") and len(a) > 1:
            opts += ["-" + c for c in a[1:]]
        else:
            positional.append(a)
        i += 1
    if any(o in ("-f", "-d", "--delete", "--prune") or o.startswith(("--force", "--mirror")) for o in opts):
        deny("Force pushes, mirror pushes and remote deletions are not allowed.")
    if any(o in ("--all", "--branches", "--tags", "--follow-tags") for o in opts) or \
            (git(["config", "--get", "push.followTags"], top) or "").lower() == "true":
        ask("Pushing all branches or tags is not fully scanned; review the outgoing references separately.")

    remote = positional.pop(0) if positional else repo_opt
    refspecs = positional
    if remote is None and not branch and not refspecs:
        ask("The push target cannot be determined from a detached HEAD.")
    remote, urls, configured = resolve_remote(remote, top, branch)
    if remote == "upstream" or any(UPSTREAM_ORG.search(u) for u in urls):
        deny("Pushing to upstream is not allowed, including dry runs.")
    if configured:
        if (git(["config", "--get", f"remote.{remote}.mirror"], top) or "").lower() == "true":
            deny("Pushing to a mirror remote is not allowed.")
        if not refspecs and git(["config", "--get-all", f"remote.{remote}.push"], top):
            ask("The remote has configured push refspecs; review the outgoing references separately.")
    elif re.fullmatch(r"[A-Za-z0-9._-]+", remote):
        ask("The push remote is not configured and cannot be verified.")
    else:
        ask("Pushing to an explicit URL or path requires explicit approval.")
    if git(["config", "--get-regexp", r"^url\..*\.(insteadof|pushinsteadof)$"], top):
        ask("URL rewriting rules are configured; verify the actual push target.")

    sources, dests = [], []
    if not refspecs:
        mode = (git(["config", "--get", "push.default"], top) or "simple").lower()
        if mode in ("matching", "nothing"):
            ask(f"push.default={mode}: the outgoing references cannot be determined.")
        elif branch:
            sources.append("HEAD")
            dests += [branch, git(["config", "--get", f"branch.{branch}.merge"], top) or ""]
    for spec in refspecs:
        if spec.startswith(("+", ":", "^")):
            deny("Forced or deleting refspecs are not allowed.")
        if "*" in spec:
            ask("Wildcard refspecs cannot be resolved; review the outgoing references separately.")
            continue
        src, _, dst = spec.partition(":")
        sources.append(src)
        dests.append(dst or (branch or "" if src == "HEAD" else src))
    targets = {d[len("refs/heads/"):] if d.startswith("refs/heads/") else d for d in dests}
    if is_fork and "main" in targets:
        ask("Pushing a fork's main requires explicit approval.")

    commits = []
    for src in sources:
        sha = git(["rev-parse", "--verify", "-q", "--end-of-options", f"{src}^{{commit}}"], top)
        if not sha:
            ask("A push source could not be resolved; review the outgoing references separately.")
            continue
        commits.append(sha)
        if git(["cat-file", "-t", sha if src == "HEAD" else src], top) == "tag":
            scan_tag(top, src, ctx)
    scan_revisions(top, commits, ctx)
    if ctx.missing:
        ask(MISSING_CONFIG)
    ask("Pushes require explicit approval.")


# ------------------------------------------------------- confidentiality

def findings(lines, ctx):
    found = set()
    for line in lines:
        for pat in SECRET_PATTERNS:
            if pat.search(line):
                found.add("possible credential")
        for email in EMAIL.findall(line):
            if not ALLOWED_EMAILS.search(email):
                found.add("e-mail address")
        if HOME_PATH.search(line):
            found.add("absolute home path")
        for s in ctx.confidential:
            if s.lower() in line.lower():
                found.add("locally confidential string")
    return found


def added_lines(diff):
    return [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]


def check_names(output, what, repo):
    names = [n.strip() for n in re.split(r"[\0\n]", output or "") if n.strip()]
    if any(LOCAL_NAME.search(n) for n in names):
        deny(f"Local-only files (*.local.*, .env*) are included in {what}.")
    project = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(CLAUDE_DIR))
    top = git(["rev-parse", "--show-toplevel"], repo)
    if top and os.path.realpath(top.strip()) == project and any(n.startswith("exports/") for n in names):
        deny(f"Generated review exports (exports/) are included in {what}.")


def scan_commit_message(rest, ctx):
    messages = [rest[i + 1] for i, a in enumerate(rest[:-1]) if a in ("-m", "--message")]
    messages += [a.split("=", 1)[1] for a in rest if a.startswith("--message=")]
    found = findings("\n".join(messages).splitlines(), ctx)
    if found:
        deny("Confidentiality check failed on the commit message: " + ", ".join(sorted(found)) + ".")


def scan_staged(repo, ctx):
    email = git(["config", "user.email"], repo) or ""
    if not NOREPLY.search(email):
        deny("The repository user.email is not a GitHub noreply address.")
    names = git(["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMRT"], repo)
    diff = git(["diff", "--cached", "--no-color", "-U0", "--no-ext-diff"], repo)
    if names is None or diff is None:
        ask("Staged changes could not be inspected.")
        return
    check_names(names, "the staged changes", repo)
    found = findings(added_lines(diff), ctx)
    if found:
        deny("Confidentiality check failed on staged changes: " + ", ".join(sorted(found)) + ".")


def scan_revisions(repo, commits, ctx):
    if not commits:
        return
    revs = [*commits, "--not", "--remotes"]
    log = git(["log", "--no-color", "-p", "-U0", "--no-ext-diff", "--format=AUTHOR %ae%nCOMMITTER %ce", *revs], repo)
    messages = git(["log", "--no-color", "--format=%B", *revs], repo)
    names = git(["log", "--no-color", "--format=", "--name-only", "-z", "--diff-filter=ACMRT", *revs], repo)
    if log is None or messages is None or names is None:
        ask("Outgoing commits could not be inspected.")
        return
    for line in log.splitlines():
        if line.startswith(("AUTHOR ", "COMMITTER ")) and not NOREPLY.search(line.split(" ", 1)[1]):
            deny("An outgoing commit has a non-noreply author or committer e-mail.")
    check_names(names, "the outgoing commits", repo)
    found = findings(added_lines(log) + messages.splitlines(), ctx)
    if found:
        deny("Confidentiality check failed on outgoing commits: " + ", ".join(sorted(found)) + ".")


def scan_tag(repo, ref, ctx):
    body = git(["cat-file", "tag", ref], repo)
    if body is None:
        ask("An annotated tag could not be inspected.")
        return
    header, _, message = body.partition("\n\n")
    for line in header.splitlines():
        if line.startswith("tagger "):
            m = re.search(r"<([^>]*)>", line)
            if not m or not NOREPLY.search(m.group(1)):
                deny("An outgoing annotated tag has a non-noreply tagger e-mail.")
    found = findings(message.splitlines(), ctx)
    if found:
        deny("Confidentiality check failed on an outgoing tag message: " + ", ".join(sorted(found)) + ".")


# ------------------------------------------------------------------- main

def decide(payload):
    _PENDING.clear()
    if not isinstance(payload, dict):
        deny("Malformed hook input.")
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool, str) or not isinstance(tool_input, dict):
        deny("Malformed hook input.")
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else os.getcwd()
    ctx = Context(os.path.realpath(cwd), *load_local_config())
    if ctx.broken:
        targets = [tool_input.get(k) for k in ("file_path", "notebook_path")]
        if tool in WRITE_TOOLS + ("Read",) and any(isinstance(t, str) and expand(t, ctx.cwd) == LOCAL_CONFIG
                                                   for t in targets):
            ask("The local guard configuration is invalid; only its repair can be approved.")
        else:
            deny("The local guard configuration is unreadable or invalid; tool use is blocked until it is repaired.")
    elif tool == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str):
            deny("Malformed Bash input.")
        check_command(command, ctx)
    elif tool in WRITE_TOOLS + ("Read", "Grep", "Glob"):
        check_file_tool(tool, tool_input, ctx)
    if _PENDING:
        raise Decision("ask", " ".join(dict.fromkeys(_PENDING)))


def emit(kind, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": kind,
                                             "permissionDecisionReason": f"[guard] {reason}"}}))


def main():
    try:
        payload = json.loads(sys.stdin.read() or "null")
    except ValueError:
        print("[guard] Malformed hook input.", file=sys.stderr)
        return 2
    try:
        decide(payload)
    except Decision as d:
        emit(d.kind, d.reason)
    except Exception:  # never fail open, never echo internal details
        emit("deny", "The guard failed internally; the call is blocked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
