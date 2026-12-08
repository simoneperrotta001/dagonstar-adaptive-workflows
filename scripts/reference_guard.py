#!/usr/bin/env python3
"""Child side of Reference CI R1: isolation verification, audit guard and test runners.

Run as ``<venv>/bin/python -I -B reference_guard.py SPEC.json`` by reference_test.py,
after privileges have been dropped. Nothing here runs as root.

Before any test it verifies by inspection that the process has the expected
identity, no capability, no_new_privs and its own network, PID and mount
namespaces. It then installs a CPython audit hook and runs exactly the listed tests.

The audit guard is NOT a sandbox. It does not see native code (C extensions,
ctypes), and it is not a complete filesystem sandbox: it restricts writes and
reads under the home directory made through audited Python operations only, and
no filesystem isolation exists underneath it.
"""
import importlib
import importlib.util
import json
import os
import sys

EXIT_TESTS_FAILED = 1
EXIT_ORIGIN = 66
EXIT_ISOLATION = 67
EXIT_VIOLATION = 70

WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
LOOPBACK = ("127.0.0.1", "::1", "localhost")
NAMESPACES = ("net", "pid", "mnt")
CAPABILITY_SETS = ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")


# ---------------------------------------------------------------- isolation

def isolation_problems(spec, status, netdev, namespaces):
    """Compare /proc/self/status, /proc/self/net/dev and the namespace links with the specification."""
    fields = {key: value.split() for key, _, value in (line.partition(":") for line in status.splitlines())}
    problems = []
    for key, name in (("Uid", "uid"), ("Gid", "gid")):
        if spec[name] == 0 or fields.get(key) != [str(spec[name])] * 4:
            problems.append(f"unexpected {key}: {fields.get(key)}")
    if fields.get("Groups") != []:
        problems.append(f"supplementary groups: {fields.get('Groups')}")
    for key in CAPABILITY_SETS:
        value = fields.get(key)
        if not value or int(value[0], 16) != 0:
            problems.append(f"{key} is not empty: {value}")
    if fields.get("NoNewPrivs") != ["1"]:
        problems.append("no_new_privs is not set")
    interfaces = [line.split(":", 1)[0].strip() for line in netdev.splitlines()[2:]]
    if interfaces != ["lo"]:
        problems.append(f"network interfaces: {interfaces}")
    for name in NAMESPACES:
        outer = spec["outer_namespaces"].get(name)
        if not outer or not namespaces.get(name) or namespaces[name] == outer:
            problems.append(f"the {name} namespace is not separate")
    return problems


def read_isolation(spec):
    with open("/proc/self/status", encoding="utf-8") as stream:
        status = stream.read()
    with open("/proc/self/net/dev", encoding="utf-8") as stream:
        netdev = stream.read()
    namespaces = {name: os.readlink(f"/proc/self/ns/{name}") for name in NAMESPACES}
    return isolation_problems(spec, status, netdev, namespaces)


# ---------------------------------------------------------------- audit guard

def inside(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


class Guard:
    def __init__(self, spec):
        self.run_dir = os.path.realpath(spec["run_dir"])
        self.real_home = os.path.realpath(spec["real_home"])
        self.readable = [os.path.realpath(p) for p in spec["readable"]] + [self.run_dir]
        self.violations = 0
        self.log_fd = os.open(os.path.join(self.run_dir, "logs", "guard.jsonl"),
                              os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)

    def record(self, verdict, event, detail):
        line = json.dumps({"verdict": verdict, "event": event, "detail": detail[:300]}) + "\n"
        os.write(self.log_fd, line.encode("utf-8", "replace"))

    def deny(self, event, detail):
        self.violations += 1
        self.record("blocked", event, detail)
        raise PermissionError("test guard blocked %s: %s" % (event, detail[:200]))

    def resolve(self, path, dir_fd=-1, follow=True):
        path = os.fsdecode(path)
        if not os.path.isabs(path) and isinstance(dir_fd, int) and dir_fd >= 0:
            path = os.path.join(os.readlink("/proc/self/fd/%d" % dir_fd), path)
        path = os.path.abspath(path)
        if follow:
            return os.path.realpath(path)
        parent, name = os.path.split(path)
        return os.path.join(os.path.realpath(parent), name)

    def writable(self, event, path, dir_fd=-1, follow=True):
        if isinstance(path, int):
            return
        target = self.resolve(path, dir_fd, follow)
        if not (inside(target, self.run_dir) or target == "/dev/null"):
            self.deny(event, target)

    def hook(self, event, args):
        try:
            self.evaluate(event, args)
        except PermissionError:
            raise
        except Exception as error:  # fail closed and count it, even if the caller swallows it
            self.deny(event, "guard could not evaluate: %r" % error)

    def evaluate(self, event, args):
        if event == "open":
            path, mode, flags = args
            if isinstance(path, int):
                return
            writing = bool(flags & WRITE_FLAGS) if isinstance(flags, int) else any(c in (mode or "") for c in "wax+")
            if writing:
                self.writable(event, path)
            else:
                target = self.resolve(path)
                if inside(target, self.real_home) and not any(inside(target, r) for r in self.readable):
                    self.deny("open-read-home", target)
        elif event == "os.mkdir":
            path, _mode, dir_fd = args
            if not os.path.isdir(self.resolve(path, dir_fd)):  # mkdir of an existing directory has no effect
                self.writable(event, path, dir_fd)
        elif event in ("os.remove", "os.rmdir"):
            self.writable(event, args[0], args[1], follow=False)
        elif event == "shutil.rmtree":
            self.writable(event, args[0], follow=False)
        elif event == "os.rename":
            self.writable(event, args[0], args[2], follow=False)
            self.writable(event, args[1], args[3], follow=False)
        elif event in ("os.symlink", "os.link"):
            self.writable(event, args[1], args[-1], follow=False)
            if event == "os.link":
                self.writable(event, args[0], args[2])
        elif event in ("os.chmod", "os.chown", "os.utime"):
            self.writable(event, args[0], args[-1])
        elif event == "os.truncate":
            self.writable(event, args[0])
        elif event == "sqlite3.connect":
            if os.fsdecode(args[0]) != ":memory:":
                self.writable(event, args[0])
        elif event == "socket.connect":
            self.deny(event, repr(args[1]))
        elif event == "socket.bind":
            address = args[1]
            if isinstance(address, tuple) and address[0] in LOOPBACK and address[1] == 0:
                self.record("allowed-loopback-ephemeral", event, repr(address))
                return
            self.deny(event, repr(address))  # Unix sockets included, wherever they are
        elif event in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
                       "socket.getnameinfo", "socket.sendto", "socket.sendmsg"):
            self.deny(event, repr(args[:2]))
        elif event in ("subprocess.Popen", "os.posix_spawn", "os.system", "os.exec", "os.spawn", "os.fork",
                       "os.forkpty", "pty.spawn", "os.kill", "os.killpg"):
            self.deny(event, repr(args[:2]))


def check_origins(spec):
    """Resolve top-level packages without executing them."""
    found = {}
    for package, root in spec.get("origins", {}).items():
        module = importlib.util.find_spec(package)
        origin = os.path.realpath(module.origin) if module and module.origin else ""
        if module and not module.origin and module.submodule_search_locations:
            origin = os.path.realpath(list(module.submodule_search_locations)[0])
        found[package] = origin
        if not origin or not inside(origin, os.path.realpath(root)):
            print("ORIGIN MISMATCH %s: %r is not under %s" % (package, origin, root))
            return found, False
    return found, True


# ---------------------------------------------------------------- test runners
# Both return what ran and every deviation. A pass requires the executed identifiers
# to equal the requested ones, each passing once, and no other kind of outcome.

def run_unittest(ids):
    import unittest

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            executed.append(test.id())
            super().startTest(test)

        def addSuccess(self, test):
            passed.append(test.id())
            super().addSuccess(test)

    executed, passed = [], []
    suite = unittest.defaultTestLoader.loadTestsFromNames(ids)
    result = unittest.TextTestRunner(verbosity=2, stream=sys.stdout, resultclass=Result).run(suite)
    problems = [f"{len(found)} {label}" for label, found in (
        ("failures", result.failures), ("errors", result.errors), ("skipped", result.skipped),
        ("expected failures", result.expectedFailures),
        ("unexpected successes", result.unexpectedSuccesses)) if found]
    if sorted(executed) != sorted(ids):
        problems.append("the executed tests differ from the selection")
    if sorted(passed) != sorted(ids):
        problems.append("not every selected test passed exactly once")
    return {"requested": list(ids), "executed": executed, "problems": problems}


class PytestRecorder:
    """Pytest plugin: collection, deselection and every phase report."""

    def __init__(self):
        self.collected, self.deselected, self.reports, self.collect_problems = [], [], [], []

    def pytest_deselected(self, items):
        self.deselected += [item.nodeid for item in items]

    def pytest_collection_finish(self, session):
        self.collected = [item.nodeid for item in session.items]

    def pytest_collectreport(self, report):
        if report.outcome != "passed":
            self.collect_problems.append(f"collection {report.outcome}: {report.nodeid}")

    def pytest_runtest_logreport(self, report):
        self.reports.append((report.nodeid, report.when, report.outcome, hasattr(report, "wasxfail")))

    def judge(self, ids, code):
        problems = list(self.collect_problems)
        if code != 0:
            problems.append(f"pytest exit {code}")
        if self.deselected:
            problems.append(f"deselected: {self.deselected}")
        if sorted(self.collected) != sorted(ids):
            problems.append("the collected tests differ from the selection")
        problems += [f"xfail or xpass: {node}" for node, _, _, xfail in self.reports if xfail]
        problems += [f"{outcome} in {when}: {node}" for node, when, outcome, _ in self.reports if outcome != "passed"]
        expected = sorted((node, when) for node in ids for when in ("setup", "call", "teardown"))
        if sorted((node, when) for node, when, _, _ in self.reports) != expected:
            problems.append("the executed tests or their phases differ from the selection")
        executed = [node for node, when, _, _ in self.reports if when == "call"]
        return {"requested": list(ids), "executed": executed, "problems": problems}


def run_pytest(ids, run_dir):
    import pytest

    recorder = PytestRecorder()
    code = pytest.main(["-v", "-p", "no:cacheprovider", "--basetemp", os.path.join(run_dir, "tmp", "pytest"),
                        "--rootdir", os.getcwd(), "-c", os.path.join(os.getcwd(), "pyproject.toml"),
                        "--confcutdir", os.getcwd(), *ids], plugins=[recorder])
    return recorder.judge(ids, int(code))


def main(argv=None):
    with open((argv or sys.argv[1:])[0], encoding="utf-8") as stream:
        spec = json.load(stream)
    problems = read_isolation(spec)
    if problems:
        print("isolation verification failed; no test is run:\n  " + "\n  ".join(problems), flush=True)
        return EXIT_ISOLATION
    print("isolation verified: identity, groups, capabilities, no_new_privs, network, PID and mount namespaces",
          flush=True)
    guard = Guard(spec)
    sys.path[:0] = spec["sys_path"]
    sys.addaudithook(guard.hook)

    origins, ok = check_origins(spec)
    summary = {"isolation": "verified", "origins": origins}
    code = 0 if ok else EXIT_ORIGIN
    if ok:
        runner = spec["runner"]
        if runner not in ("unittest", "pytest"):
            raise SystemExit("unknown runner %r" % runner)
        outcome = run_unittest(spec["ids"]) if runner == "unittest" else run_pytest(spec["ids"], guard.run_dir)
        summary["tests"] = outcome
        code = EXIT_TESTS_FAILED if outcome["problems"] else 0
    # A violation fails the run even when the code under test swallowed the exception.
    if guard.violations:
        code = EXIT_VIOLATION
    summary["violations"] = guard.violations
    with open(os.path.join(guard.run_dir, "logs", "summary.json"), "w", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)
    sys.stdout.flush()
    return code


if __name__ == "__main__":
    sys.exit(main())
