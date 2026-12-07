#!/usr/bin/env python3
"""Reconstruction of a reference environment on a GitHub-hosted runner (Reference CI, R0).

Rebuilds environment A, B or C from its recorded specifications and
constraints and compares the result with its provenance manifest:

  inputs ENV       static: declarations, manifest, constraints and checkouts
  install ENV      verify the platform, create a venv, install with the constraints
  consistency ENV  installation report, manifest and installed metadata agree
  provenance ENV   installed files against the DAGonStar commit and the Fabric3 archive
  smoke ENV        imports, signature contract, versions and --help; no test

All commands except inputs refuse to run outside a GitHub-hosted Actions
runner. This guards against accidental local use; it is not a security control.

environment_record.py is reused unchanged: only the venv and evidence
locations of the loaded specification are redirected, in memory, to run-specific
paths. Recorded files are never written. The embedded programs are taken from
the installation and smoke scripts used for the original environments.
SHA-256 of locally built wheels are not compared.

This establishes neither binary reproducibility nor functional validation.
"""
import argparse
import io
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)  # sibling modules, also under python -I

import environment_record  # noqa: E402
import environment_spec  # noqa: E402
from environment_record import RecordError, need, sha256  # noqa: E402

ENVIRONMENTS = ("dagonstar-c5ae84a", "dagonweb-baseline-efcf77b", "dagonweb-integrated-c5ae84a")
PY = "/usr/bin/python3.12"
OS_RELEASE = ("ubuntu", "24.04")  # the runner label of the workflow
VENV_ROOT = "venvs/reference-ci"
WORK_ROOT = "exports/evidence/reference-ci"
INDEX_URL = "https://pypi.org/simple"
MAX_ARCHIVE_BYTES = 1_000_000
PROXY_PORT = 9

STANDALONE_MODULES = ("dagon", "dagon.web", "dagon.fair", "dagon.iot", "dagon.agentic", "dagon.meta", "dagon.stager",
                      "dagon.platform_support", "docker", "kubernetes", "paramiko", "requests")
APPLICATION_MODULES = (
    "flask", "flask_sqlalchemy", "flask_migrate", "flask_login", "flask_wtf", "wtforms", "werkzeug", "dotenv",
    "pymysql", "psycopg2", "gunicorn", "networkx", "netCDF4", "email_validator", "requests", "paramiko", "redis",
    "rq", "pytest", "fakeredis", "cryptography", "docker", "kubernetes", "dagon", "dagon.web", "dagon.fair",
    "dagon.iot", "dagon.agentic", "dagon.meta", "dagon.stager", "dagon.platform_support")
RUNNERS = ("dagon-agent-runner", "dagon-iot-runner", "dagon-meta-runner")

# ---------------------------------------------------------------- embedded programs

PLATFORM_PROBE = """\
import json, os, platform, sys
print(json.dumps({"implementation": sys.implementation.name, "python": platform.python_version(),
                  "system": platform.system(), "machine": platform.machine(),
                  "libc": os.confstr("CS_GNU_LIBC_VERSION")}))
"""

INTERPRETER_CHECK = """\
import os, site, sys, sysconfig
py = sys.argv[1]
with open(os.path.join(sys.prefix, "pyvenv.cfg"), encoding="utf-8") as fh:
    cfg = dict(line.split(" = ", 1) for line in fh.read().splitlines() if " = " in line)
purelib = sysconfig.get_path("purelib")
allowed = {"/usr/lib/python312.zip", "/usr/lib/python3.12", "/usr/lib/python3.12/lib-dynload", purelib}
checks = {
    "cpython_3_12_3": sys.implementation.name == "cpython" and sys.version_info[:3] == (3, 12, 3),
    "pyvenv_version": cfg.get("version") == "3.12.3",
    "pyvenv_home": cfg.get("home") == os.path.dirname(py),
    "pyvenv_executable": os.path.realpath(cfg.get("executable", "")) == os.path.realpath(py),
    "include_system_site_packages_false": cfg.get("include-system-site-packages") == "false",
    "in_venv": sys.prefix != sys.base_prefix and sys.base_prefix == "/usr",
    "user_site_disabled": site.ENABLE_USER_SITE is False,
    "purelib_in_venv": purelib.startswith(sys.prefix + os.sep),
    "sys_path_only_stdlib_and_venv": set(p for p in sys.path if p) <= allowed,
}
for key, ok in checks.items():
    print(f"{key} {'ok' if ok else 'FAILED'}")
sys.exit(0 if all(checks.values()) else 1)
"""

LOCATIONS = """\
import collections, importlib.metadata as md, os, re, sys, sysconfig
purelib = os.path.realpath(sysconfig.get_path("purelib"))
names, outside = collections.Counter(), []
for dist in md.distributions():
    name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
    names[name] += 1
    if os.path.realpath(str(dist.locate_file(""))) != purelib:
        outside.append(name)
duplicates = sorted(n for n, c in names.items() if c > 1)
print(f"distributions={sum(names.values())} outside_venv={len(outside)} duplicates={len(duplicates)}")
for n in outside + duplicates:
    print("problem", n)
ok = names["dagonstar"] == 1 and names["fabric3"] == 1 and md.version("fabric3") == "1.10.2.post3" and md.version("paramiko") == "3.4.1"
sys.exit(0 if ok and not outside and not duplicates else 1)
"""

DAGONSTAR_PROVENANCE = """\
import configparser, hashlib, importlib.metadata as md, json, os, posixpath, subprocess, sys
expected = sys.argv[1]
def git(*args):
    return subprocess.run(["git", "-C", "dagonstar", *args], check=True, capture_output=True, text=True).stdout
dist = next(d for d in md.distributions() if d.metadata["Name"].lower() == "dagonstar")
url = json.loads(dist.read_text("direct_url.json"))
vcs = url.get("vcs_info", {})
assert url.get("url") == "https://github.com/DagOnStar/dagonstar.git", "unexpected source URL"
assert vcs.get("vcs") == "git" and vcs.get("commit_id") == expected, "commit_id mismatch"
print("commit_id", vcs["commit_id"])
print("requested_revision", vcs.get("requested_revision"))
print(dist.read_text("WHEEL").strip())
cfg = configparser.ConfigParser()
cfg.read_string(git("show", f"{expected}:setup.cfg"))
assert set(cfg.sections()) == {"metadata", "options", "options.extras_require", "options.entry_points"}, "setup.cfg sections changed"
assert set(cfg["options"]) == {"packages", "python_requires", "install_requires"}, "setup.cfg options changed"
listed = git("ls-tree", "--name-only", expected).split()
assert "MANIFEST.in" not in listed and "setup.py" not in listed, "additional packaging configuration"
assert "[project]" not in git("show", f"{expected}:pyproject.toml"), "pyproject [project] table present"
package_dirs = {p.replace(".", "/") for p in cfg["options"]["packages"].split()}
tree = {}
for line in git("ls-tree", "-r", expected, "dagon/").splitlines():
    meta, path = line.split("\\t", 1)
    tree[path] = meta.split()[2]
expected_files = {p for p in tree if p.endswith(".py") and posixpath.dirname(p) in package_dirs}
installed = {}
for f in dist.files:
    p = str(f)
    if p.startswith("dagon/") and "/__pycache__/" not in p and not p.endswith(".pyc"):
        data = f.locate().read_bytes()
        installed[p] = hashlib.sha1(b"blob %d\\0" % len(data) + data).hexdigest()
not_packaged = sorted(set(tree) - expected_files)
missing = sorted(expected_files - set(installed))
extra = sorted(set(installed) - expected_files)
differing = sorted(p for p in expected_files & set(installed) if tree[p] != installed[p])
print(f"tracked={len(tree)} expected={len(expected_files)} installed={len(installed)} "
      f"not_packaged_by_metadata={len(not_packaged)} missing={len(missing)} extra={len(extra)} differing={len(differing)}")
for label, paths in (("not_packaged_by_metadata", not_packaged), ("missing", missing), ("extra", extra), ("differing", differing)):
    for p in paths:
        print(label, p)
scripts = sorted(ep.name for ep in dist.entry_points if ep.group == "console_scripts")
absent = [s for s in scripts if not os.path.isfile(os.path.join(sys.prefix, "bin", s))]
print("console_scripts", " ".join(scripts), "absent", len(absent))
sys.exit(1 if missing or extra or differing or absent else 0)
"""

FABRIC3_PROVENANCE = """\
import hashlib, importlib.metadata as md, json, sys, tarfile
archive, url, sha = sys.argv[1:4]
assert hashlib.sha256(open(archive, "rb").read()).hexdigest() == sha, "archive hash mismatch"
dist = md.distribution("fabric3")
direct = json.loads(dist.read_text("direct_url.json"))
assert direct.get("url") == url and direct.get("archive_info", {}).get("hashes") == {"sha256": sha}, "unexpected direct URL"
print(dist.read_text("WHEEL").strip())
with tarfile.open(archive, "r:gz") as tar:
    source = {m.name.split("/", 1)[1]: tar.extractfile(m).read() for m in tar.getmembers()
              if m.isfile() and "/" in m.name}
packages = ("fabric/", "fabfile/")
expected = {p: d for p, d in source.items() if p.startswith(packages) and p.endswith(".py")}
installed = {str(f): f.locate().read_bytes() for f in dist.files if str(f).startswith(packages) and str(f).endswith(".py")}
tops = sorted({str(f).split("/")[0] for f in dist.files
               if not str(f).startswith("..") and not str(f).split("/")[0].endswith(".dist-info")})
missing = sorted(set(expected) - set(installed)); extra = sorted(set(installed) - set(expected))
differing = sorted(p for p in set(expected) & set(installed) if expected[p] != installed[p])
print(f"expected={len(expected)} installed={len(installed)} missing={len(missing)} extra={len(extra)} differing={len(differing)}")
print("top_level", " ".join(tops))
for label, paths in (("missing", missing), ("extra", extra), ("differing", differing)):
    for p in paths:
        print(label, p)
sys.exit(1 if missing or extra or differing or tops != ["fabfile", "fabric"] else 0)
"""

SNAPSHOT = """\
import hashlib, json, os, stat, sys
root = sys.argv[1]
entries = []
def error(exc):
    raise exc
for base, dirs, files in os.walk(root, followlinks=False, onerror=error):
    for name in dirs + files:
        path = os.path.join(base, name)
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            kind, value = "link", os.readlink(path)
        elif stat.S_ISREG(mode):
            with open(path, "rb") as fh:
                kind, value = "file", hashlib.file_digest(fh, "sha256").hexdigest()
        elif stat.S_ISDIR(mode):
            kind, value = "dir", "-"
        else:
            kind, value = "other", oct(mode)
        entries.append((os.path.relpath(path, root), kind, value))
for rel, kind, value in sorted(entries):
    print(json.dumps([rel, kind, value]))
"""

# The module names are arguments; the original scripts list them inline.
IMPORTS = """\
import importlib, os, sys
site = os.path.realpath(sys.prefix) + "/lib/python3.12/site-packages/"
bad = 0
for name in sys.argv[1:]:
    path = os.path.realpath(importlib.import_module(name).__file__)
    inside = path.startswith(site)
    bad += not inside
    print(name, os.path.relpath(path, os.path.realpath(sys.prefix)), "ok" if inside else "OUTSIDE")
print("fabric_imported", "fabric" in sys.modules)
sys.exit(1 if bad or "fabric" in sys.modules else 0)
"""

APP_IMPORTS = """\
import importlib, os, sys
src = os.path.realpath(sys.argv[1])
sys.path.insert(0, src)
names = []
for base, _, files in os.walk(os.path.join(src, "app")):
    for file in files:
        if file.endswith(".py"):
            rel = os.path.relpath(os.path.join(base, file), src)[:-3].replace(os.sep, ".")
            names.append(rel.removesuffix(".__init__"))
bad = 0
for name in sorted(names):
    inside = os.path.realpath(importlib.import_module(name).__file__).startswith(src + os.sep)
    bad += not inside
    print(name, "ok" if inside else "OUTSIDE")
import dagon
bad += not os.path.realpath(dagon.__file__).startswith(os.path.realpath(sys.prefix) + os.sep)
print("modules", len(names), "bad", bad)
print("fabric_imported", "fabric" in sys.modules)
sys.exit(1 if bad or not names or "fabric" in sys.modules else 0)
"""

CONTRACT = """\
import importlib, inspect, sys
sys.path.insert(0, sys.argv[1])
from app.task_specs import TASK_SPECS
from dagon import Workflow
from dagon.config import read_config
from dagon.fair import AccessPolicy, Agent, FairProfile
from dagon.task import DagonTask, TaskType, tasks_types
assert all(map(callable, (read_config, AccessPolicy, Agent, FairProfile, DagonTask, Workflow.enable_fair)))
inspect.signature(Workflow.__init__).bind_partial(None, "name", config={}, max_threads=1, checkpoint_file="x",
                                                  portable_emulation=False, pre_stage=False)
print("workflow_signature ok")
bad = 0
for key, spec in sorted(TASK_SPECS.items()):
    try:
        module, name = tasks_types[TaskType[spec.runtime_type.upper()]]
        inspect.signature(getattr(importlib.import_module(module), name).__init__)
        print("task", key, spec.runtime_type, f"{module}.{name}", "ok")
    except Exception as exc:
        bad += 1
        print("task", key, spec.runtime_type, "FAILED", type(exc).__name__)
print("task_types", len(TASK_SPECS), "failed", bad)
print("fabric_imported", "fabric" in sys.modules)
sys.exit(1 if bad or not TASK_SPECS or "fabric" in sys.modules else 0)
"""


# ---------------------------------------------------------------- helpers

def run(command, cwd, env, timeout):
    """Run a command under GNU timeout; return its exit status and combined output."""
    done = subprocess.run(["timeout", "--kill-after=10", str(timeout), *command], cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    return done.returncode, done.stdout


def checked(label, command, cwd, env, timeout=120, show=True):
    code, output = run(command, cwd, env, timeout)
    if show or code:
        print(f"--- {label}\n{output}", end="", flush=True)
    need(code == 0, f"{label} failed with exit {code}")
    return output


def base_env(home, **extra):
    """An environment built from nothing: no runner variable or token is inherited."""
    return {"PATH": "/usr/bin:/bin", "HOME": home, "TMPDIR": home, "LANG": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0", **extra}


def require_hosted():
    need(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
         "this command runs only on a GitHub-hosted Actions runner")


def scratch():
    return os.path.realpath(tempfile.mkdtemp(prefix="reference-ci-", dir=os.environ.get("RUNNER_TEMP")))


def summary(line):
    print(line, flush=True)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n\n")


def write(record, rel, data):
    """Create one run file below the evidence directory; never overwrite, never follow links."""
    path = record.path(rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "xb") as fh:
        fh.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def load(root, env_id):
    """The record, redirected to run-specific paths, and its published manifest."""
    need(env_id in ENVIRONMENTS, f"unknown environment: {env_id}")
    record = environment_record.Record(root, f"environments/{env_id}/record.json")
    record.spec["venv"] = f"{VENV_ROOT}/{env_id}"
    record.spec["installation_evidence"] = f"{WORK_ROOT}/{env_id}"
    manifest = record.json(record.manifest_path)
    need(manifest.get("environment_id") == env_id, "the manifest describes another environment")
    return record, manifest


def venv_python(record):
    # Not through record.path(): the venv interpreter is a symbolic link by construction.
    return os.path.join(record.path(record.spec["venv"]), "bin", "python")


# ---------------------------------------------------------------- inputs

def inputs(record, manifest):
    _, _, vcs, archives = record.check_spec()
    for entry in manifest["specifications"]:
        need(sha256(record.bytes(entry["path"])) == entry["sha256"], f"{entry['path']} differs from the manifest")
    need(record.constraints_path in [e["path"] for e in manifest["specifications"]],
         "the manifest does not identify the constraints")
    pinned = [f"{e['name']}=={e['version']}" for e in manifest["index_distributions"]]
    need(record.entries(record.constraints_path) == pinned, "the constraints differ from the manifest index list")
    expected = dict(zip(("implementation", "python", "system", "machine"), environment_record.PYTHON),
                    libc=record.spec["libc"], pip=environment_record.PIP_VERSION)
    need(manifest["platform"] == expected, "the manifest platform differs from the specification")
    need({e["name"]: (e["url"], e["commit_id"], e["extras"]) for e in manifest["vcs_distributions"]}
         == {n: (v["url"], v["commit"], v["extras"]) for n, v in vcs.items()},
         "the Git declaration differs from the manifest")
    need({e["name"]: (e["url"], e["archive_sha256"]) for e in manifest["url_archive_distributions"]}
         == {n: (a["url"], a["sha256"]) for n, a in archives.items()},
         "the archive declaration differs from the manifest")
    for name in environment_record.FORKS:
        need(record.git(name, "rev-parse", "HEAD").strip() == record.repositories()[name]["head"],
             f"{name} is not checked out at the recorded commit")
    return vcs, archives


# ---------------------------------------------------------------- installation

def check_platform(probe, manifest):
    observed = json.loads(probe)
    expected = {k: v for k, v in manifest["platform"].items() if k != "pip"}
    need(observed == expected, f"platform differs from the record: {observed}")


def check_os():
    try:
        release = platform.freedesktop_os_release()
    except OSError:
        release = {}
    need((release.get("ID"), release.get("VERSION_ID")) == OS_RELEASE, f"the runner is not {' '.join(OS_RELEASE)}")


def pip_command(record, vcs, archives):
    sources = ",".join(sorted([*vcs, *archives]))
    return [venv_python(record), "-I", "-m", "pip", "install", "--no-cache-dir", "--index-url", INDEX_URL,
            "--use-pep517", "--only-binary=:all:", f"--no-binary={sources}",
            "--report", record.evidence("installation_evidence", "pip-report.json"),
            "-r", record.requirement_files()[0], "-r", record.spec["fabric3_pin"], "-c", record.constraints_path]


def fetch_archive(archive, directory):
    """Download the pinned archive with the protections of the original installation script.

    HTTPS only, no inherited proxy or curl configuration, redirects not followed,
    total time and size limited, SHA-256 mandatory.
    """
    url = urllib.parse.urlparse(archive["url"])
    need(url.scheme == "https" and url.netloc == environment_record.INDEX_HOST,
         f"the archive URL is not HTTPS on {environment_record.INDEX_HOST}")
    target = os.path.join(directory, "archive.download")
    env = {"PATH": "/usr/bin:/bin", "HOME": directory, "LANG": "C.UTF-8"}
    checked("archive download", ["curl", "-q", "-sS", "--fail", "--proto", "=https", "--max-time", "120",
                                 "--max-filesize", str(MAX_ARCHIVE_BYTES), "-o", target, archive["url"]],
            directory, env, timeout=180)
    with open(target, "rb") as fh:
        data = fh.read(MAX_ARCHIVE_BYTES + 1)
    need(len(data) <= MAX_ARCHIVE_BYTES and sha256(data) == archive["sha256"], "the archive differs from the pin")
    return data


def archive_path(record, archive):
    name = os.path.basename(urllib.parse.urlparse(archive["url"]).path)
    return record.evidence("installation_evidence", "artifacts/" + name)


def install(record, manifest):
    require_hosted()
    vcs, archives = inputs(record, manifest)
    for key in ("venv", "installation_evidence"):
        need(not os.path.lexists(record.path(record.spec[key])), f"{record.spec[key]} already exists")
    home = scratch()
    env = base_env(home)
    check_os()
    need(os.path.isfile(PY), f"{PY} is missing")
    check_platform(checked("system interpreter", [PY, "-I", "-c", PLATFORM_PROBE], record.root, env), manifest)

    os.makedirs(os.path.dirname(record.path(record.spec["venv"])), exist_ok=True)
    checked("venv", [PY, "-m", "venv", record.path(record.spec["venv"])], record.root, env)
    python = venv_python(record)
    check_platform(checked("venv interpreter", [python, "-I", "-c", PLATFORM_PROBE], record.root, env), manifest)
    version = checked("pip version", [python, "-I", "-m", "pip", "--version"], record.root, env)
    need(version.startswith(f"pip {manifest['platform']['pip']} "), "the venv has another pip version")
    # -E -P instead of -I, so that the user-site decision reflects the venv configuration.
    checked("interpreter isolation", [python, "-E", "-P", "-c", INTERPRETER_CHECK, PY], record.root, env)

    for archive in archives.values():
        write(record, archive_path(record, archive), fetch_archive(archive, home))
    pip_env = base_env(home, PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_INPUT="1",
                       PIP_CONSTRAINT=record.path(record.spec["build_constraints"]))
    code, log = run(pip_command(record, vcs, archives), record.root, pip_env, 600)
    print(log, end="", flush=True)
    write(record, record.evidence("installation_evidence", "pip-install.txt"), log)
    need(code == 0, f"pip install failed with exit {code}")
    summary(f"{record.env_id}: installation passed")


# ---------------------------------------------------------------- consistency

def compare_report(items, manifest):
    """The resolved distributions equal the recorded ones. Built wheel hashes are not part of the report."""
    wheels = sorted(({k: i[k] for k in ("name", "version", "artifact", "sha256")}
                     for i in items.values() if i["kind"] == "wheel"), key=lambda e: e["name"])
    recorded = manifest["index_distributions"]
    differing = sorted({e["name"] for e in wheels + recorded if e not in wheels or e not in recorded})
    need(wheels == recorded, "index distributions differ from the manifest: " + ", ".join(differing))
    for kind, key in (("vcs", "vcs_distributions"), ("archive", "url_archive_distributions")):
        need({n: i["version"] for n, i in items.items() if i["kind"] == kind}
             == {e["name"]: e["version"] for e in manifest[key]}, f"{key} differ from the manifest")
    need(len(items) == manifest["results"]["installation"]["report_items"], "another number of distributions")


def consistency(record, manifest):
    require_hosted()
    report, items, _, _, _ = record.report()
    compare_report(items, manifest)
    log = record.text(record.evidence("installation_evidence", "pip-install.txt"))
    built = sorted({environment_record.canonical(n) for n in re.findall(
        rf"^ *Building wheel for ({environment_record.NAME}) .*: started$", log, re.M)})
    need(built == manifest["results"]["installation"]["source_builds"], f"unexpected source builds: {built}")

    env = base_env(scratch(), PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1")
    python = venv_python(record)
    check = checked("pip check", [python, "-I", "-B", "-m", "pip", "check"], record.root, env)
    need(check.strip() == manifest["results"]["dependency_consistency"]["pip_check"], "pip check did not pass")
    freeze = checked("pip freeze", [python, "-I", "-B", "-m", "pip", "freeze", "--all"], record.root, env)
    write(record, record.evidence("installation_evidence", "pip-freeze-raw.txt"), freeze)
    found = record.installed(items)  # metadata, report and freeze agree
    need(len(found) == manifest["results"]["dependency_consistency"]["distributions_including_pip"],
         "another number of installed distributions")
    checked("distribution locations", [python, "-I", "-B", "-c", LOCATIONS], record.root, env)
    summary(f"{record.env_id}: consistency passed; {len(manifest['index_distributions'])} index distributions "
            "equal the manifest (names, versions, artifacts, SHA-256)")


# ---------------------------------------------------------------- provenance

def provenance(record, manifest):
    require_hosted()
    _, items, _, vcs, archives = record.report()
    found = record.installed(items)
    env = base_env(scratch())
    python = venv_python(record)
    commit = vcs["dagonstar"]["commit"]
    output = checked("DAGonStar provenance", [python, "-I", "-B", "-c", DAGONSTAR_PROVENANCE, commit],
                     record.root, env)
    write(record, record.evidence("installation_evidence", "provenance.txt"), output)
    archive = archives[environment_record.ARCHIVE_NAME]
    output = checked("Fabric3 provenance", [python, "-I", "-B", "-c", FABRIC3_PROVENANCE,
                                            record.path(archive_path(record, archive)), archive["url"],
                                            archive["sha256"]], record.root, env)
    write(record, record.evidence("installation_evidence", "fabric3-provenance.txt"), output)
    # Installed direct_url.json, the preserved archive and both outputs, checked by environment_record.py.
    need(record.provenance(vcs, archives, found, items) == manifest["results"]["provenance"],
         "provenance results differ from the manifest")
    for name, generator in manifest["build_backend"]["observed_wheel_generator"].items():
        lines = (found[name].read_text("WHEEL") or "").splitlines()
        need(f"Generator: {generator}" in lines, f"{name}: built by another wheel generator")
    summary(f"{record.env_id}: provenance passed; DAGonStar {commit}")


# ---------------------------------------------------------------- compatibility smoke

def proxy_port_closed(env):
    listeners = checked("proxy port", ["ss", "-H", "-ltn", f"sport = :{PROXY_PORT}"], "/", env, show=False)
    need(not listeners.strip(), f"something listens on port {PROXY_PORT}, used as the closed proxy port")


def smoke_env(record, tmp):
    proxy = f"http://127.0.0.1:{PROXY_PORT}"
    local = "127.0.0.1,localhost,::1"
    return {"PATH": f"{record.path(record.spec['venv'])}/bin:/usr/bin:/bin", "HOME": f"{tmp}/home", "TMPDIR": tmp,
            "LANG": "C.UTF-8", "http_proxy": proxy, "https_proxy": proxy, "HTTP_PROXY": proxy,
            "HTTPS_PROXY": proxy, "no_proxy": local, "NO_PROXY": local,
            "DOCKER_HOST": f"unix://{tmp}/no-docker.sock", "KUBECONFIG": f"{tmp}/no-kubeconfig",
            "FLASK_SKIP_DOTENV": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}


def endpoints_absent(tmp):
    for name in ("no-docker.sock", "no-kubeconfig"):
        need(not os.path.lexists(os.path.join(tmp, name)), f"the endpoint {name} exists")


def forks_state(record):
    return "".join(record.git(name, "rev-parse", "HEAD")
                   + record.git(name, "status", "--porcelain", "--ignored", "--untracked-files=all")
                   for name in environment_record.FORKS)


def extract_application(record, commit, destination):
    done = environment_spec.git(record.path("DAGonWeb"), "archive", "--format=tar", commit, "app")
    need(done.returncode == 0, "git archive of DAGonWeb failed")
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tar:
        tar.extractall(destination, filter="data")


def smoke_phases(record, manifest, tmp):
    venv = record.path(record.spec["venv"])
    python = venv_python(record)
    env = smoke_env(record, tmp)
    work = f"{tmp}/work"

    def phase(label, *args):
        endpoints_absent(tmp)
        return checked(label, [python, "-I", "-B", *args], work, env)

    application = manifest.get("application")
    phase("imports", "-c", IMPORTS, *(APPLICATION_MODULES if application else STANDALONE_MODULES))
    if application:
        extract_application(record, application["commit"], f"{tmp}/src")
        phase("app-imports", "-c", APP_IMPORTS, f"{tmp}/src")
        phase("dagon-contract", "-c", CONTRACT, f"{tmp}/src")
        versions = {e["name"]: re.escape(e["version"]) for e in manifest["index_distributions"]}
        for tool, pattern in (("flask", "^Flask {}$"), ("gunicorn", "{}"), ("pytest", "^pytest {}$")):
            output = phase(f"version-{tool}", "-m", tool, "--version")
            need(re.search(pattern.format(versions[tool]), output, re.M), f"unexpected {tool} version output")
    for runner in RUNNERS:
        output = phase(f"help-{runner}", f"{venv}/bin/{runner}", "--help")
        need(re.search("^usage:", output, re.M), f"{runner} printed no usage text")


def smoke(record, manifest):
    require_hosted()
    tmp = scratch()
    for name in ("home", "work", "src"):
        os.mkdir(os.path.join(tmp, name))
    host = base_env(tmp)
    proxy_port_closed(host)
    endpoints_absent(tmp)

    def snapshot():
        return checked("venv snapshot", [PY, "-I", "-B", "-c", SNAPSHOT, record.path(record.spec["venv"])],
                       record.root, host, show=False)

    venv_before, forks_before = snapshot(), forks_state(record)
    changed = []
    try:
        smoke_phases(record, manifest, tmp)
    finally:  # recorded also when a phase fails
        if snapshot() != venv_before:
            changed.append("venv")
        if forks_state(record) != forks_before:
            changed.append("forks")
        print(f"venv_or_forks_changed={','.join(changed) or 'none'}", flush=True)
    need(not changed, "the smoke changed: " + ", ".join(changed))
    endpoints_absent(tmp)
    summary(f"{record.env_id}: compatibility smoke passed; no test was run")


# ---------------------------------------------------------------- commands

def main(argv=None):
    parser = argparse.ArgumentParser(prog="reference_check.py",
                                     description="Rebuild and check a reference environment (Reference CI, R0).")
    parser.add_argument("--root", default=os.path.dirname(HERE), help=argparse.SUPPRESS)
    parser.add_argument("command", choices=("inputs", "install", "consistency", "provenance", "smoke"))
    parser.add_argument("environment", choices=ENVIRONMENTS)
    args = parser.parse_args(argv)
    try:
        record, manifest = load(args.root, args.environment)
        if args.command == "inputs":
            inputs(record, manifest)
            summary(f"{record.env_id}: inputs verified")
        else:
            {"install": install, "consistency": consistency, "provenance": provenance,
             "smoke": smoke}[args.command](record, manifest)
    except (RecordError, KeyError, ValueError, OSError) as exc:
        print(f"reference_check.py: error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
