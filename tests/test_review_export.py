"""Tests for scripts/review_export.py with temporary repositories and synthetic fixtures.

Fake leaks are assembled at run time so that this file itself passes the
workspace confidentiality scans.
"""
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "scripts", "review_export.py")
FAKE_TOKEN = "gh" + "p_" + "A1b2C3d4" * 4
FAKE_HOME = "/ho" + "me/someone/project"
FAKE_MAIL = "person" + "@" + "corp-mail.test"
SECRET_WORD = "zebra" + "-quartz-17"


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Test Author",
             GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_NAME="Test Author",
             GIT_COMMITTER_EMAIL="test@example.com", GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
             GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
    return e


def git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, env=env(), check=True, capture_output=True)


def write(path, text, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as fh:
        fh.write(text)


def snapshot(root):
    """Hash of every file and symlink under root, metadata included, to detect any modification."""
    digest = hashlib.sha256()
    for base, dirs, files in sorted(os.walk(root)):
        dirs.sort()
        if os.path.relpath(base, root).split(os.sep)[0] == "exports":
            continue
        for name in sorted(files):
            p = os.path.join(base, name)
            st = os.lstat(p)
            digest.update(os.path.relpath(p, root).encode() + str((st.st_size, st.st_mtime_ns, st.st_mode)).encode())
            if stat.S_ISREG(st.st_mode):
                with open(p, "rb") as fh:
                    digest.update(fh.read())
    return digest.hexdigest()


class ReviewExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="review-export-test-")
        self.root = os.path.join(self.tmp, "ws")
        self.outside = os.path.join(self.tmp, "outside")
        os.makedirs(self.outside)
        write(os.path.join(self.outside, "private.txt"), "outside content\n")
        root = self.root
        write(os.path.join(root, ".gitignore"),
              "/dagonstar/\n/DAGonWeb/\n/worktrees/\n/exports/\n*.local.*\n.env\n*.log\n/results/raw/\n")
        write(os.path.join(root, "AGENTS.md"), "# Agents\n\nalpha-content\n")
        write(os.path.join(root, "docs", "notes.md"), "beta-content\n")
        write(os.path.join(root, ".claude", "settings.json"), "{}\n")
        write(os.path.join(root, ".claude", "hooks", "guard.local.json"),
              json.dumps({"confidential_strings": [SECRET_WORD], "protected_paths": [self.outside]}))
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "initial")
        for name, path in (("dagonstar", "dagon/core.py"), ("DAGonWeb", "app/main.py")):
            repo = os.path.join(root, name)
            write(os.path.join(repo, path), "VALUE = 1\n")
            git(repo, "init", "-q", "-b", "main")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "baseline")
            git(repo, "tag", "-a", "thesis-baseline-2026-12-03", "-m", "baseline")
        write(os.path.join(root, "dagonstar", "dagon", "core.py"), "VALUE = 2\n")
        git(os.path.join(root, "dagonstar"), "commit", "-q", "-am", "change value")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_tool(self, *args):
        res = subprocess.run([sys.executable, "-I", SCRIPT, "--root", self.root, *args], cwd=self.root,
                             env=env(), capture_output=True, text=True)
        return res.returncode, res.stdout, res.stderr

    def export(self, *args):
        code, out, err = self.run_tool("--stdout", *args)
        self.assertEqual(code, 0, err)
        return out

    def refused(self, *args, contains=""):
        code, out, err = self.run_tool("--stdout", *args)
        self.assertEqual(code, 1, out)
        self.assertEqual(out, "")
        self.assertIn(contains, err)
        return err

    def test_status_only_default(self):
        code, out, _ = self.run_tool()
        self.assertEqual(code, 0)
        for name in ("### coordination", "### dagonstar", "### DAGonWeb", "thesis-baseline-2026-12-03"):
            self.assertIn(name, out)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=os.path.join(self.root, "dagonstar"), env=env(),
                              capture_output=True, text=True).stdout.strip()
        self.assertIn(f"HEAD: `{head}`", out)
        self.assertIn("HEAD differs", out)
        self.assertNotIn("## Contents", out)

    def test_explicit_file_selection(self):
        out = self.export("--file", "coordination:AGENTS.md")
        self.assertIn("alpha-content", out)
        self.assertNotIn("beta-content", out)
        self.assertIn("committed; identical to HEAD", out)
        self.assertIn(hashlib.sha256(b"# Agents\n\nalpha-content\n").hexdigest(), out)

    def test_repository_boundaries(self):
        self.refused("--file", "coordination:dagonstar/dagon/core.py", contains="another repository")
        self.refused("--file", "dagonweb:app/main.py", contains="did you mean 'DAGonWeb'")
        self.refused("--file", "AGENTS.md", contains="repository is required")
        self.refused("--file", "elsewhere:x", contains="unknown repository")
        self.assertIn("VALUE = 2", self.export("--file", "dagonstar:dagon/core.py"))

    def test_path_traversal(self):
        self.refused("--file", "coordination:../outside/private.txt", contains="traversal")
        self.refused("--file", "coordination:docs/../../outside/private.txt", contains="traversal")
        self.refused("--file", "coordination:" + os.path.join(self.outside, "private.txt"), contains="absolute")

    def test_symlinks(self):
        os.symlink(os.path.join(self.outside, "private.txt"), os.path.join(self.root, "docs", "escape.md"))
        os.symlink("notes.md", os.path.join(self.root, "docs", "alias.md"))
        git(self.root, "add", "docs")
        self.refused("--file", "coordination:docs/escape.md", contains="escapes the repository")
        self.refused("--file", "coordination:docs/alias.md", contains="symbolic links are not exported")

    def test_confidential_files(self):
        write(os.path.join(self.root, ".claude", "settings.local.json"), "{}\n")
        write(os.path.join(self.root, ".env"), "X=1\n")
        self.refused("--file", "coordination:.claude/settings.local.json", contains="local-only")
        self.refused("--evidence", "coordination:.claude/hooks/guard.local.json", contains="local-only")
        self.refused("--evidence", "coordination:.env", contains="local-only")
        self.refused("--file", "coordination:.git/config", contains="version-control")
        write(os.path.join(self.root, ".claude", "notes.md"), "local\n")
        self.refused("--evidence", "coordination:.claude/notes.md", contains="local configuration")

    def test_content_scan_does_not_leak_values(self):
        for name, text in (("leak1.md", f"key {FAKE_TOKEN}\n"), ("leak2.md", f"see {SECRET_WORD}\n"),
                           ("leak3.md", f"path {FAKE_HOME}/x\n"), ("leak4.md", f"mail {FAKE_MAIL}\n")):
            write(os.path.join(self.root, "docs", name), text)
            err = self.refused("--allow-untracked", "--file", f"coordination:docs/{name}", contains="scan failed")
            for value in (FAKE_TOKEN, SECRET_WORD, FAKE_HOME, FAKE_MAIL):
                self.assertNotIn(value, err)
        err = self.refused("--note", f"about {SECRET_WORD}", contains="note: line 1")
        self.assertNotIn(SECRET_WORD, err)

    def test_local_config_states(self):
        write(os.path.join(self.root, ".claude", "hooks", "guard.local.json"), "{not json")
        code, _, err = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("unreadable or invalid", err)
        os.remove(os.path.join(self.root, ".claude", "hooks", "guard.local.json"))
        self.refused("--file", "coordination:AGENTS.md", contains="require the local confidentiality configuration")
        self.refused("--diff", "coordination", contains="require the local confidentiality configuration")
        code, out, _ = self.run_tool()
        self.assertEqual(code, 0)
        self.assertIn("Status-only report", out)
        self.assertNotIn("## Contents", out)

    def test_staged_and_unstaged_changes(self):
        path = os.path.join(self.root, "docs", "notes.md")
        write(path, "beta-content\nstaged-line\n")
        git(self.root, "add", "docs/notes.md")
        write(path, "beta-content\nstaged-line\nunstaged-line\n")
        out = self.export("--diff", "coordination", "--file", "coordination:docs/notes.md")
        self.assertIn("tracked; staged and unstaged changes", out)
        staged = out.split("staged changes (index against HEAD")[1].split("unstaged changes")[0]
        unstaged = out.split("unstaged changes (working tree against the index)")[1]
        self.assertIn("+staged-line", staged)
        self.assertNotIn("+unstaged-line", staged)
        self.assertIn("+unstaged-line", unstaged)
        self.assertIn("| `MM` | `docs/notes.md` |", out)

    def test_diff_hides_confidential_paths(self):
        git(self.root, "add", "-f", ".claude/hooks/guard.local.json")
        out = self.export("--diff", "coordination")
        self.assertIn("hidden by the confidentiality filter: 1", out)
        self.assertNotIn(SECRET_WORD, out)

    def test_untracked_and_ignored_selection(self):
        write(os.path.join(self.root, "docs", "new.md"), "gamma-content\n")
        self.refused("--file", "coordination:docs/new.md", contains="--allow-untracked")
        out = self.export("--allow-untracked", "--file", "coordination:docs/new.md")
        self.assertIn("- State: untracked", out)
        self.assertIn("| `??` | `docs/new.md` |", out)
        write(os.path.join(self.root, "results", "raw", "tests.log"), "Ran 3 tests\nOK\n")
        self.refused("--file", "coordination:results/raw/tests.log", contains="--evidence")
        out = self.export("--evidence", "coordination:results/raw/tests.log")
        self.assertIn("- State: ignored", out)
        self.assertIn("this tool did not run it", out)
        write(os.path.join(self.root, "results", "summary.md"), "delta\n")
        self.refused("--allow-untracked", "--file", "coordination:results/summary.md", contains="--evidence")

    def test_missing_binary_and_duplicate(self):
        self.refused("--file", "coordination:docs/absent.md", contains="not found")
        write(os.path.join(self.root, "docs", "blob.bin"), b"\x00\x01\x02", mode="wb")
        self.refused("--allow-untracked", "--file", "coordination:docs/blob.bin", contains="binary")
        write(os.path.join(self.root, "docs", "latin.txt"), b"caf\xe9\n", mode="wb")
        self.refused("--allow-untracked", "--file", "coordination:docs/latin.txt", contains="non-UTF-8")
        self.refused("--file", "coordination:AGENTS.md", "--file", "coordination:AGENTS.md", contains="more than once")

    def test_size_limit_without_truncation(self):
        write(os.path.join(self.root, "docs", "big.md"), "x" * 5000 + "\n")
        git(self.root, "add", "docs/big.md")
        self.refused("--max-bytes", "2000", "--file", "coordination:docs/big.md", contains="never truncated")
        self.refused("--max-bytes", "3000", "--diff", "coordination", contains="narrow it with a path")
        code, _, err = self.run_tool("--max-bytes", "1000", "-o", "exports/r.md", "--file", "coordination:AGENTS.md")
        self.assertEqual(code, 1)
        self.assertIn("above the limit", err)
        self.assertFalse(os.path.exists(os.path.join(self.root, "exports", "r.md")))

    def test_deterministic_output(self):
        args = ("--file", "coordination:AGENTS.md", "--diff", "coordination",
                "--compare", "dagonstar:thesis-baseline-2026-12-03")
        self.assertEqual(self.export(*args), self.export(*args))

    def test_no_absolute_private_paths(self):
        out = self.export("--file", "coordination:AGENTS.md", "--compare", "dagonstar:thesis-baseline-2026-12-03")
        self.assertNotIn(self.tmp, out)
        self.assertNotIn(os.path.expanduser("~") + os.sep, out)

    def test_comparison(self):
        out = self.export("--compare", "dagonstar:thesis-baseline-2026-12-03:dagon")
        self.assertIn("committed changes only, limited to `dagon`", out)
        self.assertIn("-VALUE = 1", out)
        self.assertIn("+VALUE = 2", out)
        self.refused("--compare", "dagonstar:no-such-ref", contains="does not resolve")
        self.refused("--compare", "dagonstar:--output=x", contains="valid reference")

    def test_output_destination(self):
        code, _, err = self.run_tool("--file", "coordination:AGENTS.md")
        self.assertIn("need --output", err)
        code, _, err = self.run_tool("-o", "docs/review.md", "--file", "coordination:AGENTS.md")
        self.assertEqual(code, 1)
        self.assertIn("only be written under exports/", err)
        code, _, err = self.run_tool("-o", "exports/review.md", "--file", "coordination:AGENTS.md")
        self.assertEqual(code, 0, err)
        target = os.path.join(self.root, "exports", "review.md")
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)
        code, _, err = self.run_tool("-o", "exports/review.md", "--file", "coordination:AGENTS.md")
        self.assertIn("already exists", err)
        self.assertEqual(self.run_tool("-o", "exports/review.md", "--force", "--file", "coordination:AGENTS.md")[0], 0)
        code, _, err = self.run_tool("-o", os.path.join(self.root, "dagonstar", "x.md"), "--file",
                                     "coordination:AGENTS.md")
        self.assertIn("only be written under exports/", err)
        write(os.path.join(self.root, ".gitignore"), "/dagonstar/\n/DAGonWeb/\n")
        code, _, err = self.run_tool("-o", "exports/other.md", "--file", "coordination:AGENTS.md")
        self.assertIn("not ignored by Git", err)

    def test_repository_directory_symlink(self):
        repo = os.path.join(self.root, "DAGonWeb")
        moved = os.path.join(self.outside, "DAGonWeb")
        os.rename(repo, moved)
        os.symlink(moved, repo)
        self.refused("--file", "DAGonWeb:app/main.py", contains="symbolic link or resolves outside")
        self.assertIn("symbolic link or resolves outside", self.run_tool()[1])

    def test_output_restricted_to_exports(self):
        external = os.path.join(self.outside, "review.md")
        code, _, err = self.run_tool("-o", external, "--file", "coordination:AGENTS.md")
        self.assertIn("only be written under exports/", err)
        self.assertFalse(os.path.exists(external))
        self.assertIn("only be written under exports/", self.run_tool("-o", "exports/../x.md", "--file",
                                                                       "coordination:AGENTS.md")[2])
        os.makedirs(os.path.join(self.root, "exports"))
        os.symlink(external, os.path.join(self.root, "exports", "link.md"))
        code, _, err = self.run_tool("-o", "exports/link.md", "--force", "--file", "coordination:AGENTS.md")
        self.assertIn("symbolic link", err)
        os.symlink(self.outside, os.path.join(self.root, "exports", "sub"))
        code, _, err = self.run_tool("-o", "exports/sub/r.md", "--file", "coordination:AGENTS.md")
        self.assertIn("symbolic link", err)
        self.assertFalse(os.path.exists(os.path.join(self.outside, "r.md")))
        shutil.rmtree(os.path.join(self.root, "exports"))
        os.symlink(self.outside, os.path.join(self.root, "exports"))
        code, _, err = self.run_tool("-o", "exports/r.md", "--file", "coordination:AGENTS.md")
        self.assertIn("symbolic link", err)
        self.assertFalse(os.path.exists(os.path.join(self.outside, "r.md")))
        self.assertEqual(self.run_tool("--stdout", "--file", "coordination:AGENTS.md")[0], 0)

    def test_renamed_protected_file_not_exported(self):
        write(os.path.join(self.root, "conf.local.json"), "plain-local-value\n")
        git(self.root, "add", "-f", "conf.local.json")
        git(self.root, "commit", "-q", "-m", "fixture with a protected file")
        git(self.root, "mv", "conf.local.json", "docs/moved.md")
        out = self.export("--diff", "coordination")
        self.assertNotIn("plain-local-value", out)
        self.assertIn("hidden by the confidentiality filter: 2", out)
        self.refused("--file", "coordination:docs/moved.md", contains="rename or copy of a protected path")
        git(self.root, "commit", "-q", "-m", "rename")
        out = self.export("--compare", "coordination:HEAD~1")
        self.assertNotIn("plain-local-value", out)
        self.assertIn("hidden by the confidentiality filter: 2", out)

    def test_exports_and_protected_paths_hidden_in_diffs(self):
        write(os.path.join(self.root, "exports", "old.md"), "exported-text\n")
        git(self.root, "add", "-f", "exports/old.md")
        out = self.export("--diff", "coordination")
        self.assertNotIn("exported-text", out)
        self.assertIn("hidden by the confidentiality filter: 1", out)
        git(self.root, "commit", "-q", "-m", "fixture")
        out = self.export("--compare", "coordination:HEAD~1")
        self.assertNotIn("exported-text", out)
        write(os.path.join(self.root, "exports", "evidence", "t.txt"), "Ran 1 test\nOK\n")
        self.assertIn("Ran 1 test", self.export("--evidence", "coordination:exports/evidence/t.txt"))
        private = os.path.join(self.root, "docs", "private")
        write(os.path.join(private, "p.md"), "private-text\n")
        git(self.root, "add", "docs/private/p.md")
        write(os.path.join(self.root, ".claude", "hooks", "guard.local.json"),
              json.dumps({"confidential_strings": [SECRET_WORD], "protected_paths": [private]}))
        out = self.export("--diff", "coordination")
        self.assertNotIn("private-text", out)
        self.refused("--file", "coordination:docs/private/p.md", contains="protected local path")

    def test_repositories_unchanged(self):
        write(os.path.join(self.root, "docs", "notes.md"), "beta-content\nchanged\n")
        before = snapshot(self.root)
        self.export("--diff", "coordination", "--file", "coordination:docs/notes.md",
                    "--compare", "dagonstar:thesis-baseline-2026-12-03", "--diff", "DAGonWeb")
        self.assertEqual(self.run_tool("-o", "exports/x.md", "--diff", "coordination")[0], 0)
        self.assertEqual(before, snapshot(self.root))


if __name__ == "__main__":
    unittest.main()
