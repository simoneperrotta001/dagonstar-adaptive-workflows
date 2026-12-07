"""Tests of scripts/reference_check.py with synthetic repositories, metadata and mocked commands.

Nothing is installed or downloaded, no venv is created and no upstream or installed
package is imported. The two provenance programs run on synthetic metadata only.
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import environment_record  # noqa: E402
import reference_check  # noqa: E402
import test_environment_record as synthetic  # noqa: E402

ENV = "dagonstar-c5ae84a"
HOSTED = {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted"}
FILES = ("fabric/__init__.py", "fabric/api.py", "fabfile/__init__.py", "fabfile/tasks.py")
SETUP_CFG = ("[metadata]\nname = dagonstar\n[options]\npackages = dagon\npython_requires = >=3\n"
             "install_requires = x\n[options.extras_require]\n[options.entry_points]\n")


def archive():
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name in FILES:
            data = f"# {name}\n".encode()
            info = tarfile.TarInfo("Fabric3-1.0.post1/" + name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


class Fixture(synthetic.Fixture):
    """The synthetic standalone environment, named as A, with a generated manifest and a run directory."""

    def __init__(self, root):
        self.ready = False
        super().__init__(root)

    def repository(self, name, files):
        if name == "dagonstar":
            files = {**files, "setup.cfg": SETUP_CFG, "pyproject.toml": "[build-system]\n"}
        super().repository(name, files)

    def install_evidence(self):
        old, self.env = self.directory, ENV
        self.directory, self.spec_rel = "environments/" + ENV, f"environments/{ENV}/record.json"
        shutil.move(self.path(old), self.path(self.directory))
        self.spec["environment_id"] = ENV
        self.spec["requirements"] = [{"path": self.directory + "/requirements.txt"}]
        self.save_spec()
        super().install_evidence()
        code, _, err = self.run("generate")
        assert code == 0, err
        self.ci_venv = f"{reference_check.VENV_ROOT}/{ENV}"
        self.ci_work = f"{reference_check.WORK_ROOT}/{ENV}"
        shutil.copytree(self.path(self.venv), self.path(self.ci_venv))
        for name in ("pip-report.json", "pip-freeze-raw.txt", "pip-install.txt"):
            self.write(f"{self.ci_work}/{name}", self.read(f"{self.inst}/{name}"))
        self.write(f"{self.ci_work}/artifacts/Fabric3-1.0.post1.tar.gz", synthetic.ARCHIVE_DATA)
        self.installed_files()

    def installed_files(self):
        """RECORD and files of the two source-built distributions in the run venv."""
        site = f"{self.ci_venv}/{synthetic.SITE}"
        packages = {"dagonstar-3.0.0": {"dagon/__init__.py": "", "dagon/task.py": ""},
                    "Fabric3-1.0.post1": {name: f"# {name}\n" for name in FILES}}
        for dist, files in packages.items():
            for name, content in files.items():
                self.write(f"{site}/{name}", content)
            info = f"{dist}.dist-info"
            listed = [*files, info + "/METADATA", info + "/WHEEL", info + "/direct_url.json"]
            self.write(f"{site}/{info}/RECORD", "".join(f"{p},,\n" for p in listed))

    def load(self):
        return reference_check.load(self.root, ENV)

    def edit_manifest(self, change):
        manifest = json.loads(self.read(self.directory + "/manifest.json"))
        change(manifest)
        self.write_json(self.directory + "/manifest.json", manifest)


class Base(unittest.TestCase):
    def setUp(self):
        data = archive()
        for name, value in (("ARCHIVE_DATA", data), ("ARCHIVE_SHA", reference_check.sha256(data)),
                            ("DS_URL", "https://github.com/DagOnStar/dagonstar.git")):
            patcher = mock.patch.object(synthetic, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        directory = synthetic.tempfile.TemporaryDirectory(prefix="refcheck-")
        self.addCleanup(directory.cleanup)
        self.fx = Fixture(os.path.realpath(directory.name))
        scratch = synthetic.tempfile.TemporaryDirectory(prefix="refcheck-tmp-")
        self.addCleanup(scratch.cleanup)
        self.environment(HOSTED, RUNNER_TEMP=scratch.name)
        out = contextlib.redirect_stdout(io.StringIO())
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

    def environment(self, values, **extra):
        patcher = mock.patch.dict(os.environ, {"PATH": os.environ["PATH"], **values, **extra}, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def rejected(self, message, function, *args):
        with self.assertRaisesRegex(environment_record.RecordError, message):
            function(*args)


class GuardAndInputTests(Base):
    def test_inputs_pass_and_redirect_away_from_recorded_paths(self):
        record, manifest = self.fx.load()
        reference_check.inputs(record, manifest)
        self.assertEqual(record.spec["venv"], f"venvs/reference-ci/{ENV}")
        self.assertEqual(record.spec["installation_evidence"], f"exports/evidence/reference-ci/{ENV}")

    def test_altered_constraints_or_manifest_are_rejected(self):
        self.fx.replace(self.fx.directory + "/constraints.txt", "libtwo==3.1", "libtwo==3.2")
        self.rejected("differs from the manifest", reference_check.inputs, *self.fx.load())

    def test_manifest_commit_differing_from_the_declaration_is_rejected(self):
        self.fx.edit_manifest(lambda m: m["vcs_distributions"][0].update(commit_id="3" * 40))
        self.rejected("Git declaration", reference_check.inputs, *self.fx.load())

    def test_commands_are_refused_outside_a_hosted_runner(self):
        record, manifest = self.fx.load()
        for values in ({}, {"GITHUB_ACTIONS": "true"}, {**HOSTED, "RUNNER_ENVIRONMENT": "self-hosted"}):
            self.environment(values)
            for function in (reference_check.install, reference_check.consistency,
                             reference_check.provenance, reference_check.smoke):
                with self.subTest(values=values, command=function.__name__), \
                        mock.patch.object(reference_check, "run") as run:
                    self.rejected("GitHub-hosted", function, record, manifest)
                    run.assert_not_called()

    def test_existing_run_directory_is_never_reused(self):
        with mock.patch.object(reference_check, "run") as run:
            self.rejected("already exists", reference_check.install, *self.fx.load())
            run.assert_not_called()

    def test_symbolic_link_on_a_run_path_is_rejected(self):
        shutil.rmtree(self.fx.path("venvs/reference-ci"))
        os.symlink(self.fx.path("exports"), self.fx.path("venvs/reference-ci"))
        self.rejected("symbolic links", reference_check.install, *self.fx.load())


class InstallationTests(Base):
    def setUp(self):
        super().setUp()
        shutil.rmtree(self.fx.path("venvs/reference-ci"))
        shutil.rmtree(self.fx.path("exports/evidence/reference-ci"))
        self.record, self.manifest = self.fx.load()
        self.probe = {k: v for k, v in self.manifest["platform"].items() if k != "pip"}
        self.pip = "pip 24.0 from x\n"
        self.calls = []
        for name, value in (("check_os", mock.Mock()), ("PY", sys.executable),
                            ("fetch_archive", mock.Mock(return_value=b"data")), ("run", self.run_command)):
            patcher = mock.patch.object(reference_check, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_command(self, command, cwd, env, timeout):
        self.calls.append((command, env))
        if reference_check.PLATFORM_PROBE in command:
            return 0, json.dumps(self.probe)
        return 0, self.pip if command[-1] == "--version" else "ok\n"

    def installations(self):
        return [(c, e) for c, e in self.calls if "install" in c]

    def test_platform_is_verified_before_dependencies_and_the_command_is_constrained(self):
        reference_check.install(self.record, self.manifest)
        (command, env), = self.installations()
        self.assertIs(self.calls[-1][0], command)
        self.assertEqual(sum(reference_check.PLATFORM_PROBE in c for c, _ in self.calls), 2)
        self.assertEqual(command[command.index("-c") + 1], self.record.constraints_path)
        self.assertLess(command.index("--only-binary=:all:"), command.index("--no-binary=dagonstar,fabric3"))
        self.assertEqual(env["PIP_CONSTRAINT"], self.fx.path("environments/build-constraints.txt"))
        self.assertFalse([k for k in env if k.startswith(("GITHUB_", "ACTIONS_", "RUNNER_"))])

    def test_platform_or_pip_mismatch_stops_before_installation(self):
        cases = {"implementation": "pypy", "python": "3.12.4", "system": "Darwin", "machine": "aarch64",
                 "libc": "glibc 2.40", "pip": "pip 25.0 from x\n"}
        for key, value in cases.items():
            with self.subTest(key):
                shutil.rmtree(self.fx.path("venvs/reference-ci"), ignore_errors=True)
                original = dict(self.probe), self.pip
                if key == "pip":
                    self.pip = value
                else:
                    self.probe[key] = value
                self.rejected("platform differs|another pip", reference_check.install, self.record, self.manifest)
                self.assertEqual(self.installations(), [])
                self.probe, self.pip = original


class DownloadTests(unittest.TestCase):
    """The curl command is mocked: no network request is made."""

    DATA = b"synthetic archive"
    URL = "https://files.pythonhosted.org/packages/synthetic/Fabric3-1.tar.gz"

    def setUp(self):
        directory = synthetic.tempfile.TemporaryDirectory(prefix="refcheck-fetch-")
        self.addCleanup(directory.cleanup)
        self.directory = directory.name
        self.calls = []

    def fetch(self, url=URL, body=DATA, code=0):
        def fake(command, cwd, env, timeout):
            self.calls.append((command, env, timeout))
            if body is not None:
                with open(command[command.index("-o") + 1], "wb") as fh:
                    fh.write(body)
            return code, ""

        archive = {"url": url, "sha256": reference_check.sha256(self.DATA)}
        proxies = {name: "http://proxy.invalid:1" for name in ("http_proxy", "https_proxy", "HTTPS_PROXY", "ALL_PROXY")}
        with mock.patch.dict(os.environ, proxies), mock.patch.object(reference_check, "run", fake), \
                contextlib.redirect_stdout(io.StringIO()):
            return reference_check.fetch_archive(archive, self.directory)

    def rejected(self, message, **kwargs):
        with self.assertRaisesRegex(environment_record.RecordError, message):
            self.fetch(**kwargs)

    def test_command_preserves_the_original_protections(self):
        self.assertEqual(self.fetch(), self.DATA)
        (command, env, timeout), = self.calls
        self.assertEqual(command[:2], ["curl", "-q"])  # -q first: no curl configuration file
        for option, value in (("--proto", "=https"), ("--max-time", "120"), ("--max-filesize", "1000000")):
            self.assertEqual(command[command.index(option) + 1], value)
        self.assertIn("--fail", command)
        self.assertFalse({"-L", "--location", "-k", "--insecure", "-x", "--proxy"} & set(command))
        self.assertEqual(set(env), {"PATH", "HOME", "LANG"})  # no inherited proxy
        self.assertEqual(timeout, 180)

    def test_other_scheme_or_host_is_rejected_before_any_command(self):
        for url in (self.URL.replace("https:", "http:"), "https://example.org/Fabric3-1.tar.gz"):
            with self.subTest(url):
                self.rejected("not HTTPS on", url=url)
        self.assertEqual(self.calls, [])

    def test_failure_or_timeout_is_rejected(self):
        for code in (22, 28, 63, 124):  # HTTP error, curl time limit, size limit, outer timeout
            with self.subTest(code):
                self.rejected(f"failed with exit {code}", code=code)

    def test_redirect_response_and_wrong_content_are_rejected_by_the_hash(self):
        for body in (b"<html>301 Moved Permanently</html>", b""):
            with self.subTest(body):
                self.rejected("differs from the pin", body=body)

    def test_oversized_content_is_rejected_even_with_a_matching_hash(self):
        with mock.patch.object(reference_check, "MAX_ARCHIVE_BYTES", len(self.DATA) - 1):
            self.rejected("differs from the pin")


class OperatingSystemTests(Base):
    def test_only_the_declared_runner_distribution_is_accepted(self):
        def release(distribution, version):
            return mock.patch.object(reference_check.platform, "freedesktop_os_release",
                                     return_value={"ID": distribution, "VERSION_ID": version})
        with release("ubuntu", "24.04"):
            reference_check.check_os()
        for other in (("ubuntu", "26.04"), ("debian", "13")):
            with self.subTest(other), release(*other):
                self.rejected("not ubuntu 24.04", reference_check.check_os)


class ConsistencyTests(Base):
    def report(self):
        record, manifest = self.fx.load()
        return record.report()[1], manifest

    def test_report_matches_the_manifest(self):
        reference_check.compare_report(*self.report())

    def test_version_artifact_hash_missing_and_extra_are_rejected(self):
        changes = {"version": lambda e: e[0].update(version="9"), "sha256": lambda e: e[0].update(sha256="0" * 64),
                   "artifact": lambda e: e[0].update(artifact="other.whl"), "missing": lambda e: e.pop(),
                   "extra": lambda e: e.append({**e[0], "name": "zzz"})}
        for label, change in changes.items():
            with self.subTest(label):
                items, manifest = self.report()
                change(manifest["index_distributions"])
                self.rejected("differ from the manifest", reference_check.compare_report, items, manifest)

    def commands(self, freeze=None):
        def fake(command, cwd, env, timeout):
            if command[-1] == "check":
                return 0, "No broken requirements found.\n"
            if "freeze" in command:
                return 0, freeze or self.fx.read(f"{self.fx.inst}/pip-freeze-raw.txt")
            return 0, "ok\n"
        os.remove(self.fx.path(f"{self.fx.ci_work}/pip-freeze-raw.txt"))
        return mock.patch.object(reference_check, "run", fake)

    def test_consistency_passes_without_comparing_built_wheel_hashes(self):
        self.fx.edit_manifest(lambda m: m["vcs_distributions"][0]["locally_built_wheel"].update(sha256="0" * 64))
        with self.commands():
            reference_check.consistency(*self.fx.load())

    def test_extra_installed_distribution_is_rejected(self):
        info = f"{self.fx.ci_venv}/{synthetic.SITE}/intruder-1.dist-info/METADATA"
        self.fx.write(info, "Metadata-Version: 2.1\nName: intruder\nVersion: 1\n")
        with self.commands():
            self.rejected("installed distributions differ", reference_check.consistency, *self.fx.load())


class ProvenanceTests(Base):
    def run_programs(self):
        """Run the embedded programs with this interpreter on the synthetic site-packages."""
        site = self.fx.path(f"{self.fx.ci_venv}/{synthetic.SITE}")

        def fake(command, cwd, env, timeout):
            args = command[command.index("-c"):]
            done = subprocess.run([sys.executable, "-B", "-S", *args], cwd=cwd, text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, env={**env, "PYTHONPATH": site})
            return done.returncode, done.stdout
        return mock.patch.object(reference_check, "run", fake)

    def test_installed_files_match_the_commit_and_the_archive(self):
        with self.run_programs():
            reference_check.provenance(*self.fx.load())

    def test_modified_or_extra_installed_file_is_rejected(self):
        for rel, label in (("dagon/task.py", "DAGonStar"), ("fabric/api.py", "Fabric3")):
            with self.subTest(label):
                path = f"{self.fx.ci_venv}/{synthetic.SITE}/{rel}"
                original = self.fx.read(path)
                self.fx.write(path, original + "# changed\n")
                for name in ("provenance.txt", "fabric3-provenance.txt"):
                    with contextlib.suppress(FileNotFoundError):
                        os.remove(self.fx.path(f"{self.fx.ci_work}/{name}"))
                with self.run_programs():
                    self.rejected(f"{label} provenance failed", reference_check.provenance, *self.fx.load())
                self.fx.write(path, original)

    def test_results_or_generator_differing_from_the_manifest_are_rejected(self):
        self.fx.edit_manifest(lambda m: m["build_backend"]["observed_wheel_generator"].update(dagonstar="other"))
        with self.run_programs():
            self.rejected("another wheel generator", reference_check.provenance, *self.fx.load())


class SmokeTests(Base):
    def smoke(self, listeners="", snapshots=("a", "a"), effect=None, fail=None):
        taken = iter(snapshots)
        calls = []

        def fake(command, cwd, env, timeout):
            calls.append((command, env))
            if command[0] == "ss":
                return 0, listeners
            if reference_check.SNAPSHOT in command:
                return 0, next(taken)
            if effect:
                effect(env)
            return (1, "boom\n") if fail else (0, "usage: x\n")

        with mock.patch.object(reference_check, "run", fake):
            reference_check.smoke(*self.fx.load())
        return calls

    def test_protections_are_applied_to_every_phase(self):
        calls = self.smoke()
        phases = [(c, e) for c, e in calls if "-I" in c and reference_check.SNAPSHOT not in c]
        self.assertEqual(len(phases), 4)  # imports and three --help
        for _, env in phases:
            self.assertEqual(env["https_proxy"], "http://127.0.0.1:9")
            self.assertTrue(env["DOCKER_HOST"].endswith("/no-docker.sock"))
            self.assertTrue(env["KUBECONFIG"].endswith("/no-kubeconfig"))
            self.assertFalse([k for k in env if k.startswith(("GITHUB_", "ACTIONS_", "RUNNER_"))])
        self.assertFalse([c for c, _ in calls if "unittest" in c or "pytest" in c])

    def test_listener_on_the_proxy_port_stops_before_any_import(self):
        self.rejected("listens on port 9", self.smoke, "LISTEN 0 1 127.0.0.1:9\n")

    def test_endpoint_created_during_a_phase_is_rejected(self):
        def create(env):
            open(env["KUBECONFIG"], "w").close()
        self.rejected("no-kubeconfig exists", lambda: self.smoke(effect=create))

    def test_venv_or_fork_change_is_rejected_also_after_a_failure(self):
        self.rejected("changed: venv", lambda: self.smoke(snapshots=("a", "b")))
        self.rejected("changed: forks",
                      lambda: self.smoke(effect=lambda env: self.fx.write("DAGonWeb/new", "x")))
        os.remove(self.fx.path("DAGonWeb/new"))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.rejected("imports failed", lambda: self.smoke(snapshots=("a", "b"), fail=True))
        self.assertIn("venv_or_forks_changed=venv", output.getvalue())


class EmbeddedProgramTests(unittest.TestCase):
    def test_embedded_programs_compile(self):
        for name in ("PLATFORM_PROBE", "INTERPRETER_CHECK", "LOCATIONS", "DAGONSTAR_PROVENANCE",
                     "FABRIC3_PROVENANCE", "SNAPSHOT", "IMPORTS", "APP_IMPORTS", "CONTRACT"):
            with self.subTest(name):
                compile(getattr(reference_check, name), name, "exec")


if __name__ == "__main__":
    unittest.main()
