"""Tests of scripts/reference_test.py and reference_guard.py with synthetic inputs.

No sudo, namespace, venv, upstream code or installed package is used, and the audit
hook is never installed. Guard rules are checked by passing synthetic audit events
to Guard.evaluate; no forbidden operation is attempted.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import environment_record  # noqa: E402
import reference_check  # noqa: E402
import reference_guard  # noqa: E402
import reference_test  # noqa: E402

OUTER = {"net": "net:[1]", "pid": "pid:[2]", "mnt": "mnt:[3]"}
INNER = {"net": "net:[4]", "pid": "pid:[5]", "mnt": "mnt:[6]"}
SPEC = {"uid": 1001, "gid": 65534, "outer_namespaces": OUTER}
STATUS = ("Name:\tpython\nUid:\t1001\t1001\t1001\t1001\nGid:\t65534\t65534\t65534\t65534\nGroups:\t\n"
          "CapInh:\t0000000000000000\nCapPrm:\t0000000000000000\nCapEff:\t0000000000000000\n"
          "CapBnd:\t0000000000000000\nCapAmb:\t0000000000000000\nNoNewPrivs:\t1\n")
NETDEV = "header\nheader\n    lo: 0 0\n"


def quiet(function, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out):
        return function(*args), out.getvalue()


class Isolation(unittest.TestCase):
    def test_expected_state_is_accepted(self):
        self.assertEqual(reference_guard.isolation_problems(SPEC, STATUS, NETDEV, INNER), [])

    def test_every_deviation_is_reported(self):
        cases = [("Uid:\t1001", "Uid:\t0"), ("Gid:\t65534", "Gid:\t118"), ("Groups:\t", "Groups:\t118"),
                 ("NoNewPrivs:\t1", "NoNewPrivs:\t0")]
        cases += [(f"{name}:\t0000000000000000", f"{name}:\t0000000000000001")
                  for name in reference_guard.CAPABILITY_SETS]
        cases += [(f"{name}:\t0000000000000000\n", "") for name in reference_guard.CAPABILITY_SETS]
        for old, new in cases:
            with self.subTest(new or old):
                status = STATUS.replace(old, new, 1)
                self.assertNotEqual(reference_guard.isolation_problems(SPEC, status, NETDEV, INNER), [])
        self.assertTrue(reference_guard.isolation_problems(SPEC, STATUS, NETDEV + "  eth0: 0 0\n", INNER))
        for name in OUTER:
            self.assertTrue(reference_guard.isolation_problems(SPEC, STATUS, NETDEV, {**INNER, name: OUTER[name]}))

    def test_failed_verification_runs_no_test_and_installs_no_hook(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "spec.json")
            with open(path, "w", encoding="utf-8") as stream:
                json.dump(SPEC, stream)
            with mock.patch.object(reference_guard, "read_isolation", return_value=["synthetic"]), \
                    mock.patch.object(sys, "addaudithook") as hook, \
                    mock.patch.object(reference_guard, "run_unittest") as runner:
                code, _ = quiet(reference_guard.main, [path])
        self.assertEqual(code, reference_guard.EXIT_ISOLATION)
        hook.assert_not_called()
        runner.assert_not_called()


class Command(unittest.TestCase):
    def command(self, uid=1001):
        return reference_test.isolated_command(uid, {"HOME": "/r/home"}, 120, "/v/bin/python", "/r/spec.json")

    def test_exact_argument_list(self):
        self.assertEqual(self.command(), [
            "/usr/bin/sudo", "-n", "--", "/usr/bin/unshare", "--net", "--pid", "--fork", "--kill-child",
            "--mount-proc", "--", "/usr/bin/sh", "-c", '/usr/sbin/ip link set dev lo up && exec "$@"', "sh",
            "/usr/bin/setpriv", "--reuid=1001", "--regid=65534", "--clear-groups", "--no-new-privs",
            "--inh-caps=-all", "--ambient-caps=-all", "--bounding-set=-all", "--", "/usr/bin/env", "-i",
            "HOME=/r/home", "/usr/bin/timeout", "--kill-after=10", "120", "/v/bin/python", "-I", "-B",
            reference_test.GUARD, "/r/spec.json"])

    def test_root_is_refused(self):
        with self.assertRaises(environment_record.RecordError):
            self.command(uid=0)

    def test_refused_outside_a_hosted_runner_before_anything(self):
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "", "RUNNER_ENVIRONMENT": ""}), \
                mock.patch.object(reference_test, "load") as load, \
                mock.patch.object(reference_test, "launch") as launch:
            code, output = quiet(reference_test.main, ["dagonstar-c5ae84a"])
        self.assertEqual(code, 1)
        self.assertIn("GitHub-hosted", output)
        load.assert_not_called()
        launch.assert_not_called()


class GuardRules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = os.path.realpath(tmp.name)
        os.mkdir(os.path.join(self.run_dir, "logs"))
        self.guard = reference_guard.Guard(
            {"run_dir": self.run_dir, "real_home": "/synthetic-home", "readable": ["/synthetic-home/venv"]})
        self.addCleanup(os.close, self.guard.log_fd)

    def test_denied_events(self):
        events = [("socket.connect", (None, ("192.0.2.1", 80))), ("socket.connect", (None, "/synthetic.sock")),
                  ("socket.getaddrinfo", ("host.invalid", 80)), ("socket.bind", (None, ("0.0.0.0", 0))),
                  ("socket.bind", (None, ("::1", 8080))), ("socket.bind", (None, "/synthetic.sock")),
                  ("socket.bind", (None, os.path.join(self.run_dir, "s.sock"))),
                  ("socket.bind", (None, b"\0synthetic-abstract")),
                  ("subprocess.Popen", ("bash", ["bash", "-n"], None, None)), ("os.system", ("true",)),
                  ("os.fork", ()), ("os.kill", (1, 9)), ("open", ("/synthetic-outside", "w", os.O_WRONLY)),
                  ("open", ("/synthetic-home/secret", "r", os.O_RDONLY))]
        for event, args in events:
            with self.subTest(event), self.assertRaises(PermissionError):
                self.guard.evaluate(event, args)
        self.assertEqual(self.guard.violations, len(events))

    def test_permitted_events(self):
        self.guard.evaluate("socket.bind", (None, ("::1", 0)))
        with open(os.path.join(self.run_dir, "logs", "guard.jsonl"), encoding="utf-8") as stream:
            self.assertEqual([json.loads(line) for line in stream], reference_test.EXPECTED_EVENTS)
        self.guard.evaluate("open", (os.path.join(self.run_dir, "x"), "w", os.O_WRONLY))
        self.guard.evaluate("open", ("/synthetic-home/venv/m.py", "r", os.O_RDONLY))
        self.assertEqual(self.guard.violations, 0)


class Synthetic(unittest.TestCase):
    class Case(unittest.TestCase):
        def test_pass(self):
            pass

        def test_fail(self):
            self.fail("synthetic")

        def test_skip(self):
            self.skipTest("synthetic")

        @unittest.expectedFailure
        def test_expected_failure(self):
            self.fail("synthetic")

        @unittest.expectedFailure
        def test_unexpected_success(self):
            pass

    def outcome(self, *names, ids=None):
        module = types.ModuleType("synthetic_r1")
        module.Case = self.Case
        selected = ids or [f"synthetic_r1.Case.{name}" for name in names]
        # id() reports the real module and qualified class name.
        self.Case.id = lambda case: "synthetic_r1.Case." + case._testMethodName
        self.addCleanup(delattr, self.Case, "id")
        with mock.patch.dict(sys.modules, {"synthetic_r1": module}):
            return quiet(reference_guard.run_unittest, selected)[0]

    def test_pass(self):
        self.assertEqual(self.outcome("test_pass")["problems"], [])

    def test_other_outcomes_are_rejected(self):
        for name, word in (("test_fail", "failures"), ("test_skip", "skipped"), ("test_absent", "errors"),
                           ("test_expected_failure", "expected failures"),
                           ("test_unexpected_success", "unexpected successes")):
            with self.subTest(name):
                self.assertIn(word, " ".join(self.outcome(name)["problems"]))
                self.doCleanups()

    def test_selection_by_class_does_not_match_its_identifiers(self):
        outcome = self.outcome(ids=["synthetic_r1.Case"])
        self.assertIn("differ from the selection", " ".join(outcome["problems"]))


class Pytest(unittest.TestCase):
    """The plugin driven by a stand-in pytest module; pytest itself is not needed."""

    IDS = ["tests/t.py::test_a", "tests/t.py::test_b"]

    def outcome(self, reports=(), collected=None, deselected=(), code=0, collect="passed", drop=None):
        item = lambda node: types.SimpleNamespace(nodeid=node)  # noqa: E731

        def main(args, plugins):
            plugin = plugins[0]
            plugin.pytest_collectreport(types.SimpleNamespace(outcome=collect, nodeid="tests/t.py"))
            plugin.pytest_deselected([item(n) for n in deselected])
            plugin.pytest_collection_finish(types.SimpleNamespace(items=[item(n) for n in collected or self.IDS]))
            for node in self.IDS:
                for when in ("setup", "call", "teardown"):
                    if (node, when) != drop:
                        plugin.pytest_runtest_logreport(
                            types.SimpleNamespace(nodeid=node, when=when, outcome="passed"))
            for report in reports:
                plugin.pytest_runtest_logreport(types.SimpleNamespace(**report))
            return code

        with mock.patch.dict(sys.modules, {"pytest": types.SimpleNamespace(main=main)}):
            return reference_guard.run_pytest(self.IDS, "/synthetic")

    def test_pass(self):
        outcome = self.outcome()
        self.assertEqual((outcome["problems"], outcome["executed"]), ([], self.IDS))

    def test_deviations_are_rejected(self):
        node = self.IDS[0]
        extra = dict(nodeid=node, when="call")
        cases = {
            "xfail": dict(reports=[dict(extra, outcome="skipped", wasxfail="x")]),
            "xpass": dict(reports=[dict(extra, outcome="passed", wasxfail="x")]),
            "skip": dict(reports=[dict(extra, outcome="skipped")]),
            "deselected": dict(deselected=["tests/t.py::test_c"]),
            "extra collected": dict(collected=self.IDS + ["tests/t.py::test_c"]),
            "missing phase": dict(drop=(node, "call")),
            "exit": dict(code=1),
            "collection": dict(collect="skipped"),
        }
        for label, arguments in cases.items():
            with self.subTest(label):
                self.assertTrue(self.outcome(**arguments)["problems"])


class Verdict(unittest.TestCase):
    IDS = ["a", "b"]

    BIND = reference_test.EXPECTED_EVENTS[0]

    def judge(self, code=0, executed=("a", "b"), problems=(), log=(BIND,),
              shim=None, report=True, isolation="verified"):
        with tempfile.TemporaryDirectory() as run:
            logs = os.path.join(run, "logs")
            os.mkdir(logs)
            if log is not None:
                with open(os.path.join(logs, "guard.jsonl"), "w", encoding="utf-8") as stream:
                    stream.writelines((e if isinstance(e, str) else json.dumps(e)) + "\n" for e in log)
            if shim:
                with open(os.path.join(logs, "shims.log"), "w", encoding="utf-8") as stream:
                    stream.write(shim + "\n")
            if report:
                with open(os.path.join(logs, "summary.json"), "w", encoding="utf-8") as stream:
                    json.dump({"isolation": isolation, "violations": 0,
                               "tests": {"executed": list(executed), "problems": list(problems)}}, stream)
            return reference_test.judge(code, self.IDS, run)

    def test_verdicts(self):
        self.assertEqual(self.judge(), [])
        for arguments in (dict(code=1), dict(executed=("a",)), dict(executed=("a", "b", "b")),
                          dict(problems=["x"]), dict(shim="curl"), dict(report=False),
                          dict(isolation=None)):
            with self.subTest(arguments=arguments):
                self.assertTrue(self.judge(**arguments))


    def test_guard_log_must_be_exactly_the_expected_bind(self):
        bind = self.BIND
        cases = {
            "missing": None, "empty": (), "twice": (bind, bind), "extra": (bind, dict(bind, verdict="blocked")),
            "verdict": (dict(bind, verdict="blocked"),), "event": (dict(bind, event="socket.connect"),),
            "address": (dict(bind, detail="('127.0.0.1', 0)"),), "port": (dict(bind, detail="('::1', 80)"),),
            "unix": (dict(bind, detail="'/synthetic.sock'"),), "extra field": (dict(bind, more=1),),
            "malformed": ("not json",), "not an object": ("[]",),
        }
        for label, log in cases.items():
            with self.subTest(label):
                self.assertIn("guard log", " ".join(self.judge(log=log)))


class Wiring(unittest.TestCase):
    """The parent flow with the launch, Git and venv operations replaced."""

    def run_flow(self, code, changed=False):
        with tempfile.TemporaryDirectory() as tmp:
            run = os.path.join(os.path.realpath(tmp), "run")
            os.mkdir(run)
            record, manifest = reference_check.load(ROOT, "dagonweb-baseline-efcf77b")
            ids = reference_test.selection(record)["ids"]
            seen = {}

            def launch(command, cwd):
                with open(command[-1], encoding="utf-8") as stream:
                    seen.update(json.load(stream), command=command, cwd=cwd)
                with open(os.path.join(run, "logs", "guard.jsonl"), "w", encoding="utf-8") as stream:
                    stream.write(json.dumps(reference_test.EXPECTED_EVENTS[0]) + "\n")
                with open(os.path.join(run, "logs", "summary.json"), "w", encoding="utf-8") as stream:
                    json.dump({"isolation": "verified", "violations": 0,
                               "tests": {"executed": ids, "problems": []}}, stream)
                return code

            patches = dict(require_hosted=mock.DEFAULT, inputs=mock.DEFAULT, source_copy=mock.DEFAULT,
                           summary=mock.DEFAULT, launch=mock.Mock(side_effect=launch),
                           scratch=mock.Mock(return_value=run), PROGRAMS=(),
                           venv_python=mock.Mock(return_value=os.path.abspath(__file__)),
                           venv_snapshot=mock.Mock(side_effect=["before", "after" if changed else "before"]),
                           forks_state=mock.Mock(return_value="clean"))
            with mock.patch.multiple(reference_test, **patches), \
                    mock.patch.object(record, "repositories", return_value={"DAGonWeb": {"head": "0" * 40}}):
                quiet(reference_test.run_tests, record, manifest)
            return seen

    def test_specification_and_command(self):
        seen = self.run_flow(0)
        self.assertEqual((seen["runner"], seen["gid"], seen["uid"]), ("pytest", 65534, os.getuid()))
        self.assertEqual(sorted(seen["origins"]), ["app", "dagon", "tests"])
        self.assertEqual(sorted(seen["outer_namespaces"]), ["mnt", "net", "pid"])
        self.assertEqual(seen["command"][0], "/usr/bin/sudo")

    def test_failure_or_changed_venv_is_rejected(self):
        for arguments in (dict(code=1), dict(code=0, changed=True)):
            with self.subTest(arguments=arguments), self.assertRaises(environment_record.RecordError):
                self.run_flow(**arguments)


class Selection(unittest.TestCase):
    def test_published_selection(self):
        with open(os.path.join(ROOT, reference_test.SELECTION), encoding="utf-8") as stream:
            data = json.load(stream)
        self.assertEqual(tuple(data), reference_check.ENVIRONMENTS)
        for env_id in data:
            self.assertEqual(reference_test.selection(reference_check.load(ROOT, env_id)[0]), data[env_id])
        counts = [len(entry["ids"]) for entry in data.values()]
        self.assertEqual(counts, [28, 18, 18])
        self.assertEqual(len({i for entry in data.values() for i in entry["ids"]}), 46)

    def test_run_layout(self):
        with tempfile.TemporaryDirectory() as run:
            reference_test.new_run(run)
            self.assertEqual(len(os.listdir(os.path.join(run, "shims"))), len(reference_test.SHIMS))
            self.assertEqual(sorted(os.listdir(os.path.join(run, "toolbox"))), ["bash", "sh"])
            env = reference_test.clean_environment(run)
        self.assertNotIn("GITHUB_TOKEN", env)
        self.assertEqual(env["PATH"], f"{run}/shims:{run}/toolbox")


if __name__ == "__main__":
    unittest.main()
