#!/usr/bin/env python3
"""Selected upstream tests on a reconstructed reference environment (Reference CI, R1).

  reference_test.py ENV

Runs the identifiers of environments/reference-tests.json for ENV with the venv
built by reference_check.py, from a ``git archive`` copy of the pinned commit.
It refuses to run outside a GitHub-hosted Actions runner.

The tests run in new network, PID and mount namespaces, as the runner user with
an unprivileged group, no supplementary group, no capability and no_new_privs.
Only system programs run as root, to create the namespaces and drop privileges.
There is no fallback without isolation. The filesystem is not isolated.

This is not full upstream coverage, functional validation or a scientific baseline.
"""
import argparse
import io
import json
import os
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)  # sibling modules, also under python -I

import environment_spec  # noqa: E402
from environment_record import RecordError, need  # noqa: E402
from reference_check import (PY, SNAPSHOT, base_env, checked, forks_state, inputs, load,  # noqa: E402
                             require_hosted, scratch, summary, venv_python)
from reference_guard import NAMESPACES  # noqa: E402

SELECTION = "environments/reference-tests.json"
GUARD = os.path.join(HERE, "reference_guard.py")
# Fixed, not the caller's group: the primary group of a runner user may grant access to services.
UNPRIVILEGED_GID = 65534

SUDO, UNSHARE, SH = "/usr/bin/sudo", "/usr/bin/unshare", "/usr/bin/sh"
IP, SETPRIV, ENV_, TIMEOUT = "/usr/sbin/ip", "/usr/bin/setpriv", "/usr/bin/env", "/usr/bin/timeout"
PROGRAMS = (SUDO, UNSHARE, SH, IP, SETPRIV, ENV_, TIMEOUT)
# The only shell text run as root. It is constant: every value is a positional argument.
BOOTSTRAP = f'{IP} link set dev lo up && exec "$@"'

SHIMS = ("curl", "wget", "ssh", "scp", "sftp", "rsync", "ssh-keygen", "ssh-keyscan", "docker", "kubectl",
         "podman", "apptainer", "singularity", "nomad", "sbatch", "squeue", "scancel", "sinfo", "sacct",
         "scontrol", "srun", "salloc", "mpirun", "systemctl", "ip", "ifconfig", "sudo", "pip", "pip3")
SHIM_EXIT = 97
TOOLS = {"bash": "/usr/bin/bash", "sh": "/usr/bin/sh"}
DOCKER_SOCKET = "/nonexistent/dagon-harness/docker.sock"
# The whole guard log of each of the three groups in the Phase 4 run.
EXPECTED_EVENTS = [{"verdict": "allowed-loopback-ephemeral", "event": "socket.bind", "detail": "('::1', 0)"}]


def selection(record):
    entry = record.json(SELECTION)[record.env_id]
    need(set(entry) == {"repository", "exclude", "runner", "timeout_seconds", "ids"}, "unexpected selection keys")
    need(entry["runner"] in ("unittest", "pytest"), "unknown runner")
    need(entry["ids"] and len(set(entry["ids"])) == len(entry["ids"]), "the selection is empty or has duplicates")
    need(type(entry["timeout_seconds"]) is int and 0 < entry["timeout_seconds"] <= 300, "unexpected timeout")
    return entry


def new_run(directory):
    """Run layout and command shims inside an empty directory."""
    for name in ("logs", "tmp", "scratch", "src", "toolbox", "shims", "home/.local/bin",
                 "xdg/config", "xdg/cache", "xdg/data", "xdg/state", "xdg/runtime"):
        os.makedirs(os.path.join(directory, name))
    os.chmod(os.path.join(directory, "xdg/runtime"), 0o700)
    shim_log = os.path.join(directory, "logs", "shims.log")
    for name in SHIMS:
        text = ("#!/bin/sh\n"
                "printf '%%s\\t%%s\\n' '%s' \"$*\" >> '%s'\n"
                "echo 'test harness: unexpected command %s' >&2\n"
                "exit %d\n") % (name, shim_log, name, SHIM_EXIT)
        # The launcher header of DAGonStar prepends $HOME/.local/bin to PATH.
        for parent in ("shims", "home/.local/bin"):
            path = os.path.join(directory, parent, name)
            with open(path, "x", encoding="utf-8") as stream:
                stream.write(text)
            os.chmod(path, 0o755)
    for name, target in TOOLS.items():
        os.symlink(target, os.path.join(directory, "toolbox", name))


def clean_environment(run):
    """Build the environment from nothing; no variable of the caller is copied."""
    closed = "http://127.0.0.1:0"
    env = {
        "PATH": f"{run}/shims:{run}/toolbox",
        "HOME": f"{run}/home", "USER": "harness", "LOGNAME": "harness", "LANG": "C.UTF-8", "TMPDIR": f"{run}/tmp",
        "XDG_CONFIG_HOME": f"{run}/xdg/config", "XDG_CACHE_HOME": f"{run}/xdg/cache",
        "XDG_DATA_HOME": f"{run}/xdg/data", "XDG_STATE_HOME": f"{run}/xdg/state",
        "XDG_RUNTIME_DIR": f"{run}/xdg/runtime",
        "SCRATCH_DIR": f"{run}/scratch", "DAGON_INI_PATH": f"{run}/scratch/dagon.ini",
        "DATABASE_URL": "sqlite:///:memory:", "REDIS_URL": "redis://127.0.0.1:0/0",
        "DOCKER_HOST": "unix://" + DOCKER_SOCKET, "DOCKER_CONFIG": f"{run}/home/absent-docker",
        "KUBECONFIG": f"{run}/home/absent-kubeconfig", "SLURM_CONF": f"{run}/home/absent-slurm.conf",
        "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy"):
        env[name] = closed
    return env


def isolated_command(uid, env, timeout, python, spec_file):
    """sudo -> unshare -> sh (bring up lo) -> setpriv -> env -i -> timeout -> venv Python."""
    need(type(uid) is int and uid > 0, "the tests must run as a non-root user")
    need(os.path.isabs(python) and os.path.isabs(spec_file), "relative path in the isolated command")
    need(all(name.isidentifier() for name in env), "unexpected environment variable name")
    return [SUDO, "-n", "--",
            UNSHARE, "--net", "--pid", "--fork", "--kill-child", "--mount-proc", "--",
            SH, "-c", BOOTSTRAP, "sh",
            SETPRIV, f"--reuid={uid}", f"--regid={UNPRIVILEGED_GID}", "--clear-groups", "--no-new-privs",
            "--inh-caps=-all", "--ambient-caps=-all", "--bounding-set=-all", "--",
            ENV_, "-i", *(f"{name}={value}" for name, value in env.items()),
            TIMEOUT, "--kill-after=10", str(timeout), python, "-I", "-B", GUARD, spec_file]


def launch(command, cwd):
    """Start the isolated tests; their output goes directly to the job log."""
    sys.stdout.flush()
    return subprocess.run(command, cwd=cwd, env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL).returncode


def source_copy(record, repository, commit, exclude, destination):
    """Extract a pinned commit with ``git archive``; the checkout is only read."""
    done = environment_spec.git(record.path(repository), "archive", "--format=tar", commit, "--", ".",
                                *(f":(exclude){path}" for path in exclude))
    need(done.returncode == 0, f"git archive of {repository} failed")
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tar:
        tar.extractall(destination, filter="data")


def venv_snapshot(record, home):
    return checked("venv snapshot", [PY, "-I", "-B", "-c", SNAPSHOT, record.path(record.spec["venv"])],
                   record.root, base_env(home), show=False)


def lines(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as stream:
        return stream.read().splitlines()


def judge(code, ids, run):
    """Every reason to reject the run, from the exit status and the files it left."""
    logs = os.path.join(run, "logs")
    problems = [f"exit status {code}"] if code else []
    problems += [f"shim call: {line}" for line in lines(os.path.join(logs, "shims.log"))]
    guard_log = lines(os.path.join(logs, "guard.jsonl"))  # a missing log has no events
    try:
        events = [json.loads(line) for line in guard_log]
    except ValueError:
        events = None
    if events != EXPECTED_EVENTS:
        problems.append(f"the guard log is not exactly the expected loopback bind: {guard_log}")
    report = os.path.join(logs, "summary.json")
    if not os.path.exists(report):
        return problems + ["no summary: the tests did not report"]
    with open(report, encoding="utf-8") as stream:
        result = json.load(stream)
    tests = result.get("tests") or {}
    if result.get("isolation") != "verified":
        problems.append("isolation was not verified")
    if result.get("violations") != 0:
        problems.append("guard violations")
    if sorted(tests.get("executed", [])) != sorted(ids):
        problems.append("the executed identifiers differ from the selection")
    return problems + tests.get("problems", ["no test outcome"])


def run_tests(record, manifest):
    require_hosted()
    inputs(record, manifest)  # declarations and checkouts at the recorded commits
    entry = selection(record)
    for program in PROGRAMS:
        need(os.path.isfile(program), f"{program} is missing")
    venv = record.path(record.spec["venv"])
    need(os.path.isfile(venv_python(record)), "the reconstructed venv is missing")

    run = scratch()
    new_run(run)
    source = os.path.join(run, "src")
    repository = entry["repository"]
    source_copy(record, repository, record.repositories()[repository]["head"], entry["exclude"], source)

    origins = {"dagon": f"{venv}/lib/python3.12/site-packages", "tests": source}
    if repository == "DAGonWeb":
        origins["app"] = source
    spec = {"runner": entry["runner"], "ids": entry["ids"], "sys_path": [source], "origins": origins,
            "run_dir": run, "real_home": os.path.expanduser("~"), "readable": [venv, GUARD],
            "uid": os.getuid(), "gid": UNPRIVILEGED_GID,
            "outer_namespaces": {name: os.readlink(f"/proc/self/ns/{name}") for name in NAMESPACES}}
    spec_file = os.path.join(run, "logs", "spec.json")
    with open(spec_file, "x", encoding="utf-8") as stream:
        json.dump(spec, stream, indent=2)
    command = isolated_command(spec["uid"], clean_environment(run), entry["timeout_seconds"],
                               venv_python(record), spec_file)

    venv_before, forks_before = venv_snapshot(record, run), forks_state(record)
    code = launch(command, source)
    problems = judge(code, entry["ids"], run)
    if venv_snapshot(record, run) != venv_before:
        problems.append("the venv changed")
    if forks_state(record) != forks_before:
        problems.append("the forks changed")
    print("--- guard log", *lines(os.path.join(run, "logs", "guard.jsonl")), sep="\n", flush=True)
    need(not problems, "the test run is rejected: " + "; ".join(problems))
    summary(f"{record.env_id}: {len(entry['ids'])} selected upstream tests passed in isolation")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="reference_test.py",
                                     description="Run the selected upstream tests (Reference CI, R1).")
    parser.add_argument("--root", default=os.path.dirname(HERE), help=argparse.SUPPRESS)
    parser.add_argument("environment")
    args = parser.parse_args(argv)
    try:
        require_hosted()
        run_tests(*load(args.root, args.environment))
    except (RecordError, KeyError, ValueError, OSError) as exc:
        print(f"reference_test.py: error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
