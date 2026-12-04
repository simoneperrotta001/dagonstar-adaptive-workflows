"""Tests for guard.py with synthetic hook inputs and temporary Git fixtures.

Run from the repository root: python3 -m unittest discover -s .claude/hooks -v
No command under test is executed: the guard only receives it as JSON.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard.py")
# Synthetic leaks, assembled at run time so that this file passes the guard's own scan.
LEAK_EMAIL = "person" + "@" + "gmail.com"
LEAK_HOME = "/" + "home/someone/x"
LEAK_TOKEN = "to" + "ken = " + "abcdefghijklmnop"


def sh(args, cwd, env=None):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True, env=env)


class GuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = os.path.realpath(cls.tmp.name)
        cls.root = root
        cls.home = os.path.join(root, "home")
        cls.project = os.path.join(root, "project")
        cls.fork = os.path.join(cls.project, "fork")
        cls.secret_dir = os.path.join(cls.home, "private-archive")
        for d in (cls.home, cls.project, cls.fork, cls.secret_dir):
            os.makedirs(d, exist_ok=True)
        cls.env = {"HOME": cls.home, "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_CONFIG_GLOBAL": os.devnull}
        noreply = "123+tester@users.noreply.github.com"
        for repo in (cls.project, cls.fork):
            sh(["git", "init", "-q", "-b", "main"], repo, cls.env)
            sh(["git", "config", "user.name", "Tester"], repo, cls.env)
            sh(["git", "config", "user.email", noreply], repo, cls.env)
            with open(os.path.join(repo, "README.md"), "w") as fh:
                fh.write("fixture\n")
            sh(["git", "add", "README.md"], repo, cls.env)
            sh(["git", "commit", "-q", "-m", "Initial"], repo, cls.env)
        sh(["git", "remote", "add", "upstream", "https://github.com/DagOnStar/fixture.git"], cls.fork, cls.env)
        sh(["git", "remote", "add", "origin", "git@github.com:someone/fixture.git"], cls.fork, cls.env)
        cls.config = os.path.join(root, "guard.local.json")
        with open(cls.config, "w") as fh:
            json.dump({"protected_paths": ["~/private-archive"],
                       "denied_command_patterns": [r"\bforbidden-service\b"],
                       "confidential_strings": ["internal-hostname"]}, fh)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_guard(self, payload, cwd=None, raw=None, config=None, project=None):
        env = {**self.env, "GUARD_LOCAL_CONFIG": config or self.config, "CLAUDE_PROJECT_DIR": project or self.project}
        data = raw if raw is not None else json.dumps({"cwd": cwd or self.project, **payload})
        res = subprocess.run([sys.executable, "-I", GUARD], input=data, capture_output=True, text=True,
                             env=env, timeout=20)
        if res.returncode == 2:
            return "error"
        self.assertEqual(res.returncode, 0, res.stderr)
        if not res.stdout.strip():
            return None
        return json.loads(res.stdout)["hookSpecificOutput"]["permissionDecision"]

    def bash(self, command, cwd=None):
        return self.run_guard({"tool_name": "Bash", "tool_input": {"command": command}}, cwd)

    def test_routine_commands_have_no_decision(self):
        for cmd in ("git status", "ls -la", "git log --oneline -5", "git diff --stat",
                    f"git -C {self.fork} log --oneline", "python3 -m unittest discover -s .claude/hooks -v",
                    "nvidia-smi --query-gpu=memory.used --format=csv", "git remote -v"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))

    def test_privilege_and_system_commands_denied(self):
        for cmd in ("sudo ls", "/usr/bin/sudo -u other id", "bash -c 'sudo whoami'", "env FOO=1 sudo id",
                    "ls && sudo id", "systemctl stop something", "nvidia-smi -pl 100",
                    "git config --global user.email x@y.z", "git config --system core.editor vi"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "deny")

    def test_upstream_force_and_destructive_git_denied(self):
        for cmd in ("git push upstream main", "git push --dry-run upstream main",
                    "git push https://github.com/DagOnStar/dagonstar.git main",
                    "git push --force origin feature", "git push --force-with-lease origin main",
                    "git push origin +feature", "git push origin :feature", "git push --delete origin x",
                    "git reset --hard HEAD~1", "git clean -fdx", "git filter-branch -- main",
                    "git branch -D feature", "git reflog expire --expire=now --all", "git gc --prune=now",
                    "git stash clear", "git worktree remove --force wt"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd, cwd=self.fork), "deny")

    def test_fork_main_protected(self):
        self.assertEqual(self.bash("git commit -m change", cwd=self.fork), "deny")
        self.assertEqual(self.bash(f"cd {self.fork} && git merge feature"), "deny")
        self.assertEqual(self.bash(f"git -C {self.fork} rebase origin/main"), "deny")
        self.assertEqual(self.bash("git merge --ff-only upstream/main", cwd=self.fork), "ask")
        self.assertEqual(self.bash("git push origin main", cwd=self.fork), "ask")
        target = os.path.join(self.fork, "README.md")
        self.assertEqual(self.run_guard({"tool_name": "Edit", "tool_input": {"file_path": target}}), "deny")
        self.assertIsNone(self.run_guard({"tool_name": "Read", "tool_input": {"file_path": target}}))

    def test_fork_feature_branch_allowed_to_edit(self):
        wt = os.path.join(self.root, "wt-feature")
        sh(["git", "worktree", "add", "-q", "-b", "feature/x", wt], self.fork, self.env)
        try:
            target = os.path.join(wt, "README.md")
            self.assertIsNone(self.run_guard({"tool_name": "Write", "tool_input": {"file_path": target}}))
        finally:
            sh(["git", "worktree", "remove", wt], self.fork, self.env)
            sh(["git", "branch", "-d", "feature/x"], self.fork, self.env)

    def test_consequential_operations_ask(self):
        for cmd in ("curl https://example.org", "pip install requests", "python3 -m pip install x",
                    "git fetch origin", "git checkout -b feature/y", "git switch -c feature/y",
                    "git worktree add ../wt -b feature/z", "git branch feature/new", "kill 1234",
                    "echo $(whoami)", "eval ls", "git restore README.md", "git branch -d old"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "ask")

    def test_recursive_deletion_boundaries(self):
        self.assertEqual(self.bash("rm -rf /"), "deny")
        self.assertEqual(self.bash("rm -rf ~"), "deny")
        self.assertEqual(self.bash(f"rm -r {self.root}/elsewhere"), "deny")
        self.assertEqual(self.bash(f"rm -rf {self.project}"), "deny")
        self.assertIsNone(self.bash("rm -r build"))

    def test_protected_paths_and_patterns(self):
        secret_file = os.path.join(self.secret_dir, "file.md")
        self.assertEqual(self.run_guard({"tool_name": "Read", "tool_input": {"file_path": secret_file}}), "deny")
        self.assertEqual(self.run_guard({"tool_name": "Grep", "tool_input": {"pattern": "x", "path": self.secret_dir}}),
                         "deny")
        sibling = os.path.join(self.home, "private-archive-public")
        os.makedirs(sibling, exist_ok=True)
        self.assertIsNone(self.bash(f"ls {sibling}"))
        self.assertIsNone(self.bash("ls ~/private-archive-public"))
        self.assertEqual(self.bash("git diff --output=/tmp/x"), "ask")
        for cmd in ("cat ~/private-archive/file.md", "ls $HOME/private-archive", f"head {secret_file}",
                    f"cd {self.home} && cat private-archive/file.md", "curl localhost:1 # forbidden-service"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "deny")

    def test_malformed_input(self):
        self.assertEqual(self.run_guard(None, raw="{not json"), "error")
        self.assertEqual(self.run_guard(None, raw="[]"), "deny")
        self.assertEqual(self.run_guard(None, raw=json.dumps({"tool_name": "Bash"})), "deny")
        self.assertEqual(self.run_guard(None, raw=json.dumps({"tool_name": "Bash", "tool_input": {"command": 3}})),
                         "deny")
        self.assertEqual(self.bash("echo 'unterminated"), "ask")
        self.assertIsNone(self.run_guard({"tool_name": "WebSearch", "tool_input": {"query": "x"}}))

    def test_confidentiality_scan_on_commit_and_push(self):
        repo = os.path.join(self.root, "scan")
        os.makedirs(repo)
        sh(["git", "init", "-q", "-b", "main"], repo, self.env)
        sh(["git", "config", "user.email", "123+tester@users.noreply.github.com"], repo, self.env)
        sh(["git", "config", "user.name", "Tester"], repo, self.env)
        path = os.path.join(repo, "notes.md")
        with open(path, "w") as fh:
            fh.write("clean text\n")
        sh(["git", "add", "notes.md"], repo, self.env)
        self.assertIsNone(self.bash("git commit -m clean", cwd=repo))
        with open(path, "w") as fh:
            fh.write("remote git@github.com:someone/fixture.git\n")
        sh(["git", "add", "notes.md"], repo, self.env)
        self.assertIsNone(self.bash("git commit -m ssh-url", cwd=repo))
        for leak in ("host internal-hostname\n", f"contact {LEAK_EMAIL}\n", f"path {LEAK_HOME}\n",
                     f"{LEAK_TOKEN}\n"):
            with self.subTest(leak=leak):
                with open(path, "w") as fh:
                    fh.write(leak)
                sh(["git", "add", "notes.md"], repo, self.env)
                self.assertEqual(self.bash("git commit -m leak", cwd=repo), "deny")
        with open(path, "w") as fh:
            fh.write("clean text\n")
        sh(["git", "add", "notes.md"], repo, self.env)
        sh(["git", "commit", "-q", "-m", "Clean"], repo, self.env)
        self.assertEqual(self.bash("git push origin main", cwd=repo), "ask")
        with open(path, "w") as fh:
            fh.write(f"contact {LEAK_EMAIL}\n")
        sh(["git", "commit", "-q", "-am", "Leak"], repo, self.env)
        self.assertEqual(self.bash("git push origin main", cwd=repo), "deny")
        sh(["git", "config", "user.email", LEAK_EMAIL], repo, self.env)
        self.assertEqual(self.bash("git commit -m x", cwd=repo), "deny")

    # ---- regressions found during the Step 21 final validation

    def write_config(self, name, content, mode=0o600):
        path = os.path.join(self.root, name)
        with open(path, "w") as fh:
            fh.write(content)
        os.chmod(path, mode)
        return path

    def test_local_config_missing_keeps_builtin_protections(self):
        missing = os.path.join(self.root, "absent.json")
        bash = lambda c, cwd=None: self.run_guard({"tool_name": "Bash", "tool_input": {"command": c}}, cwd, config=missing)
        self.assertIsNone(bash("git status"))
        self.assertEqual(bash("cat ~/.ssh/id_ed25519"), "deny")
        self.assertEqual(bash("sudo id"), "deny")
        self.assertEqual(bash("git push upstream main", cwd=self.fork), "deny")
        repo = self.make_repo("missing-cfg")
        with open(os.path.join(repo, "a.md"), "w") as fh:
            fh.write("clean\n")
        sh(["git", "add", "a.md"], repo, self.env)
        self.assertEqual(bash("git commit -m clean", cwd=repo), "ask")

    def test_local_config_broken_blocks_everything(self):
        configs = [self.write_config("bad-json.json", "{not json"),
                   self.write_config("bad-type.json", json.dumps({"protected_paths": "~/x"})),
                   self.write_config("bad-regex.json", json.dumps({"denied_command_patterns": ["("]})),
                   self.write_config("unreadable.json", "{}", mode=0o000)]
        if os.access(configs[-1], os.R_OK):  # running as root: permissions are not enforced
            configs.pop()
        for cfg in configs:
            with self.subTest(cfg=os.path.basename(cfg)):
                run = lambda p: self.run_guard(p, config=cfg)
                res = subprocess.run([sys.executable, "-I", GUARD], capture_output=True, text=True,
                                     input=json.dumps({"cwd": self.project, "tool_name": "Bash",
                                                       "tool_input": {"command": "git status"}}),
                                     env={**self.env, "GUARD_LOCAL_CONFIG": cfg})
                self.assertIn('"deny"', res.stdout)
                self.assertNotIn("not json", res.stdout + res.stderr)
                self.assertEqual(run({"tool_name": "Read", "tool_input": {"file_path": os.path.join(self.project, "README.md")}}),
                                 "deny")
                self.assertEqual(run({"tool_name": "Write", "tool_input": {"file_path": cfg}}), "ask")

    def test_tamper_protection(self):
        hooks = os.path.dirname(GUARD)
        workspace = os.path.dirname(os.path.dirname(hooks))
        edit = lambda tool, path: self.run_guard({"tool_name": tool, "tool_input": {"file_path": path}}, cwd=workspace)
        self.assertEqual(edit("Edit", GUARD), "ask")
        self.assertEqual(edit("Write", os.path.join(workspace, ".claude", "settings.json")), "ask")
        self.assertEqual(edit("Edit", os.path.join(hooks, "guard.local.json")), "ask")
        self.assertEqual(edit("Read", os.path.join(hooks, "guard.local.json")), "ask")
        self.assertIsNone(edit("Read", GUARD))
        self.assertEqual(edit("Edit", os.path.join(self.home, ".claude", "settings.json")), "deny")
        for cmd in ("sed -i s/a/b/ .claude/hooks/guard.py", "cp /tmp/x .claude/settings.json", "chmod -R u+w .claude",
                    "git checkout -- .claude/hooks/guard.py", "cat .claude/hooks/guard.local.json",
                    "cd .claude/hooks && mv guard.py old.py", "python3 -c \"open('.claude/hooks/guard.py','w')\""):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd, cwd=workspace), "ask")
        for cmd in ("echo x > ~/.claude/settings.json", "> ~/.claude/settings.json echo x",
                    "cp x ~/.claude/settings.json"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd, cwd=workspace), "deny")
        for cmd in ("cat .claude/hooks/guard.py", "git diff .claude/settings.json", "ls -l .claude/hooks",
                    "python3 -m unittest discover -s .claude/hooks -v", "cat ~/.claude/settings.json"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd, cwd=workspace))

    def test_redirections_env_and_git_c_ask(self):
        for cmd in ("ls > out.txt", "git log >> log.txt", "ls &> out.txt", "echo x >&out.txt",
                    "git -c core.pager=less log", f"git -C {self.project} -c diff.external=x diff",
                    "GIT_EXTERNAL_DIFF=x git diff", "git --config-env=core.pager=X log"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "ask")
        for cmd in ("ls 2>/dev/null", "git status 2>&1", "echo x >&2", "TMPDIR=/tmp git status"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))
        self.assertEqual(self.bash("echo $(id); sudo ls"), "deny")
        self.assertEqual(self.bash("ls > out.txt; git push upstream main", cwd=self.fork), "deny")

    def make_repo(self, name):
        repo = os.path.join(self.root, name)
        os.makedirs(repo)
        sh(["git", "init", "-q", "-b", "main"], repo, self.env)
        sh(["git", "config", "user.email", "123+tester@users.noreply.github.com"], repo, self.env)
        sh(["git", "config", "user.name", "Tester"], repo, self.env)
        return repo

    def commit(self, repo, name, text, message="Change", env=None):
        with open(os.path.join(repo, name), "w") as fh:
            fh.write(text)
        sh(["git", "add", name], repo, self.env)
        sh(["git", "commit", "-q", "-m", message], repo, {**self.env, **(env or {})})

    def test_push_resolves_actual_remote_and_refs(self):
        repo = self.make_repo("push")
        self.commit(repo, "a.md", "clean\n", "Initial")
        sh(["git", "remote", "add", "origin", "git@github.com:someone/fixture.git"], repo, self.env)
        sh(["git", "remote", "add", "dag", "https://github.com/DagOnStar/fixture.git"], repo, self.env)
        sh(["git", "branch", "leak"], repo, self.env)
        sh(["git", "checkout", "-q", "leak"], repo, self.env)
        self.commit(repo, "b.md", f"contact {LEAK_EMAIL}\n")
        sh(["git", "checkout", "-q", "-b", "msgleak", "main"], repo, self.env)
        self.commit(repo, "c.md", "clean\n", "Mention internal-hostname")
        sh(["git", "checkout", "-q", "-b", "localfile", "main"], repo, self.env)
        self.commit(repo, "x.local.json", "{}\n")
        sh(["git", "checkout", "-q", "main"], repo, self.env)
        sh(["git", "tag", "-a", "v1", "-m", f"Release for {LEAK_EMAIL}"], repo, self.env)
        sh(["git", "tag", "lt", "leak"], repo, self.env)
        sh(["git", "tag", "-a", "v2", "-m", "Clean"], repo,
           {**self.env, "GIT_COMMITTER_EMAIL": LEAK_EMAIL})
        cases = {
            "git push": "ask",
            "git push origin main": "ask",
            "git push origin HEAD": "ask",
            "git push dag main": "deny",
            "git push --repo=dag": "deny",
            "git push origin main leak": "deny",
            "git push origin leak:refs/heads/other": "deny",
            "git push origin msgleak": "deny",
            "git push origin localfile": "deny",
            "git push origin v1": "deny",
            "git push origin refs/tags/lt": "deny",
            "git push origin v2": "deny",
            "git push origin nosuchbranch": "ask",
            "git push origin 'refs/heads/*:refs/heads/*'": "ask",
            "git push --tags origin": "ask",
            "git push -fu origin main": "deny",
            "git push git@github.com:someone/other.git main": "ask",
            "git push nosuchremote main": "ask",
        }
        for cmd, expected in cases.items():
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd, cwd=repo), expected)
        for key, value, cmd in (("branch.main.pushRemote", "dag", "git push"),
                                ("remote.pushDefault", "dag", "git push"),
                                ("branch.main.remote", "dag", "git push"),
                                ("url.https://github.com/DagOnStar/.insteadOf", "gh:", None)):
            with self.subTest(key=key):
                sh(["git", "config", key, value], repo, self.env)
                try:
                    if cmd is None:
                        sh(["git", "remote", "set-url", "origin", "gh:fixture.git"], repo, self.env)
                        cmd = "git push origin main"
                    self.assertEqual(self.bash(cmd, cwd=repo), "deny")
                finally:
                    sh(["git", "config", "--unset", key], repo, self.env)
                    sh(["git", "remote", "set-url", "origin", "git@github.com:someone/fixture.git"], repo, self.env)
        sh(["git", "config", "push.default", "matching"], repo, self.env)
        self.assertEqual(self.bash("git push origin", cwd=repo), "ask")
        sh(["git", "config", "--unset", "push.default"], repo, self.env)
        sh(["git", "checkout", "-q", "--detach"], repo, self.env)
        self.assertEqual(self.bash("git push", cwd=repo), "ask")
        sh(["git", "checkout", "-q", "main"], repo, self.env)

    def test_commit_rejects_local_files_and_message_leaks(self):
        repo = self.make_repo("commit-local")
        self.commit(repo, "a.md", "clean\n", "Initial")
        with open(os.path.join(repo, "settings.local.json"), "w") as fh:
            fh.write("{}\n")
        sh(["git", "add", "settings.local.json"], repo, self.env)
        self.assertEqual(self.bash("git commit -m add", cwd=repo), "deny")
        sh(["git", "rm", "-q", "--cached", "settings.local.json"], repo, self.env)
        with open(os.path.join(repo, "a.md"), "w") as fh:
            fh.write("still clean\n")
        sh(["git", "add", "a.md"], repo, self.env)
        self.assertEqual(self.bash(f"git commit -m 'ask {LEAK_EMAIL}'", cwd=repo), "deny")
        self.assertIsNone(self.bash("git commit -m 'Clean message'", cwd=repo))

    def test_coordination_exports_never_committed_or_pushed(self):
        repo = self.make_repo("exports-coordination")
        self.commit(repo, "a.md", "clean\n", "Initial")
        sh(["git", "remote", "add", "origin", "git@github.com:someone/fixture.git"], repo, self.env)
        os.makedirs(os.path.join(repo, "exports"))
        with open(os.path.join(repo, "exports", "review.md"), "w") as fh:
            fh.write("clean export\n")
        sh(["git", "add", "-f", "exports/review.md"], repo, self.env)
        commit = {"tool_name": "Bash", "tool_input": {"command": "git commit -m add"}}
        self.assertEqual(self.run_guard(commit, cwd=repo, project=repo), "deny")
        self.assertIsNone(self.run_guard(commit, cwd=repo), "exports/ is only reserved in the coordination repository")
        sh(["git", "commit", "-q", "-m", "Fixture commit made outside the guard"], repo, self.env)
        push = {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}}
        self.assertEqual(self.run_guard(push, cwd=repo, project=repo), "deny")

    def test_fork_messages_do_not_expose_absolute_paths(self):
        res = subprocess.run([sys.executable, "-I", GUARD], capture_output=True, text=True,
                             input=json.dumps({"cwd": self.fork, "tool_name": "Bash",
                                               "tool_input": {"command": "git commit -m x"}}),
                             env={**self.env, "GUARD_LOCAL_CONFIG": self.config})
        self.assertIn('"deny"', res.stdout)
        self.assertNotIn(self.root, res.stdout)


if __name__ == "__main__":
    unittest.main()
