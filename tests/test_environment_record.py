"""Tests of scripts/environment_record.py with synthetic repositories, metadata and evidence.

Nothing is installed, downloaded or taken from the real forks or environments.
"""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import environment_record  # noqa: E402
import environment_spec  # noqa: E402

DS_URL = "https://github.com/example/dagonstar.git"
HOST = "https://files.pythonhosted.org/packages/synthetic/"
ARCHIVE_DATA = b"synthetic fabric3 archive"
ARCHIVE_SHA = hashlib.sha256(ARCHIVE_DATA).hexdigest()
ARCHIVE_URL = HOST + "Fabric3-1.0.post1.tar.gz"
WHEEL_SHA = "ab" * 32
STAMP = "2031-02-03T10:00:0{}Z"
SITE = "lib/python3.12/site-packages"


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="t",
               GIT_AUTHOR_EMAIL="t@example.org", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.org")
    return subprocess.run(["git", "-C", repo, *args], env=env, check=True, capture_output=True,
                          text=True).stdout.strip()


class Fixture:
    """A synthetic workspace with one environment: kind 'standalone', 'baseline' or 'integrated'."""

    def __init__(self, root, kind="standalone"):
        self.root, self.kind = root, kind
        self.env = "synthetic-" + kind
        self.directory = "environments/" + self.env
        self.spec_rel = self.directory + "/record.json"
        self.venv = "venvs/" + self.env
        self.inst = "exports/evidence/" + self.env
        self.smoke = self.inst + "-smoke"
        self.repository("dagonstar", {"dagon/__init__.py": "", "dagon/task.py": "", "dagon/blob.so": "x"})
        self.ds = git(self.path("dagonstar"), "rev-parse", "HEAD")
        declaration = f"dagonstar[docker] @ git+{DS_URL}@{self.ds}"
        original = f"dagonstar[docker] @ git+{DS_URL}@{'1' * 40}"
        requirements = "libone==1.0\n" + (original if kind == "integrated" else declaration) + "\n"
        self.repository("DAGonWeb", {"requirements.txt": requirements,
                                     "requirements-dev.txt": "-r requirements.txt\ntesttool==2.0\n"})
        self.dw = git(self.path("DAGonWeb"), "rev-parse", "HEAD")
        self.write("environments/fabric3-pin.txt", f"# pin\nfabric3 @ {ARCHIVE_URL}#sha256={ARCHIVE_SHA}\n")
        self.write("environments/build-constraints.txt", "setuptools==1.0\nwheel==9.9\n")
        derivation = None
        if kind == "standalone":
            self.write(self.directory + "/requirements.txt", f"# direct\n{declaration}\n")
            entries = [{"path": self.directory + "/requirements.txt"}]
            self.direct = {}
        else:
            blobs = {name: git(self.path("DAGonWeb"), "rev-parse", f"HEAD:{name}")
                     for name in ("requirements.txt", "requirements-dev.txt")}
            self.direct = {"libone": "1.0", "testtool": "2.0"}
            if kind == "baseline":
                entries = [{"path": "DAGonWeb/" + name, "repository": "DAGonWeb", "commit": self.dw, "blob": blobs[name]}
                           for name in ("requirements-dev.txt", "requirements.txt")]
            else:
                derivation = self.directory + "/derivation.json"
                output = self.directory + "/requirements-dev.txt"
                self.write_json(derivation, {
                    "repository": "DAGonWeb", "commit": self.dw,
                    "requirements": {"path": "requirements.txt", "blob": blobs["requirements.txt"]},
                    "dev_requirements": {"path": "requirements-dev.txt", "blob": blobs["requirements-dev.txt"],
                                         "extra_lines": ["testtool==2.0"]},
                    "package": "dagonstar", "original_declaration": original,
                    "replacement_declaration": declaration, "output": output})
                self.write(output, environment_spec.derive(self.root, derivation)[0])
                entries = [{"path": output}]
        self.web = kind != "standalone"
        self.spec = {
            "environment_id": self.env, "venv": self.venv, "installation_evidence": self.inst,
            "smoke_evidence": self.smoke, "libc": os.confstr("CS_GNU_LIBC_VERSION"), "requirements": entries,
            **({"derivation": derivation} if derivation else {}),
            "fabric3_pin": "environments/fabric3-pin.txt", "build_constraints": "environments/build-constraints.txt",
            "build_constraints_status": "provisional", "dagonstar": {"url": DS_URL, "commit": self.ds},
            "repositories": {"coordination": {"note": "synthetic"}, "dagonstar": {"head": self.ds},
                             "DAGonWeb": {"head": self.dw}},
            "scripts": {"installation": "exports/proposals/install.sh", "smoke": "exports/proposals/smoke.sh"},
            "scripts_recorded_in_evidence": self.web,
            "smoke": {"scope": "synthetic", "phases": ["imports", "help"], "forks_unchanged": self.web},
            "limitations": ["Synthetic."],
        }
        if self.web:
            self.spec["application"] = {"repository": "DAGonWeb", "commit": self.dw, "note": "from source"}
        self.save_spec()
        self.install_evidence()

    # ------------------------------------------------------------ helpers

    def path(self, rel):
        return os.path.join(self.root, rel)

    def write(self, rel, content):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "wb") as fh:
            fh.write(content if isinstance(content, bytes) else content.encode())

    def write_json(self, rel, value):
        self.write(rel, json.dumps(value))

    def read(self, rel):
        with open(self.path(rel), encoding="utf-8") as fh:
            return fh.read()

    def replace(self, rel, old, new):
        text = self.read(rel)
        assert old in text, (rel, old)
        self.write(rel, text.replace(old, new, 1))

    def save_spec(self):
        self.write_json(self.spec_rel, self.spec)

    def repository(self, name, files):
        for rel, content in files.items():
            self.write(f"{name}/{rel}", content)
        git(self.path(name), "init", "-q")
        git(self.path(name), "add", "-A")
        git(self.path(name), "commit", "-q", "-m", "synthetic")

    def dist(self, name, version, direct_url=None, generator=None):
        info = f"{self.venv}/{SITE}/{name}-{version}.dist-info"
        self.write(info + "/METADATA", f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n")
        if direct_url:
            self.write_json(info + "/direct_url.json", direct_url)
        if generator:
            self.write(info + "/WHEEL", f"Wheel-Version: 1.0\nGenerator: {generator}\n")

    def report_item(self, name, version, requested=False, **kind):
        item = {"metadata": {"name": name, "version": version}, "requested": requested, "is_direct": False}
        if "vcs" in kind:
            item.update(is_direct=True, requested_extras=["docker"],
                        download_info={"url": DS_URL, "vcs_info": {"vcs": "git", "commit_id": kind["vcs"]}})
        else:
            url = kind.get("url", f"{HOST}{name}-{version}-py3-none-any.whl")
            item.update(is_direct=url == ARCHIVE_URL,
                        download_info={"url": url, "archive_info": {"hashes": {"sha256": kind.get("sha", WHEEL_SHA)}}})
        return item

    def install_evidence(self):
        versions = {"libone": "1.0", "testtool": "2.0", "libtwo": "3.1"} if self.web else {"libtwo": "3.1"}
        items = [self.report_item(n, v, requested=n in self.direct) for n, v in versions.items()]
        items.append(self.report_item("dagonstar", "3.0.0", True, vcs=self.ds))
        items.append(self.report_item("Fabric3", "1.0.post1", True, url=ARCHIVE_URL, sha=ARCHIVE_SHA))
        self.report = {"pip_version": "24.0", "version": "1", "install": items, "environment": {
            "implementation_name": "cpython", "python_full_version": "3.12.3", "platform_system": "Linux",
            "platform_machine": "x86_64"}}
        self.write_json(self.inst + "/pip-report.json", self.report)
        for name, version in versions.items():
            self.dist(name, version)
        self.dist("pip", "24.0")
        self.dist("dagonstar", "3.0.0", {"url": DS_URL, "vcs_info": {"vcs": "git", "commit_id": self.ds}}, "synth (1)")
        self.dist("Fabric3", "1.0.post1", {"url": ARCHIVE_URL, "archive_info": {"hashes": {"sha256": ARCHIVE_SHA}}},
                  "synth (1)")
        self.write(self.venv + "/pyvenv.cfg", "include-system-site-packages = false\n")
        everything = {**versions, "pip": "24.0"}
        freeze = [f"{n}=={v}" for n, v in everything.items()]
        freeze += [f"dagonstar @ git+{DS_URL}@{self.ds}", f"Fabric3 @ {ARCHIVE_URL}"]
        evidence = {
            "pip-freeze-raw.txt": "\n".join(freeze) + "\n",
            "pip-check.txt": "No broken requirements found.\n",
            "pip-version.txt": "pip 24.0 from somewhere\n",
            "interpreter.txt": "".join(f"{c} ok\n" for c in sorted(environment_record.INTERPRETER_CHECKS)),
            "source-builds.txt": "dagonstar\nfabric3\n",
            "pip-install.txt": "".join(
                f"  Building wheel for {n} (pyproject.toml): started\n"
                f"  Created wheel for {n}: filename={n}-1-py3-none-any.whl size=1 sha256={'cd' * 32}\n"
                for n in ("dagonstar", "fabric3")),
            "provenance.txt": f"commit_id {self.ds}\ntracked=3 expected=2 installed=2 not_packaged_by_metadata=1 "
                              "missing=0 extra=0 differing=0\nnot_packaged_by_metadata dagon/blob.so\n",
            "fabric3-provenance.txt": "expected=4 installed=4 missing=0 extra=0 differing=0\ntop_level fabfile fabric\n",
            "repository-heads.txt": f". {'2' * 40}\ndagonstar {self.ds}\nDAGonWeb {self.dw}\n",
            "distribution-locations.txt": f"distributions={len(everything) + 2} outside_venv=0 duplicates=0\n",
            "phases.txt": "".join(
                f"{STAMP.format(i)} {name} exit=0" + (f" seconds={i}.500\n" if i else "\n")
                for i, name in enumerate(environment_record.INSTALL_PHASES)),
            "artifacts/Fabric3-1.0.post1.tar.gz": ARCHIVE_DATA,
        }
        for name, content in evidence.items():
            self.write(f"{self.inst}/{name}", content)
        snapshot = '["a", "file", "0"]\n'
        line = f"entries=1 sha256={hashlib.sha256(snapshot.encode()).hexdigest()}"
        self.write(self.smoke + "/venv-before.jsonl", snapshot)
        self.write(self.smoke + "/venv-after.jsonl", snapshot)
        self.write(self.smoke + "/result.txt", "smoke_exit=0\nvenv_unchanged=yes\n"
                   + ("forks_unchanged=yes\n" if self.web else "") + f"snapshot_before {line}\nsnapshot_after {line}\n")
        self.write(self.smoke + "/imports.txt", "dagon lib/x ok\nfabric_imported False\n")
        self.write(self.smoke + "/phases.txt", f"{STAMP.format(1)} imports exit=0\n{STAMP.format(2)} help exit=0\n")
        for script, evidence_dir in (("install", self.inst), ("smoke", self.smoke)):
            content = f"# synthetic {script}\n"
            self.write(f"exports/proposals/{script}.sh", content)
            self.write(evidence_dir + "/script-sha256.txt", hashlib.sha256(content.encode()).hexdigest() + "\n")

    def edit_report(self, change):
        change({environment_record.canonical(i["metadata"]["name"]): i for i in self.report["install"]})
        self.write_json(self.inst + "/pip-report.json", self.report)

    def run(self, command):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = environment_record.main(["--root", self.root, command, self.spec_rel])
        return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def fixture(self, kind="standalone"):
        directory = tempfile.TemporaryDirectory(prefix="envrecord-")
        self.addCleanup(directory.cleanup)
        return Fixture(os.path.realpath(directory.name), kind)

    def assert_rejected(self, fx, message, command="generate"):
        code, _, err = fx.run(command)
        self.assertEqual(code, 1, err)
        self.assertIn(message, err)
        for name in ("constraints.txt", "manifest.json"):
            self.assertFalse(os.path.exists(fx.path(f"{fx.directory}/{name}")), name)
        return err


class GenerationTests(Base):
    def test_standalone_separates_dependency_provenance(self):
        fx = self.fixture()
        code, _, err = fx.run("generate")
        self.assertEqual(code, 0, err)
        constraints = fx.read(fx.directory + "/constraints.txt")
        self.assertEqual([l for l in constraints.splitlines() if not l.startswith("#")], ["libtwo==3.1"])
        self.assertIn("3 February 2031", constraints)
        manifest = json.loads(fx.read(fx.directory + "/manifest.json"))
        self.assertEqual([e["name"] for e in manifest["vcs_distributions"]], ["dagonstar"])
        self.assertEqual(manifest["vcs_distributions"][0]["commit_id"], fx.ds)
        self.assertEqual([e["name"] for e in manifest["url_archive_distributions"]], ["fabric3"])
        self.assertEqual([e["name"] for e in manifest["index_distributions"]], ["libtwo"])
        self.assertEqual(manifest["results"]["provenance"]["dagonstar"]["not_packaged"], ["dagon/blob.so"])
        self.assertFalse(manifest["build_backend"]["wheel_constraint_observed"])
        self.assertNotIn("application", manifest)
        self.assertNotIn(fx.root, constraints + json.dumps(manifest))

    def test_baseline_uses_fork_requirements_and_integrated_the_derivation(self):
        for kind, count in (("baseline", 2), ("integrated", 2)):
            with self.subTest(kind):
                fx = self.fixture(kind)
                self.assertEqual(fx.run("check-spec")[0], 0)
                code, out, err = fx.run("check-report")
                self.assertEqual(code, 0, err)
                self.assertIn("items=5 errors=0", out)
                code, _, err = fx.run("generate")
                self.assertEqual(code, 0, err)
                manifest = json.loads(fx.read(fx.directory + "/manifest.json"))
                self.assertEqual(manifest["application"]["commit"], fx.dw)
                self.assertTrue(manifest["results"]["smoke"]["forks_unchanged"])
                paths = [e["path"] for e in manifest["specifications"]]
                self.assertEqual(len(paths), count + 3)
                if kind == "integrated":
                    self.assertIn(fx.directory + "/derivation.json", paths)

    def test_output_is_deterministic_never_overwritten_and_verifiable(self):
        fx = self.fixture()
        self.assertEqual(fx.run("generate")[0], 0)
        files = [fx.directory + "/constraints.txt", fx.directory + "/manifest.json"]
        first = [fx.read(f) for f in files]
        self.assertEqual(fx.run("verify")[0], 0)
        code, _, err = fx.run("generate")
        self.assertEqual(code, 1)
        self.assertIn("never overwritten", err)
        self.assertEqual([fx.read(f) for f in files], first)
        fx.write(files[0], first[0] + "extra==1\n")
        code, _, err = fx.run("verify")
        self.assertEqual(code, 1)
        self.assertIn("differs from the evidence", err)
        self.assertEqual(fx.read(files[0]), first[0] + "extra==1\n")

    def test_one_existing_file_blocks_both(self):
        fx = self.fixture()
        fx.write(fx.directory + "/manifest.json", "approved\n")
        self.assertEqual(fx.run("generate")[0], 1)
        self.assertFalse(os.path.exists(fx.path(fx.directory + "/constraints.txt")))
        self.assertEqual(fx.read(fx.directory + "/manifest.json"), "approved\n")

    def test_installed_packages_are_not_imported(self):
        fx = self.fixture()
        marker = fx.path("imported")
        fx.write(f"{fx.venv}/{SITE}/libtwo/__init__.py", f"open({marker!r}, 'w').close()\n")
        fx.write(f"{fx.venv}/{SITE}/hook.pth", f"import os; open({marker!r}, 'w').close()\n")
        self.assertEqual(fx.run("generate")[0], 0)
        self.assertFalse(os.path.exists(marker))
        self.assertNotIn("libtwo", sys.modules)


class EvidenceRejectionTests(Base):
    def test_missing_evidence_file(self):
        for name in ("inst/pip-report.json", "inst/provenance.txt", "inst/pip-check.txt", "smoke/result.txt",
                     "smoke/venv-after.jsonl"):
            with self.subTest(name):
                fx = self.fixture()
                where, file = name.split("/")
                os.remove(fx.path(f"{fx.inst if where == 'inst' else fx.smoke}/{file}"))
                self.assert_rejected(fx, "cannot read")

    def test_failed_or_missing_phase(self):
        fx = self.fixture()
        fx.replace(fx.inst + "/phases.txt", "install exit=0", "install exit=1")
        self.assert_rejected(fx, "failed phase")
        fx = self.fixture()
        fx.write(fx.smoke + "/phases.txt", f"{STAMP.format(1)} imports exit=0\n")
        self.assert_rejected(fx, "expected phases")

    def test_smoke_result_snapshot_and_imports(self):
        for rel, old, new, message in (
                ("result.txt", "venv_unchanged=yes", "venv_unchanged=no", "not a pass"),
                ("venv-after.jsonl", '"0"', '"1"', "differs from the smoke result"),
                ("imports.txt", "lib/x ok", "lib/x OUTSIDE", "outside the venv"),
                ("imports.txt", "fabric_imported False", "fabric_imported True", "import evidence")):
            with self.subTest(new):
                fx = self.fixture()
                fx.replace(f"{fx.smoke}/{rel}", old, new)
                self.assert_rejected(fx, message)

    def test_web_environment_requires_unchanged_forks_and_recorded_scripts(self):
        fx = self.fixture("baseline")
        fx.replace(fx.smoke + "/result.txt", "forks_unchanged=yes", "forks_unchanged=no")
        self.assert_rejected(fx, "unchanged forks")
        fx = self.fixture("baseline")
        fx.write("exports/proposals/install.sh", "# changed after the run\n")
        self.assert_rejected(fx, "differs from the one recorded")

    def test_report_inconsistencies(self):
        cases = (
            (lambda i: i["libone"]["metadata"].update(version="1.1"), "declared pin"),
            (lambda i: i["libone"].update(requested=False), "requested distributions differ"),
            (lambda i: i["libtwo"].update(requested=True), "requested distributions differ"),
            (lambda i: i["dagonstar"]["download_info"]["vcs_info"].update(commit_id="3" * 40), "Git source or commit"),
            (lambda i: i["dagonstar"].update(requested_extras=[]), "extras"),
            (lambda i: i["fabric3"]["download_info"]["archive_info"].update(hashes={"sha256": "e" * 64}), "pinned archive"),
            (lambda i: i["libtwo"]["download_info"].update(url="https://example.org/libtwo.whl"), "does not come from"),
            (lambda i: i["libtwo"]["download_info"].update(url=HOST + "libtwo-3.1.tar.gz"), "index wheel"),
            (lambda i: i["libtwo"]["download_info"]["archive_info"].update(hashes={}), "lacks expected fields"),
        )
        for change, message in cases:
            with self.subTest(message):
                fx = self.fixture("baseline")
                fx.edit_report(change)
                self.assert_rejected(fx, message, "check-report")
                self.assert_rejected(fx, message)

    def test_installed_versions_and_freeze(self):
        fx = self.fixture()
        fx.replace(f"{fx.venv}/{SITE}/libtwo-3.1.dist-info/METADATA", "Version: 3.1", "Version: 3.2")
        self.assert_rejected(fx, "installed distributions differ from the report")
        fx = self.fixture()
        fx.replace(fx.inst + "/pip-freeze-raw.txt", "libtwo==3.1", "libtwo==3.0")
        self.assert_rejected(fx, "pip freeze")

    def test_artifact_provenance_and_source_builds(self):
        cases = (
            ("artifacts/Fabric3-1.0.post1.tar.gz", "synthetic", "tampered", "another SHA-256"),
            ("provenance.txt", "differing=0", "differing=1", "inconsistent with the commit"),
            ("provenance.txt", "tracked=3 expected=2 installed=2", "tracked=2 expected=1 installed=1", "inconsistent"),
            ("fabric3-provenance.txt", "installed=4", "installed=3", "inconsistent"),
            ("source-builds.txt", "fabric3", "fabric3\nlibtwo", "source builds differ"),
            ("pip-install.txt", "Created wheel for fabric3", "Wheel for fabric3", "not in the installation log"),
        )
        for rel, old, new, message in cases:
            with self.subTest(message):
                fx = self.fixture()
                fx.replace(f"{fx.inst}/{rel}", old, new)
                self.assert_rejected(fx, message)

    def test_repository_references(self):
        fx = self.fixture("baseline")
        fx.replace(fx.inst + "/repository-heads.txt", f"DAGonWeb {fx.dw}", "DAGonWeb " + "4" * 40)
        self.assert_rejected(fx, "HEAD at installation differs")
        fx = self.fixture("baseline")
        fx.write("DAGonWeb/requirements.txt", fx.read("DAGonWeb/requirements.txt") + "extra==1\n")
        self.assert_rejected(fx, "differs from the pinned commit", "check-spec")
        fx = self.fixture()
        fx.spec["dagonstar"]["commit"] = "5" * 40
        fx.save_spec()
        self.assert_rejected(fx, "differs from the specification", "check-spec")
        fx = self.fixture("integrated")
        output = fx.directory + "/requirements-dev.txt"
        fx.write(output, fx.read(output) + "extra==1\n")
        self.assert_rejected(fx, "derivation", "check-spec")

    def test_unpinned_requirement(self):
        fx = self.fixture()
        fx.write(fx.directory + "/requirements.txt", fx.read(fx.directory + "/requirements.txt") + "libtwo>=3\n")
        self.assert_rejected(fx, "neither name==version", "check-spec")


class ConfidentialityTests(Base):
    def test_local_paths_and_confidential_data_are_rejected_without_echo(self):
        cases = (
            lambda fx: f"see {fx.root}/venvs",
            lambda fx: "kept in /tmp/step24-x",
            lambda fx: "kept in /" + "home/someone/file",
            lambda fx: "from file:///data/archive",
            lambda fx: "https://user:pw" + "@example.org/x",
            lambda fx: "contact person" + "@university.invalid.it",
            lambda fx: "tok" + "en = abcdefghijklmnop",
            lambda fx: "runs on SyntheticSecretHost",
        )
        for number, make in enumerate(cases):
            with self.subTest(number):
                fx = self.fixture()
                fx.write(".claude/hooks/guard.local.json",
                         json.dumps({"confidential_strings": ["syntheticsecrethost"], "protected_paths": []}))
                text = make(fx)
                fx.spec["limitations"] = [text]
                fx.save_spec()
                err = self.assert_rejected(fx, "confidentiality check failed")
                self.assertNotIn(text.split()[-1], err)

    def test_paths_outside_the_workspace_and_symlinks_are_rejected(self):
        fx = self.fixture()
        fx.spec["venv"] = "venvs/../outside"
        fx.save_spec()
        self.assert_rejected(fx, "must not contain")
        fx = self.fixture()
        os.rename(fx.path(fx.inst), fx.path(fx.inst + "-real"))
        os.symlink(fx.path(fx.inst + "-real"), fx.path(fx.inst))
        self.assert_rejected(fx, "symbolic links")


if __name__ == "__main__":
    unittest.main()
