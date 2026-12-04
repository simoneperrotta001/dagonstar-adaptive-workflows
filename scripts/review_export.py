#!/usr/bin/env python3
"""Deterministic review export for independent review by ChatGPT.

Collects explicitly selected evidence from the coordination repository and
the DAGonStar and DAGonWeb forks into one Markdown artifact: repository
state, complete text files, staged and unstaged diffs, comparisons against a
baseline or commit, and local evidence such as recorded test output.

The tool only reads. It needs no network, LLM, API key or third-party
package, never runs tests or experiments, and writes nothing except the
selected output file. Contents are verbatim; nothing is summarized.

Confidentiality: explicit selection only, repository boundaries and
canonical paths are enforced, local-only and generated files are refused,
and every exported line is scanned for credentials, e-mail addresses,
absolute home paths and the local confidential strings listed in the
ignored .claude/hooks/guard.local.json. Content exports require that file;
without it only a status report is produced, scanned with the built-in
patterns. Exports are written only under the ignored exports/ directory of
the coordination repository, or to standard output. The scan is
pattern-based and is not a complete guarantee: inspect the artifact before
sharing it.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import time

VERSION = "1.0"
REPOS = {"coordination": ".", "dagonstar": "dagonstar", "DAGonWeb": "DAGonWeb"}
DEFAULT_MAX_BYTES = 400_000
MAX_BYTES_CAP = 5_000_000
LOCAL_CONFIG = os.path.join(".claude", "hooks", "guard.local.json")
EXPORT_DIR = "exports"

# Path rules, applied to repository-relative POSIX paths.
DENIED_DIRS = {
    ".git", ".ssh", ".gnupg", ".aws", "tokens", ".venv", "venv", "venvs", "env", ".envs", "conda-env",
    "site-packages", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".cache",
    ".ipynb_checkpoints", "node_modules", ".tox",
}
DENIED_NAMES = (
    "*.local", "*.local.*", ".env", ".env.*", "credentials*", "secrets*", "token", "token.*", "*.token",
    "*.pem", "*.key", "*.p12", "*.pfx", "*.kdbx", "id_rsa*", "id_ed25519*", "id_ecdsa*", "dagon.ini",
    ".netrc", ".git-credentials", "*.zip", "*.tar", "*.tgz", "*.gz", "*.bz2", "*.xz", "*.7z", "*.rar",
)
# Coordination subtrees that belong to other repositories or to local output.
COORDINATION_EXCLUDED = ("dagonstar", "DAGonWeb", "worktrees", ".claude/worktrees")
# Coordination subtrees never shown in diffs or comparisons.
DIFF_EXCLUDED = COORDINATION_EXCLUDED + (EXPORT_DIR,)
# Data and output subtrees: untracked content there is exported only with --evidence.
EVIDENCE_ONLY = ("results", "experiments", "research", "data", "datasets", "models", "checkpoints", EXPORT_DIR)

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
HOME_PATH = re.compile(r"/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/")
GITHUB_URL = re.compile(r"github\.com[:/]+([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(\.git)?/?$")
LANGUAGES = {".md": "markdown", ".py": "python", ".json": "json", ".toml": "toml", ".yml": "yaml",
             ".yaml": "yaml", ".sh": "bash", ".cfg": "ini", ".ini": "ini", ".txt": "text"}

EPILOG = """examples (run from the workspace root):
  status of the three repositories, printed to the terminal:
    python3 scripts/review_export.py
  selected coordination files:
    python3 scripts/review_export.py -o exports/docs.md \\
      --file coordination:AGENTS.md --file coordination:STATUS.md
  uncommitted changes (staged and unstaged) of a repository:
    python3 scripts/review_export.py -o exports/changes.md --diff coordination
  a fork implementation against its baseline, limited to a path:
    python3 scripts/review_export.py -o exports/agentic.md \\
      --compare dagonstar:thesis-baseline-2026-12-03:dagon/agentic \\
      --file dagonstar:dagon/agentic/__init__.py
  existing test output, saved earlier by the user:
    python3 scripts/review_export.py -o exports/tests.md \\
      --evidence coordination:exports/evidence/tests.txt

Selections use REPOSITORY:PATH with a repository-relative path. Repositories:
coordination, dagonstar, DAGonWeb (exact names). Inspect the artifact before
sharing it: the confidentiality scan is pattern-based, not a guarantee."""


class ExportError(Exception):
    pass


# ----------------------------------------------------------------- helpers

def git(repo, *args, check=True):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", LC_ALL="C", GIT_PAGER="cat", GIT_TERMINAL_PROMPT="0")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_EXTERNAL_DIFF", "GIT_CEILING_DIRECTORIES"):
        env.pop(key, None)
    cmd = ["git", "-c", "core.quotepath=off", "-c", "color.ui=false", "-c", "diff.noprefix=false", *args]
    try:
        res = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ExportError(f"git {args[0]} could not run: {exc.__class__.__name__}") from None
    if check and res.returncode != 0:
        raise ExportError(f"git {args[0]} failed (exit {res.returncode})")
    return res


def out(res):
    return res.stdout.decode("utf-8", "replace")


def inside(path, root):
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fence(text):
    runs = [len(m.group(0)) for m in re.finditer(r"`{3,}", text)]
    return "`" * max([3] + [n + 1 for n in runs])


def language(path):
    return LANGUAGES.get(posixpath.splitext(path)[1].lower(), "text")


def under(rel, prefix):
    return rel == prefix or rel.startswith(prefix + "/")


def denied_reason(rel):
    """Return why a repository-relative path may never be exported, or None."""
    parts = rel.split("/")
    if any(p in DENIED_DIRS for p in parts[:-1]) or parts[-1] in (".git",):
        return "it lies in a version-control, credential, environment or cache directory"
    if any(fnmatch.fnmatchcase(parts[-1], pat) for pat in DENIED_NAMES):
        return "its name matches a local-only, credential or archive pattern"
    return None


class Scanner:
    def __init__(self, root):
        self.strings, self.protected, self.state = [], [], "missing"
        path = os.path.join(root, LOCAL_CONFIG)
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except FileNotFoundError:
            return
        except (OSError, ValueError):
            raise ExportError("the local guard configuration is unreadable or invalid; repair it first") from None
        lists = [data.get(k, []) for k in ("confidential_strings", "protected_paths")] if isinstance(data, dict) else None
        if not lists or not all(isinstance(v, list) and all(isinstance(s, str) and s for s in v) for v in lists):
            raise ExportError("the local guard configuration has an invalid structure; repair it first")
        self.strings = [s.lower() for s in lists[0]]
        self.protected = [os.path.realpath(os.path.expanduser(p)) for p in lists[1]]
        self.state = "ok"

    def findings(self, text, extra=()):
        found = []
        for no, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            kinds = set()
            if any(p.search(line) for p in SECRET_PATTERNS):
                kinds.add("possible credential")
            if any(not ALLOWED_EMAILS.search(e) for e in EMAIL.findall(line)):
                kinds.add("e-mail address")
            if HOME_PATH.search(line) or any(x and x in line for x in extra):
                kinds.add("absolute local path")
            if any(s in low for s in self.strings):
                kinds.add("locally confidential string")
            found += [(no, k) for k in sorted(kinds)]
        return found


# -------------------------------------------------------------- repositories

class Workspace:
    def __init__(self, root):
        self.root = os.path.realpath(root)
        if not os.path.isdir(self.root):
            raise ExportError("the workspace root does not exist")
        self.scanner = Scanner(self.root)

    def repo_root(self, name):
        if name not in REPOS:
            close = [r for r in REPOS if r.lower() == name.lower()]
            hint = f" (did you mean '{close[0]}'?)" if close else ""
            raise ExportError(f"unknown repository '{name}'{hint}; use one of: {', '.join(REPOS)}")
        path = os.path.normpath(os.path.join(self.root, REPOS[name]))
        if os.path.islink(path) or os.path.realpath(path) != path:
            raise ExportError(f"repository '{name}' is a symbolic link or resolves outside its expected location")
        if not os.path.isdir(path):
            raise ExportError(f"repository '{name}' is not present in the workspace")
        res = git(path, "rev-parse", "--show-toplevel", check=False)
        if res.returncode != 0 or os.path.realpath(out(res).strip()) != path:
            raise ExportError(f"'{name}' is not the top level of a Git repository")
        return path

    def check_relpath(self, name, rel, must_exist=True):
        if not rel or "\0" in rel or "\\" in rel:
            raise ExportError(f"invalid path in selection for '{name}'")
        if rel.startswith("/") or rel.startswith("~"):
            raise ExportError(f"{name}:{rel}: absolute paths are not accepted; use a repository-relative path")
        if ".." in rel.split("/"):
            raise ExportError(f"{name}:{rel}: path traversal is not accepted")
        norm = posixpath.normpath(rel)
        if norm in (".", "") or norm.startswith("../"):
            raise ExportError(f"{name}:{rel}: the path must name something inside the repository")
        if name == "coordination" and any(under(norm, p) for p in COORDINATION_EXCLUDED):
            raise ExportError(f"{name}:{norm}: this path belongs to another repository or to local worktrees; "
                              "select it through its own repository")
        reason = denied_reason(norm)
        if reason:
            raise ExportError(f"{name}:{norm}: refused because {reason}")
        root = self.repo_root(name)
        full = os.path.join(root, *norm.split("/"))
        if must_exist and not os.path.lexists(full):
            raise ExportError(f"{name}:{norm}: file not found")
        if os.path.lexists(full):
            real = os.path.realpath(full)
            if not inside(real, root):
                raise ExportError(f"{name}:{norm}: symbolic link escapes the repository")
            if real != os.path.normpath(full):
                raise ExportError(f"{name}:{norm}: symbolic links are not exported")
            if any(inside(real, p) for p in self.scanner.protected):
                raise ExportError(f"{name}:{norm}: refused because it is a protected local path")
        return root, norm, full

    def state(self, root, rel):
        tracked = bool(git(root, "ls-files", "-z", "--cached", "--", ":(literal)" + rel).stdout)
        if not tracked:
            ignored = git(root, "check-ignore", "-q", "--", rel, check=False).returncode == 0
            return ("ignored" if ignored else "untracked"), None
        in_head = git(root, "cat-file", "-e", "HEAD:" + rel, check=False).returncode == 0
        staged = git(root, "diff", "--cached", "--quiet", "--", ":(literal)" + rel, check=False).returncode == 1
        unstaged = git(root, "diff", "--quiet", "--", ":(literal)" + rel, check=False).returncode == 1
        blob = out(git(root, "rev-parse", "HEAD:" + rel)).strip() if in_head else None
        if not in_head:
            label = "staged as a new file, not in HEAD" + ("; unstaged changes" if unstaged else "")
        elif staged and unstaged:
            label = "tracked; staged and unstaged changes"
        elif staged:
            label = "tracked; staged changes"
        elif unstaged:
            label = "tracked; unstaged changes"
        else:
            label = "committed; identical to HEAD"
        return label, blob

    def repo_status(self, name):
        try:
            root = self.repo_root(name)
        except ExportError as exc:
            return [f"### {name}", "", f"- Not available: {exc}", ""]
        lines = [f"### {name}", ""]
        for remote in ("origin", "upstream"):
            res = git(root, "remote", "get-url", remote, check=False)
            if res.returncode == 0:
                m = GITHUB_URL.search(out(res).strip())
                lines.append(f"- Remote `{remote}`: " + (f"GitHub `{m.group(1)}`" if m else "non-GitHub URL, not shown"))
        branch = git(root, "symbolic-ref", "-q", "--short", "HEAD", check=False)
        head = out(git(root, "rev-parse", "HEAD")).strip()
        subject = out(git(root, "log", "-1", "--format=%s")).strip()
        lines.append(f"- Branch: `{out(branch).strip()}`" if branch.returncode == 0 else "- Branch: detached HEAD")
        lines.append(f"- HEAD: `{head}` ({subject})")
        up = git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", check=False)
        if up.returncode == 0:
            counts = out(git(root, "rev-list", "--left-right", "--count", "HEAD...@{u}")).split()
            lines.append(f"- Tracking `{out(up).strip()}`: ahead {counts[0]}, behind {counts[1]} "
                         "(local remote-tracking refs; no fetch performed)")
        else:
            lines.append("- Tracking: no upstream branch configured")
        for tag in out(git(root, "tag", "-l", "thesis-baseline-*")).split():
            commit = out(git(root, "rev-parse", f"refs/tags/{tag}^{{commit}}")).strip()
            rel = "HEAD is at this commit" if commit == head else "HEAD differs"
            lines.append(f"- Baseline tag `{tag}`: `{commit}` ({rel})")
        raw = out(git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")).split("\0")
        entries, hidden, i = [], 0, 0
        while i < len(raw):
            item = raw[i]
            i += 1
            if len(item) < 4:
                continue
            code, path = item[:2], item[3:]
            if code[0] in "RC":
                i += 1
            if self.hidden(name, root, path):
                hidden += 1
            else:
                entries.append((code, path))
        if not entries and not hidden:
            lines.append("- Working tree: clean (ignored files not listed)")
        else:
            total = len(entries) + hidden
            lines.append(f"- Working tree: {total} {'entry' if total == 1 else 'entries'} (ignored files not listed)"
                         + (f", {hidden} hidden by the confidentiality filter" if hidden else ""))
            if entries:
                lines += ["", "| Status | Path |", "|---|---|"]
                lines += [f"| `{c.replace(' ', '.')}` | `{p}` |" for c, p in entries]
                lines.append("")
                lines.append("Status codes follow `git status --porcelain`: first column index, second column "
                             "working tree, `.` unchanged, `M` modified, `A` added, `D` deleted, `??` untracked.")
        lines.append("")
        return lines

    def hidden(self, name, root, rel):
        return bool(denied_reason(rel)
                    or (name == "coordination" and any(under(rel, p) for p in DIFF_EXCLUDED))
                    or any(inside(os.path.realpath(os.path.join(root, rel)), p) for p in self.scanner.protected))

    def renames(self, root, args):
        """Map each rename or copy destination to its source, as detected by Git."""
        fields = out(git(root, *args, "--name-status", "-z", "--find-renames", "--find-copies")).split("\0")
        pairs, i = {}, 0
        while i < len(fields) - 1:
            status = fields[i]
            if status[:1] in ("R", "C"):
                pairs[fields[i + 2]] = fields[i + 1]
                i += 3
            else:
                i += 2
        return pairs

    def filtered_names(self, name, root, args, spec):
        """Changed paths without renames, minus protected paths and destinations of protected sources."""
        names = [n for n in out(git(root, *args, "--name-only", "-z", "--no-renames", *spec)).split("\0") if n]
        sources = self.renames(root, args)
        allowed = [n for n in names if not self.hidden(name, root, n)
                   and not (n in sources and self.hidden(name, root, sources[n]))]
        return allowed, len(names) - len(allowed)


# ------------------------------------------------------------------ export

def split_selection(value, option, parts=2):
    if ":" not in value:
        raise ExportError(f"{option} {value}: expected REPOSITORY:PATH (repository is required)")
    pieces = value.split(":", parts - 1)
    return pieces + [None] * (parts - len(pieces))


class Export:
    def __init__(self, ws, max_bytes):
        self.ws, self.max_bytes = ws, max_bytes
        self.manifest, self.sections, self.command, self.seen = [], [], [], set()

    def _once(self, key):
        if key in self.seen:
            raise ExportError(f"{key} is selected more than once")
        self.seen.add(key)

    def _read_text(self, label, full):
        try:
            with open(full, "rb") as fh:
                data = fh.read(self.max_bytes + 1)
        except OSError:
            raise ExportError(f"{label}: file is unreadable") from None
        if len(data) > self.max_bytes:
            raise ExportError(f"{label}: file exceeds the size limit of {self.max_bytes} bytes; it is never truncated")
        if b"\0" in data:
            raise ExportError(f"{label}: binary files are not supported")
        try:
            return data, data.decode("utf-8")
        except UnicodeDecodeError:
            raise ExportError(f"{label}: non-UTF-8 files are not supported") from None

    def add_file(self, value, evidence=False, allow_untracked=False):
        option = "--evidence" if evidence else "--file"
        name, rel = split_selection(value, option)
        root, rel, full = self.ws.check_relpath(name, rel)
        label = f"{name}:{rel}"
        self._once(label)
        if not os.path.isfile(full):
            raise ExportError(f"{label}: not a regular file")
        state, blob = self.ws.state(root, rel)
        if name == "coordination" and under(rel, ".claude") and state in ("untracked", "ignored"):
            raise ExportError(f"{label}: untracked Claude Code files are local configuration and are not exported")
        if not evidence:
            if state == "ignored":
                raise ExportError(f"{label}: ignored file; select it with --evidence if it is authorized evidence")
            if state == "untracked" and any(under(rel, p) for p in EVIDENCE_ONLY):
                raise ExportError(f"{label}: untracked data or output; select it with --evidence if authorized")
            if state == "untracked" and not allow_untracked:
                raise ExportError(f"{label}: untracked file; add --allow-untracked to export it explicitly")
        if state not in ("untracked", "ignored"):
            source = self.ws.renames(root, ["diff", "HEAD"]).get(rel)
            if source and self.ws.hidden(name, root, source):
                raise ExportError(f"{label}: refused because Git detects it as a rename or copy of a protected path")
        data, text = self._read_text(label, full)
        kind = "evidence" if evidence else "file"
        digest = sha256(data)
        self.manifest.append((kind, label, state, len(data), digest))
        self.command.append(f"{option} {label}")
        head = [f"### {len(self.manifest)}. {'Evidence' if evidence else 'File'} `{label}`", "",
                f"- State: {state}", f"- Bytes: {len(data)}", f"- SHA-256: `{digest}`"]
        if blob:
            head.append(f"- Blob at HEAD: `{blob}`")
        if evidence:
            mtime = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(os.stat(full).st_mtime))
            head.append(f"- Last modified: {mtime}. Recorded earlier; this tool did not run it")
        f = fence(text)
        body = text if text.endswith("\n") or not text else text + "\n"
        self.sections.append((label, "\n".join(head) + f"\n\n{f}{language(rel)}\n{body}{f}\n", text))

    def _diff_section(self, title, label, name, root, args, pathspec):
        spec = ["--", ":(literal)" + pathspec] if pathspec else []
        allowed, hidden = self.ws.filtered_names(name, root, args, spec)
        if allowed:
            diff = out(git(root, *args, "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
                           "--", *[":(literal)" + n for n in allowed]))
        else:
            diff = ""
        if len(diff.encode()) > self.max_bytes:
            raise ExportError(f"{label}: diff exceeds the size limit of {self.max_bytes} bytes; narrow it with a path")
        lines = [title, "", f"- Changed paths shown: {len(allowed)}"]
        if hidden:
            lines.append(f"- Changed paths hidden by the confidentiality filter: {hidden}")
        digest = sha256(diff.encode())
        lines.append(f"- SHA-256 of the diff text: `{digest}`")
        f = fence(diff)
        text = "\n".join(lines) + "\n\n" + (f"{f}diff\n{diff}{f}\n" if diff else "No changes.\n")
        return text, diff, digest, len(allowed)

    def add_diff(self, value):
        name, path = (value.split(":", 1) + [None])[:2]
        root = self.ws.repo_root(name)
        if path is not None:
            _, path, _ = self.ws.check_relpath(name, path, must_exist=False)
        label = f"{name}:{path}" if path else name
        self._once("diff " + label)
        head = out(git(root, "rev-parse", "HEAD")).strip()
        for mode, args, what in (("staged", ["diff", "--cached"], f"index against HEAD `{head}`"),
                                 ("unstaged", ["diff"], "working tree against the index")):
            n = len(self.manifest) + 1
            text, diff, digest, count = self._diff_section(
                f"### {n}. Diff `{label}`, {mode} changes ({what})", label, name, root, args, path)
            self.manifest.append((f"{mode} diff", label, f"{count} paths", len(diff.encode()), digest))
            self.sections.append((f"{mode} diff {label}", text, diff))
        self.command.append(f"--diff {label}")

    def add_compare(self, value):
        name, ref, path = split_selection(value, "--compare", 3)
        if not ref or ref.startswith("-"):
            raise ExportError(f"--compare {value}: expected REPOSITORY:REF[:PATH] with a valid reference")
        root = self.ws.repo_root(name)
        if path is not None:
            _, path, _ = self.ws.check_relpath(name, path, must_exist=False)
        res = git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", ref + "^{commit}", check=False)
        if res.returncode != 0:
            raise ExportError(f"--compare {value}: reference '{ref}' does not resolve to a commit in '{name}'")
        base = out(res).strip()
        head = out(git(root, "rev-parse", "HEAD")).strip()
        label = f"{name}:{ref}" + (f":{path}" if path else "")
        self._once("compare " + label)
        n = len(self.manifest) + 1
        title = (f"### {n}. Comparison `{label}`: `{ref}` (`{base}`) to HEAD (`{head}`), committed changes only"
                 + (f", limited to `{path}`" if path else ""))
        text, diff, digest, count = self._diff_section(title, label, name, root, ["diff", base, head], path)
        self.manifest.append(("comparison", label, f"{count} paths", len(diff.encode()), digest))
        self.sections.append((f"comparison {label}", text, diff))
        self.command.append(f"--compare {label}")

    def render(self, note):
        extra = [self.ws.root, os.path.realpath(os.path.expanduser("~")) + os.sep]
        problems = []
        for label, _, raw in self.sections:
            problems += [f"{label}: line {no}: {kind}" for no, kind in self.ws.scanner.findings(raw, extra)]
        if note:
            problems += [f"note: line {no}: {kind}" for no, kind in self.ws.scanner.findings(note, extra)]
        if problems:
            raise ExportError("confidentiality scan failed; nothing was written. Remove or deselect:\n  "
                              + "\n  ".join(problems))
        parts = ["# Review export", "",
                 f"Generated by `scripts/review_export.py` {VERSION}. File contents and diffs are verbatim copies "
                 "of the repositories and of Git output; nothing was summarized or executed. Paths are "
                 "repository-relative. The confidentiality scan is pattern-based and is not a complete "
                 "guarantee.", ""]
        if self.ws.scanner.state != "ok":
            parts += ["Status-only report: the local confidentiality configuration is missing, so only the "
                      "built-in patterns were applied and content exports are disabled.", ""]
        if self.command:
            parts += ["Selection: `python3 scripts/review_export.py " + " ".join(self.command) + "`", ""]
        if note:
            parts += ["## Note", "", note.strip(), ""]
        parts += ["## Repositories", ""]
        for name in REPOS:
            parts += self.ws.repo_status(name)
        if self.manifest:
            parts += ["## Manifest", "", "| # | Kind | Item | State | Bytes | SHA-256 |", "|---|---|---|---|---|---|"]
            parts += [f"| {i} | {k} | `{l}` | {s} | {b} | `{d[:16]}` |"
                      for i, (k, l, s, b, d) in enumerate(self.manifest, 1)]
            parts += ["", "## Contents", ""]
            parts += [text for _, text, _ in self.sections]
        doc = "\n".join(parts).rstrip("\n") + "\n"
        final = [f"artifact: line {no}: {kind}" for no, kind in self.ws.scanner.findings(doc, extra)]
        if final:
            raise ExportError("confidentiality scan of the assembled artifact failed; nothing was written:\n  "
                              + "\n  ".join(final))
        size = len(doc.encode())
        if size > self.max_bytes:
            raise ExportError(f"the export is {size} bytes, above the limit of {self.max_bytes}; narrow the "
                              "selection or split it into several exports (--max-bytes raises the limit)")
        return doc


def output_path(ws, value, force):
    """Resolve an output path under exports/ of the coordination repository, refusing symbolic links."""
    rel = os.path.relpath(os.path.normpath(value), ws.root) if os.path.isabs(value) else value
    rel = posixpath.normpath(rel.replace(os.sep, "/"))
    if not rel.startswith(EXPORT_DIR + "/") or ".." in rel.split("/"):
        raise ExportError(f"exports may only be written under {EXPORT_DIR}/ of the coordination repository "
                          "(relative paths are taken from the workspace root)")
    parts = rel.split("/")
    current = ws.root
    for part in parts:
        current = os.path.join(current, part)
        if os.path.islink(current):
            raise ExportError("the output path contains a symbolic link; refusing to write")
    if git(ws.root, "check-ignore", "-q", "--", rel, check=False).returncode != 0:
        raise ExportError(f"{EXPORT_DIR}/ is not ignored by Git; refusing to write there")
    current = ws.root
    for i, part in enumerate(parts):
        current = os.path.join(current, part)
        if i < len(parts) - 1:
            if not os.path.lexists(current):
                os.mkdir(current, 0o700)
            elif not os.path.isdir(current):
                raise ExportError("a component of the output path is not a directory")
    parent = os.path.dirname(current)
    if os.path.realpath(parent) != os.path.normpath(parent):
        raise ExportError("the output directory resolves outside its expected location")
    if os.path.lexists(current) and (not force or not os.path.isfile(current)):
        raise ExportError("the output file already exists; use --force to replace it")
    return current, rel


def write(path, doc):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".review-export-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(doc)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main(argv=None):
    here = os.path.dirname(os.path.realpath(__file__))
    parser = argparse.ArgumentParser(
        prog="review_export.py", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=EPILOG,
        description="Export selected repository evidence to one Markdown file for independent review. "
                    "Without selections it reports the state of the three repositories.")
    parser.add_argument("--file", action="append", default=[], metavar="REPO:PATH",
                        help="complete text file (tracked; untracked only with --allow-untracked)")
    parser.add_argument("--allow-untracked", action="store_true", help="allow untracked files selected with --file")
    parser.add_argument("--diff", action="append", default=[], metavar="REPO[:PATH]",
                        help="staged and unstaged changes of tracked files, optionally limited to a path")
    parser.add_argument("--compare", action="append", default=[], metavar="REPO:REF[:PATH]",
                        help="committed changes from REF (baseline tag, branch or SHA) to HEAD")
    parser.add_argument("--evidence", action="append", default=[], metavar="REPO:PATH",
                        help="existing local evidence (for example saved test output), even if untracked or ignored")
    parser.add_argument("--note", help="short free text added verbatim, for example the review question")
    parser.add_argument("-o", "--output", help=f"output file under {EXPORT_DIR}/, relative to the workspace root")
    parser.add_argument("--stdout", action="store_true", help="print the artifact instead of writing a file")
    parser.add_argument("--force", action="store_true", help="replace an existing output file")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES,
                        help=f"size limit of the artifact (default {DEFAULT_MAX_BYTES}, at most {MAX_BYTES_CAP})")
    parser.add_argument("--root", default=os.path.dirname(here), help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = parser.parse_args(argv)
    try:
        if not 1000 <= args.max_bytes <= MAX_BYTES_CAP:
            raise ExportError(f"--max-bytes must be between 1000 and {MAX_BYTES_CAP}")
        if args.output and args.stdout:
            raise ExportError("use either --output or --stdout")
        selected = args.file or args.diff or args.compare or args.evidence
        if selected and not (args.output or args.stdout):
            raise ExportError(f"content selections need --output (for example {EXPORT_DIR}/review.md) or --stdout")
        ws = Workspace(args.root)
        if selected and ws.scanner.state != "ok":
            raise ExportError(f"content exports require the local confidentiality configuration ({LOCAL_CONFIG}); "
                              "without it only a status report is available")
        target = output_path(ws, args.output, args.force) if args.output else None
        export = Export(ws, args.max_bytes)
        for value in args.file:
            export.add_file(value, allow_untracked=args.allow_untracked)
        for value in args.diff:
            export.add_diff(value)
        for value in args.compare:
            export.add_compare(value)
        for value in args.evidence:
            export.add_file(value, evidence=True)
        doc = export.render(args.note)
        if target:
            write(target[0], doc)
            print(f"Wrote {target[1]}: {len(doc.encode())} bytes, {len(export.manifest)} items, "
                  f"SHA-256 {sha256(doc.encode())}. Inspect it before sharing.", file=sys.stderr)
        else:
            sys.stdout.write(doc)
        return 0
    except ExportError as exc:
        print(f"review_export: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
