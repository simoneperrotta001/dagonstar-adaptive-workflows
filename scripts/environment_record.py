#!/usr/bin/env python3
"""Resolved constraints and provenance manifest of a reference environment.

Reads a record specification (environments/<id>/record.json), the requirement
files it names and the local evidence of one installation and one smoke run,
verifies that they agree, and produces two publishable files next to the
specification: constraints.txt (index distributions only) and manifest.json.

  check-spec SPEC    verify the declared inputs, before anything is installed
  check-report SPEC  verify the pip installation report against the declarations
  generate SPEC      verify all evidence and write the two files; never overwrites
  verify SPEC        verify all evidence and compare byte for byte with the files

Any missing or inconsistent evidence is an error and nothing is written.
Installed distributions are read from their metadata only: no installed package
is imported or executed. The output is deterministic and is rejected if the
confidentiality scan of review_export.py, or a local path or URL check, matches.

The tool uses the standard library and Git, needs no network and installs
nothing. It records evidence; it does not establish binary reproducibility.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)  # sibling modules, also under python -I

import environment_spec  # noqa: E402
import review_export  # noqa: E402

VERSION = "1.0"
SPEC_DIR = environment_spec.SPEC_DIR
PYTHON = ("cpython", "3.12.3", "Linux", "x86_64")
PIP_VERSION = "24.0"
INDEX_HOST = "files.pythonhosted.org"
INSTALL_PHASES = ("preflight", "environment", "artifact", "install", "report", "consistency",
                  "provenance", "fabric3-provenance")
ARCHIVE_NAME = "fabric3"  # the only authorized direct source archive
FORKS = ("dagonstar", "DAGonWeb")
INTERPRETER_CHECKS = {"include_system_site_packages_false", "user_site_disabled", "in_venv", "purelib_in_venv"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")
SPEC_REQUIRED = {"environment_id", "venv", "installation_evidence", "smoke_evidence", "libc", "requirements",
                 "fabric3_pin", "build_constraints", "build_constraints_status", "dagonstar", "repositories",
                 "scripts", "scripts_recorded_in_evidence", "smoke", "limitations"}
SPEC_OPTIONAL = {"derivation", "application"}

HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
NAME = r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?"
PINNED = re.compile(rf"(?P<name>{NAME})==(?P<version>[A-Za-z0-9.!+_-]+)\Z")
VCS = re.compile(rf"(?P<name>{NAME})(?:\[(?P<extras>[A-Za-z0-9_,-]+)\])? @ git\+(?P<url>https://[^\s@#]+)"
                 r"@(?P<commit>[0-9a-f]{40})\Z")
ARCHIVE = re.compile(rf"(?P<name>{NAME}) @ (?P<url>https://[^\s@#]+)#sha256=(?P<sha>[0-9a-f]{{64}})\Z")
PHASE = re.compile(r"(?P<time>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) (?P<name>[A-Za-z0-9._-]+) "
                   r"exit=(?P<exit>\d+)(?: seconds=(?P<seconds>\d+\.\d+))?\Z")
URL_CREDENTIALS = re.compile(r"[a-z][a-z0-9+.-]*://[^/\s\"]*@", re.IGNORECASE)
LOCAL_PATH = re.compile(r"file:|(?<![A-Za-z0-9._/-])/(?:home|Users|tmp|var|root|mnt|media|srv|opt|data|scratch)(?:/|\b)")


class RecordError(Exception):
    pass


def need(condition, message):
    if not condition:
        raise RecordError(message)


canonical = environment_spec.canonical
sha256 = review_export.sha256


class Record:
    def __init__(self, root, spec_rel):
        self.root = os.path.realpath(root)
        self.spec_rel = self.relative(spec_rel, "the specification path")
        need(spec_rel.startswith(SPEC_DIR + "/") and spec_rel.endswith("/record.json"),
             f"the specification must be {SPEC_DIR}/<environment-id>/record.json")
        spec = self.json(spec_rel)
        need(isinstance(spec, dict) and SPEC_REQUIRED <= set(spec) <= SPEC_REQUIRED | SPEC_OPTIONAL,
             f"{spec_rel} must define {', '.join(sorted(SPEC_REQUIRED))}"
             f" and may define {', '.join(sorted(SPEC_OPTIONAL))}")
        self.spec = spec
        self.env_id = spec["environment_id"]
        self.directory = os.path.dirname(spec_rel)
        need(self.directory == f"{SPEC_DIR}/{self.env_id}", "environment_id differs from the specification directory")
        for key, prefix in (("venv", "venvs/"), ("installation_evidence", "exports/evidence/"),
                            ("smoke_evidence", "exports/evidence/")):
            need(self.relative(spec[key], key).startswith(prefix), f"{key} must lie under {prefix}")
        need(spec["installation_evidence"] != spec["smoke_evidence"], "installation and smoke evidence must differ")
        self.constraints_path = f"{self.directory}/constraints.txt"
        self.manifest_path = f"{self.directory}/manifest.json"

    # ------------------------------------------------------------ files

    def relative(self, value, what):
        try:
            return environment_spec.relative_path(value, what)
        except environment_spec.SpecError as exc:
            raise RecordError(str(exc)) from None

    def path(self, rel):
        """Resolve a relative path, refusing symbolic links on the way."""
        self.relative(rel, "a path")
        path = os.path.join(self.root, *rel.split("/"))
        need(os.path.realpath(path) == path, f"{rel} must not involve symbolic links")
        return path

    def bytes(self, rel):
        try:
            with open(self.path(rel), "rb") as fh:
                return fh.read()
        except OSError as exc:
            raise RecordError(f"cannot read {rel}: {exc.strerror}") from None

    def text(self, rel):
        try:
            return self.bytes(rel).decode("utf-8")
        except UnicodeDecodeError:
            raise RecordError(f"{rel} is not valid UTF-8") from None

    def json(self, rel):
        try:
            return json.loads(self.text(rel))
        except ValueError:
            raise RecordError(f"{rel} is not valid JSON") from None

    def entries(self, rel):
        return [line for line in self.text(rel).splitlines() if line.strip() and not line.startswith("#")]

    def evidence(self, key, name):
        return f"{self.spec[key]}/{name}"

    def git(self, repository, *args):
        repo = self.path(repository)
        res = environment_spec.git(repo, "rev-parse", "--show-toplevel") if os.path.isdir(repo) else None
        need(res is not None and res.returncode == 0
             and os.path.realpath(res.stdout.decode("utf-8", "replace").strip()) == repo,
             f"{repository} is not the top-level directory of a Git repository")
        res = environment_spec.git(repo, *args)
        need(res.returncode == 0, f"git {args[0]} failed in {repository}: the referenced object is not available")
        return res.stdout.decode("utf-8", "replace")

    # ------------------------------------------------------------ declared inputs

    def repositories(self):
        repositories = self.spec["repositories"]
        need(isinstance(repositories, dict) and set(repositories) == {"coordination", *FORKS},
             "repositories must describe coordination, dagonstar and DAGonWeb")
        for name in FORKS:
            need(HEX40.match(str(repositories[name].get("head"))), f"repositories.{name}.head must be a full SHA-1")
        return repositories

    def requirement_files(self):
        """Return the declared requirement files, after verifying those taken from a fork commit."""
        entries = self.spec["requirements"]
        need(isinstance(entries, list) and entries, "requirements must be a non-empty list")
        files = []
        for entry in entries:
            need(isinstance(entry, dict) and set(entry) in ({"path"}, {"path", "repository", "commit", "blob"}),
                 "a requirements entry defines path, or path, repository, commit and blob")
            path = self.relative(entry["path"], "requirements.path")
            if "repository" in entry:
                repository = entry["repository"]
                need(repository in FORKS and path.startswith(repository + "/"), f"{path} does not lie in its repository")
                need(HEX40.match(str(entry["commit"])) and HEX40.match(str(entry["blob"])),
                     f"{path}: commit and blob must be full SHA-1 values")
                blob = self.git(repository, "rev-parse", "--verify", f"{entry['commit']}:{path.split('/', 1)[1]}").strip()
                need(blob == entry["blob"], f"{path} at the pinned commit is not the expected blob")
                data = self.bytes(path)
                need(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == blob,
                     f"{path} in the working tree differs from the pinned commit")
            else:
                need(path.startswith(self.directory + "/") or path.startswith(SPEC_DIR + "/"),
                     f"{path} needs repository, commit and blob")
            files.append(path)
        need(len(set(files)) == len(files), "a requirements file is listed twice")
        return files

    def declarations(self):
        """Parse the requirement files and the pin: index pins, VCS and archive declarations."""
        files = self.requirement_files()
        pins, vcs, archives, reached = {}, {}, {}, set()

        def declare(name, table, value):
            name = canonical(name)
            need(name not in pins and name not in vcs and name not in archives, f"{name} is declared twice")
            table[name] = value

        def read(path):
            need(path in files, f"{path} is included but not listed in requirements")
            need(path not in reached, f"{path} is included twice")
            reached.add(path)
            for line in self.entries(path):
                if line.startswith("-r "):
                    read(os.path.normpath(os.path.join(os.path.dirname(path), line[3:].strip())).replace(os.sep, "/"))
                    continue
                pinned, source = PINNED.match(line), VCS.match(line)
                if pinned:
                    declare(pinned["name"], pins, pinned["version"])
                elif source:
                    declare(source["name"], vcs, {"url": source["url"], "commit": source["commit"],
                                                  "extras": sorted(filter(None, (source["extras"] or "").split(",")))})
                else:
                    raise RecordError(f"{path} contains a requirement that is neither name==version nor a "
                                      "commit-pinned Git source")

        read(files[0])
        need(reached == set(files), "not every listed requirements file is included from the first one")
        pin = self.entries(self.spec["fabric3_pin"])
        match = ARCHIVE.match(pin[0]) if len(pin) == 1 else None
        need(match and canonical(match["name"]) == ARCHIVE_NAME, "the pin file must contain one fabric3 URL with SHA-256")
        need(urllib.parse.urlparse(match["url"]).netloc == INDEX_HOST, f"the fabric3 archive is not on {INDEX_HOST}")
        declare(match["name"], archives, {"url": match["url"], "sha256": match["sha"]})
        dagonstar = self.spec["dagonstar"]
        need(set(vcs) == {"dagonstar"}, "exactly one Git source, dagonstar, must be declared")
        need({k: vcs["dagonstar"][k] for k in ("url", "commit")} == {k: dagonstar.get(k) for k in ("url", "commit")},
             "the DAGonStar declaration differs from the specification")
        return files, pins, vcs, archives

    def build_constraints(self):
        pins = {}
        for line in self.entries(self.spec["build_constraints"]):
            match = PINNED.match(line)
            need(match, "build constraints must be name==version")
            pins[canonical(match["name"])] = match["version"]
        need(set(pins) == {"setuptools", "wheel"}, "build constraints must pin setuptools and wheel")
        return pins

    def check_spec(self):
        declared = self.declarations()
        self.build_constraints()
        repositories = self.repositories()
        commit = self.spec["dagonstar"]["commit"]
        need(self.git("dagonstar", "rev-parse", "--verify", commit + "^{commit}").strip() == commit,
             "the DAGonStar commit is not available")
        if "derivation" in self.spec:
            try:
                derived = environment_spec.check(self.root, self.spec["derivation"])
            except environment_spec.SpecError as exc:
                raise RecordError(f"derivation: {exc}") from None
            need(derived["output"] == declared[0][0], "the derivation output is not the installed requirements file")
            need(derived["replacement_declaration"].endswith("@" + commit), "the derivation declares another commit")
        application = self.spec.get("application")
        if application is not None:
            need(set(application) == {"repository", "commit", "note"} and application["repository"] == "DAGonWeb",
                 "application defines repository (DAGonWeb), commit and note")
            need(application["commit"] == repositories["DAGonWeb"]["head"], "application commit differs from the fork head")
        return declared

    # ------------------------------------------------------------ evidence

    def report(self):
        """Verify the pip installation report against the declarations."""
        _, pins, vcs, archives = self.check_spec()
        report = self.json(self.evidence("installation_evidence", "pip-report.json"))
        try:
            env = report["environment"]
            observed = (env["implementation_name"], env["python_full_version"], env["platform_system"],
                        env["platform_machine"])
            need(observed == PYTHON, "unexpected interpreter or platform in the installation report")
            need(report["pip_version"] == PIP_VERSION, "unexpected pip version in the installation report")
            items = {}
            for item in report["install"]:
                name = canonical(item["metadata"]["name"])
                need(name not in items, f"{name} appears twice in the report")
                info = item["download_info"]
                record = {"name": name, "display": item["metadata"]["name"], "version": item["metadata"]["version"],
                          "requested": bool(item.get("requested")), "extras": sorted(item.get("requested_extras") or [])}
                if name in vcs:
                    source = info.get("vcs_info", {})
                    need(info.get("url") == vcs[name]["url"] and source.get("vcs") == "git"
                         and source.get("commit_id") == vcs[name]["commit"], f"{name}: unexpected Git source or commit")
                    need(record["extras"] == vcs[name]["extras"], f"{name}: unexpected extras")
                    record["kind"] = "vcs"
                else:
                    need("vcs_info" not in info and "dir_info" not in info, f"{name}: unexpected source kind")
                    digest = info["archive_info"]["hashes"]["sha256"]
                    need(HEX64.match(str(digest)), f"{name}: missing artifact SHA-256")
                    url = urllib.parse.urlparse(info["url"])
                    need(url.scheme == "https" and url.netloc == INDEX_HOST and not url.query and not url.fragment,
                         f"{name}: artifact does not come from {INDEX_HOST}")
                    record["sha256"] = digest
                    if name in archives:
                        need(item.get("is_direct") and info["url"] == archives[name]["url"]
                             and digest == archives[name]["sha256"], f"{name}: differs from the pinned archive")
                        record["kind"] = "archive"
                    else:
                        need(not item.get("is_direct") and url.path.endswith(".whl"), f"{name}: expected an index wheel")
                        record["artifact"] = os.path.basename(url.path)
                        record["kind"] = "wheel"
                if name in pins:
                    need(record["version"] == pins[name], f"{name}: resolved version differs from the declared pin")
                items[name] = record
        except (KeyError, TypeError, AttributeError):
            raise RecordError("the installation report lacks expected fields") from None
        declared = set(pins) | set(vcs) | set(archives)
        need(declared <= set(items), f"declared but not installed: {', '.join(sorted(declared - set(items)))}")
        requested = {name for name, item in items.items() if item["requested"]}
        need(requested == declared, "requested distributions differ from the declared ones: "
             + ", ".join(sorted(requested ^ declared)))
        return report, items, pins, vcs, archives

    def phases(self, key, expected, timed):
        rel = self.evidence(key, "phases.txt")
        result = []
        for line in self.text(rel).splitlines():
            match = PHASE.match(line)
            need(match, f"unexpected line in {rel}")
            entry = {"phase": match["name"], "ended_utc": match["time"], "exit": int(match["exit"])}
            if timed and match["seconds"]:
                entry["seconds"] = float(match["seconds"])
            result.append(entry)
        need([e["phase"] for e in result] == list(expected), f"{rel} does not list exactly the expected phases")
        need(all(e["exit"] == 0 for e in result), f"{rel} records a failed phase")
        return result

    def key_values(self, rel):
        return dict(line.split("=", 1) for line in self.text(rel).splitlines() if re.match(r"[a-z_]+=", line))

    def installed(self, items):
        """Read the installed distributions from metadata only."""
        site = self.path(f"{self.spec['venv']}/lib/python3.12/site-packages")
        config = self.text(f"{self.spec['venv']}/pyvenv.cfg").splitlines()
        need("include-system-site-packages = false" in config, "the venv includes system site-packages")
        found = {}
        for dist in importlib.metadata.distributions(path=[site]):
            name = canonical(dist.metadata["Name"])
            need(name not in found, f"{name} is installed twice")
            found[name] = dist
        expected = {name: item["version"] for name, item in items.items()}
        need("pip" not in expected, "pip must not be part of the resolution")
        expected["pip"] = PIP_VERSION
        versions = {name: dist.version for name, dist in found.items()}
        differing = sorted(n for n in set(versions) | set(expected) if versions.get(n) != expected.get(n))
        need(not differing, "installed distributions differ from the report: " + ", ".join(differing))
        frozen = {}
        for line in self.text(self.evidence("installation_evidence", "pip-freeze-raw.txt")).splitlines():
            match = re.match(rf"({NAME})(==| @ )(\S+)", line)
            need(match, "unexpected line in the pip freeze evidence")
            frozen[canonical(match[1])] = match[3] if match[2] == "==" else None
        need(set(frozen) == set(expected) and all(v is None or v == expected[n] for n, v in frozen.items()),
             "the pip freeze evidence differs from the installed distributions")
        return found

    def direct_url(self, dist, name):
        text = dist.read_text("direct_url.json")
        need(text is not None, f"{name}: direct_url.json is missing")
        try:
            return json.loads(text)
        except ValueError:
            raise RecordError(f"{name}: direct_url.json is not valid JSON") from None

    def provenance(self, vcs, archives, found, items):
        for name, dist in found.items():
            need((dist.read_text("direct_url.json") is not None) == (name in vcs or name in archives),
                 f"{name}: unexpected presence or absence of direct_url.json")
        commit = vcs["dagonstar"]["commit"]
        url = self.direct_url(found["dagonstar"], "dagonstar")
        need(url.get("url") == vcs["dagonstar"]["url"] and url.get("vcs_info", {}).get("commit_id") == commit,
             "dagonstar: installed direct_url.json differs from the declaration")
        for name, archive in archives.items():
            url = self.direct_url(found[name], name)
            need(url.get("url") == archive["url"] and url.get("archive_info", {}).get("hashes") == {"sha256": archive["sha256"]},
                 f"{name}: installed direct_url.json differs from the pin")
            copy = self.evidence("installation_evidence", "artifacts/" + os.path.basename(urllib.parse.urlparse(archive["url"]).path))
            need(sha256(self.bytes(copy)) == archive["sha256"], f"{name}: the preserved archive has another SHA-256")

        rel = self.evidence("installation_evidence", "provenance.txt")
        text = self.text(rel)
        need(f"commit_id {commit}" in text.splitlines(), f"{rel} records another commit")
        counts = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", text)}
        not_packaged = [line.split(" ", 1)[1] for line in text.splitlines() if line.startswith("not_packaged_by_metadata ")]
        tracked = self.git("dagonstar", "ls-tree", "-r", "--name-only", commit, "dagon/").splitlines()
        try:
            need(counts["tracked"] == len(tracked) and set(not_packaged) <= set(tracked)
                 and counts["not_packaged_by_metadata"] == len(not_packaged)
                 and counts["expected"] == counts["installed"] == len(tracked) - len(not_packaged) > 0
                 and counts["missing"] == counts["extra"] == counts["differing"] == 0,
                 f"{rel} is incomplete or inconsistent with the commit")
            dagonstar = {"tracked_files_under_dagon": counts["tracked"], "expected": counts["expected"],
                         "identical": counts["installed"], "not_packaged": not_packaged}
            rel = self.evidence("installation_evidence", "fabric3-provenance.txt")
            text = self.text(rel)
            counts = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", text)}
            tops = [line.split()[1:] for line in text.splitlines() if line.startswith("top_level ")]
            need(counts["expected"] == counts["installed"] > 0 and len(tops) == 1
                 and counts["missing"] == counts["extra"] == counts["differing"] == 0, f"{rel} is incomplete or inconsistent")
        except KeyError:
            raise RecordError(f"{rel} lacks expected counts") from None
        fabric3 = {"modules_expected": counts["expected"], "identical_to_archive": counts["installed"], "top_level": tops[0]}
        return {"status": "passed", "dagonstar": dagonstar, "fabric3": fabric3}

    def smoke(self):
        smoke = self.spec["smoke"]
        need(set(smoke) == {"scope", "phases", "forks_unchanged"}, "smoke defines scope, phases and forks_unchanged")
        phases = self.phases("smoke_evidence", smoke["phases"], False)
        result = self.key_values(self.evidence("smoke_evidence", "result.txt"))
        need(result.get("smoke_exit") == "0" and result.get("venv_unchanged") == "yes", "the smoke result is not a pass")
        if smoke["forks_unchanged"]:
            need(result.get("forks_unchanged") == "yes", "the smoke does not show unchanged forks")
        text = self.text(self.evidence("smoke_evidence", "result.txt"))
        snapshots = []
        for label in ("before", "after"):
            data = self.bytes(self.evidence("smoke_evidence", f"venv-{label}.jsonl"))
            line = f"snapshot_{label} entries={len(data.splitlines())} sha256={sha256(data)}"
            need(data and line in text.splitlines(), f"the {label} snapshot differs from the smoke result")
            snapshots.append(data)
        need(snapshots[0] == snapshots[1], "the venv snapshots differ")
        imports = self.text(self.evidence("smoke_evidence", "imports.txt")).splitlines()
        need("fabric_imported False" in imports and not any(line.endswith(" OUTSIDE") for line in imports),
             "the import evidence is incomplete or shows an import outside the venv")
        record = {"status": "passed", "scope": smoke["scope"], "venv_unchanged": True, "fabric_imported": False}
        if smoke["forks_unchanged"]:
            record["forks_unchanged"] = True
        record["phases"] = phases
        return record

    def build(self):
        """Verify all evidence and return the constraints and manifest texts."""
        report, items, pins, vcs, archives = self.report()
        repositories = self.repositories()
        inst = "installation_evidence"
        install_phases = self.phases(inst, INSTALL_PHASES, True)
        need(all("seconds" in e for e in install_phases[1:]), "installation phase durations are missing")
        smoke = self.smoke()

        heads = dict(line.split(" ", 1) for line in self.text(self.evidence(inst, "repository-heads.txt")).splitlines())
        need(set(heads) == {".", *FORKS} and all(HEX40.match(v) for v in heads.values()), "repository heads are incomplete")
        for name in FORKS:
            need(heads[name] == repositories[name]["head"], f"{name} HEAD at installation differs from the specification")

        need(self.text(self.evidence(inst, "pip-check.txt")).strip() == "No broken requirements found.", "pip check did not pass")
        need(self.text(self.evidence(inst, "pip-version.txt")).startswith(f"pip {PIP_VERSION} "), "unexpected pip version")
        checks = dict(line.rsplit(" ", 1) for line in self.text(self.evidence(inst, "interpreter.txt")).splitlines())
        need(INTERPRETER_CHECKS <= set(checks) and set(checks.values()) == {"ok"}, "interpreter checks are incomplete or failed")
        source_builds = self.text(self.evidence(inst, "source-builds.txt")).split()
        need(source_builds == sorted([*vcs, *archives]), "source builds differ from the declared source distributions")
        log = self.text(self.evidence(inst, "pip-install.txt"))
        started = {canonical(n) for n in re.findall(rf"^ *Building wheel for ({NAME}) .*: started$", log, re.M)}
        need(started == set(source_builds), "the installation log shows other source builds")

        found = self.installed(items)
        provenance = self.provenance(vcs, archives, found, items)

        def built_wheel(name):
            match = re.search(rf"Created wheel for {name}: filename=(\S+) size=\d+ sha256=([0-9a-f]{{64}})", log, re.I)
            need(match, f"{name}: the built wheel is not in the installation log")
            return {"filename": match[1], "sha256": match[2], "note": "built locally; not expected to be reproducible"}

        def generator(name):
            match = re.search(r"^Generator: (.*)$", found[name].read_text("WHEEL") or "", re.M)
            need(match, f"{name}: the wheel generator is not recorded")
            return match[1]

        libc = os.confstr("CS_GNU_LIBC_VERSION")
        need(libc == self.spec["libc"], "the libc of this host differs from the specification")
        index = sorted(({k: item[k] for k in ("name", "version", "artifact", "sha256")}
                        for item in items.values() if item["kind"] == "wheel"), key=lambda e: e["name"])
        day = install_phases[[e["phase"] for e in install_phases].index("install")]["ended_utc"][:10]
        dates = []
        for stamp in sorted({day, *(p["ended_utc"][:10] for p in smoke["phases"])}):
            year, month, number = stamp.split("-")
            dates.append(f"{int(number)} {MONTHS[int(month) - 1]} {year}")
        year, month, number = day.split("-")
        install_date = f"{int(number)} {MONTHS[int(month) - 1]} {year}"
        files = self.requirement_files()
        source = os.path.basename(files[0]) if files[0].startswith(self.directory + "/") else files[0]
        archive_label = ", ".join(items[name]["display"] for name in sorted(archives))

        constraints = "".join(
            [f"# Resolved constraints of reference environment {self.env_id}, derived from the installation report of {install_date}.\n",
             f"# Scope: CPython {PYTHON[1]}, {PYTHON[2]} {PYTHON[3]}, {libc}; markers already evaluated.\n",
             f"# Index distributions only. DAGonStar (Git commit, {source}), {archive_label} (URL and SHA-256, "
             f"../{os.path.basename(self.spec['fabric3_pin'])}),\n",
             f"# pip and the build backend (../{os.path.basename(self.spec['build_constraints'])}) are specified elsewhere. "
             "No reinstallation from this file\n",
             "# has been verified. Artifact names and hashes are in manifest.json.\n"]
            + [f"{e['name']}=={e['version']}\n" for e in index])

        specifications = [*files, *([self.spec["derivation"]] if "derivation" in self.spec else []),
                          self.spec["fabric3_pin"], self.spec["build_constraints"]]
        specifications = [{"path": p, "sha256": sha256(self.bytes(p))} for p in specifications]
        specifications.append({"path": self.constraints_path, "sha256": sha256(constraints.encode())})
        scripts = {}
        need(set(self.spec["scripts"]) == {"installation", "smoke"}, "scripts defines installation and smoke")
        for key, evidence in (("installation", inst), ("smoke", "smoke_evidence")):
            path = self.spec["scripts"][key]
            digest = sha256(self.bytes(path))
            if self.spec["scripts_recorded_in_evidence"]:
                recorded = self.text(self.evidence(evidence, "script-sha256.txt")).strip()
                need(recorded == digest, f"the {key} script differs from the one recorded when it ran")
            scripts[key] = {"path": path, "sha256": digest, "published": False}

        coordination = {"head": heads["."]}
        coordination.update({k: v for k, v in repositories["coordination"].items() if k == "note"})
        manifest = {
            "environment_id": self.env_id,
            "recorded_from": f"installation and smoke evidence of {' and '.join(dates)}; nothing was reinstalled",
            "location": self.spec["venv"],
            "platform": {"implementation": PYTHON[0], "python": PYTHON[1], "system": PYTHON[2], "machine": PYTHON[3],
                         "libc": libc, "pip": PIP_VERSION},
            "isolation": {"include_system_site_packages": False, "user_site_enabled": False},
            **({"application": {"repository": self.spec["application"]["repository"],
                                "commit": self.spec["application"]["commit"], "installed": False,
                                "note": self.spec["application"]["note"]}} if "application" in self.spec else {}),
            "repositories_at_installation": {"coordination": coordination,
                                             **{name: repositories[name] for name in FORKS}},
            "specifications": specifications,
            "scripts": scripts,
            "vcs_distributions": [{"name": name, "version": items[name]["version"], "url": vcs[name]["url"],
                                   "commit_id": vcs[name]["commit"], "extras": vcs[name]["extras"],
                                   "locally_built_wheel": built_wheel(name)} for name in sorted(vcs)],
            "url_archive_distributions": [{"name": name, "version": items[name]["version"], "url": archives[name]["url"],
                                           "archive_sha256": archives[name]["sha256"],
                                           "locally_built_wheel": built_wheel(name)} for name in sorted(archives)],
            "index_distributions": index,
            "build_backend": {
                "constraints": self.spec["build_constraints"],
                "constraints_status": self.spec["build_constraints_status"],
                "observed_wheel_generator": {name: generator(name) for name in [*sorted(vcs), *sorted(archives)]},
                "wheel_constraint_observed": bool(
                    re.search(rf"\bwheel[-=]=?{re.escape(self.build_constraints()['wheel'])}\b", log))},
            "results": {
                "installation": {"status": "passed", "report_items": len(report["install"]),
                                 "source_builds": source_builds, "phases": install_phases},
                "dependency_consistency": {"status": "passed", "pip_check": "No broken requirements found.",
                                           "distributions_including_pip": len(found)},
                "provenance": provenance,
                "smoke": smoke,
                "functional_validation": {"status": "not performed"},
            },
            "limitations": self.spec["limitations"],
        }
        distributions = self.text(self.evidence(inst, "distribution-locations.txt")).splitlines()
        need(distributions == [f"distributions={len(found)} outside_venv=0 duplicates=0"],
             "the distribution location evidence differs from the installed distributions")
        manifest_text = json.dumps(manifest, indent=2) + "\n"
        self.confidentiality({self.constraints_path: constraints, self.manifest_path: manifest_text})
        return constraints, manifest_text

    def confidentiality(self, outputs):
        """Reject output that could disclose local paths or confidential data. Matches are not echoed."""
        try:
            scanner = review_export.Scanner(self.root)
        except review_export.ExportError as exc:
            raise RecordError(str(exc)) from None
        extra = tuple(p.lower() for p in (self.root, os.path.realpath(os.path.expanduser("~")), *scanner.protected))
        for name, text in outputs.items():
            findings = scanner.findings(text) + scanner.findings(text.lower(), extra=extra)
            for number, line in enumerate(text.splitlines(), 1):
                if URL_CREDENTIALS.search(line):
                    findings.append((number, "URL with user information"))
                if LOCAL_PATH.search(line):
                    findings.append((number, "local path or file URL"))
            need(not findings, f"confidentiality check failed for {name}: "
                 + "; ".join(sorted({f"line {n}: {kind}" for n, kind in findings})))

    # ------------------------------------------------------------ commands

    def generate(self):
        outputs = dict(zip((self.constraints_path, self.manifest_path), self.build()))
        for rel in outputs:
            need(not os.path.lexists(self.path(rel)), f"{rel} already exists; recorded artifacts are never overwritten")
        for rel, text in outputs.items():
            with open(self.path(rel), "x", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        return list(outputs)

    def verify(self):
        outputs = dict(zip((self.constraints_path, self.manifest_path), self.build()))
        differing = [rel for rel, text in outputs.items() if self.bytes(rel) != text.encode("utf-8")]
        need(not differing, "differs from the evidence: " + ", ".join(differing))
        return list(outputs)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="environment_record.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Generate and verify the resolved constraints and provenance manifest of a reference environment.",
        epilog="Paths are relative to the workspace root. Exit status: 0 on success, 1 on a failed check, 2 on "
               "invalid usage.\n\nexample:\n  python3 scripts/environment_record.py verify "
               "environments/dagonstar-c5ae84a/record.json")
    parser.add_argument("--root", default=os.path.dirname(HERE), help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("check-spec", "verify the declared inputs"),
                       ("check-report", "verify the installation report against the declarations"),
                       ("generate", "write constraints.txt and manifest.json; never overwrites"),
                       ("verify", "compare the existing files with the evidence")):
        command = commands.add_parser(name, help=text)
        command.add_argument("spec", help=f"{SPEC_DIR}/<environment-id>/record.json")
    args = parser.parse_args(argv)
    try:
        record = Record(args.root, args.spec)
        if args.command == "check-spec":
            files, pins, _, _ = record.check_spec()
            print(f"{record.env_id}: inputs verified; requirements files={len(files)} index pins={len(pins)}")
        elif args.command == "check-report":
            items = record.report()[1]
            for name in sorted(items):
                print(f"{items[name]['display']}=={items[name]['version']} {items[name]['kind']} ok")
            print(f"items={len(items)} errors=0")
        elif args.command == "generate":
            print("written: " + ", ".join(record.generate()))
        else:
            print("verified, identical to the evidence: " + ", ".join(record.verify()))
    except RecordError as exc:
        print(f"environment_record.py: error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
