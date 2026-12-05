#!/usr/bin/env python3
"""Deterministic derivation of the integrated DAGonWeb dependency specification.

The integrated reference environment installs DAGonWeb's original
dependencies with a different DAGonStar commit. Its requirements file is
derived from the original DAGonWeb files, read from a pinned commit and never
from the working tree, and differs from them only in the DAGonStar
declaration. A JSON specification under environments/ describes the
derivation.

  derive SPEC  print the derived requirements to standard output
  check SPEC   compare the derived requirements with the committed output file

Every expectation is verified before anything is printed: the commit, the Git
blob of each source file, the exact development requirements, plain
requirement lines only, and a single occurrence of the expected original
declaration. Any difference is an error.

The tool only reads. It uses the standard library and Git, needs no network,
installs nothing and writes no files: redirect the output of derive to update
the committed file, then run check.
"""
import argparse
import json
import os
import re
import subprocess
import sys

VERSION = "1.0"
SPEC_DIR = "environments"
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
DIRECTORY_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
REQUIREMENT_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
SPEC_KEYS = {"repository", "commit", "requirements", "dev_requirements", "package",
             "original_declaration", "replacement_declaration", "output"}

EPILOG = """examples (run from the workspace root):
  print the integrated DAGonWeb requirements:
    python3 scripts/environment_spec.py derive environments/dagonweb-integrated-c5ae84a/derivation.json
  verify the committed file against the derivation:
    python3 scripts/environment_spec.py check environments/dagonweb-integrated-c5ae84a/derivation.json

Paths are relative to the workspace root. Exit status: 0 on success, 1 when a
check or an expectation fails, 2 on invalid usage."""


class SpecError(Exception):
    pass


def git(repo, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    try:
        res = subprocess.run(["git", *args], cwd=repo, env=env, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SpecError(f"git {args[0]} could not run: {exc.__class__.__name__}") from None
    return res


def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def requirement_name(line):
    match = REQUIREMENT_NAME.match(line)
    return canonical(match.group(0)) if match else None


def single_line(value, what):
    if not isinstance(value, str) or not value or value != value.strip() or "\n" in value or "\r" in value:
        raise SpecError(f"{what} must be a non-empty single line without surrounding whitespace")
    return value


def relative_path(value, what):
    if not isinstance(value, str) or not value or value.startswith("/") or "\\" in value:
        raise SpecError(f"{what} must be a relative POSIX path")
    if any(part in ("", ".", "..") for part in value.split("/")):
        raise SpecError(f"{what} must not contain empty, '.' or '..' components")
    return value


def inside_root(root, rel, what):
    """Join a validated relative path to the real root, refusing symbolic links on the way."""
    path = os.path.join(root, *rel.split("/"))
    if os.path.realpath(path) != path:
        raise SpecError(f"{what} must not involve symbolic links")
    return path


def full_sha(value, what):
    if not isinstance(value, str) or not HEX40.match(value):
        raise SpecError(f"{what} must be a full 40-character lowercase SHA-1")
    return value


def load_spec(root, spec_rel):
    relative_path(spec_rel, "the specification path")
    if not spec_rel.startswith(SPEC_DIR + "/") or not spec_rel.endswith(".json"):
        raise SpecError(f"the specification must be a .json file under {SPEC_DIR}/")
    path = inside_root(root, spec_rel, "the specification path")
    try:
        with open(path, encoding="utf-8") as fh:
            spec = json.load(fh)
    except OSError as exc:
        raise SpecError(f"cannot read {spec_rel}: {exc.strerror}") from None
    except ValueError:
        raise SpecError(f"{spec_rel} is not valid UTF-8 JSON") from None
    if not isinstance(spec, dict) or set(spec) != SPEC_KEYS:
        raise SpecError(f"{spec_rel} must define exactly: {', '.join(sorted(SPEC_KEYS))}")
    if not isinstance(spec["repository"], str) or not DIRECTORY_NAME.match(spec["repository"]):
        raise SpecError("repository must be the name of a top-level directory of the workspace")
    full_sha(spec["commit"], "commit")
    for key, extra in (("requirements", set()), ("dev_requirements", {"extra_lines"})):
        entry = spec[key]
        if not isinstance(entry, dict) or set(entry) != {"path", "blob"} | extra:
            raise SpecError(f"{key} must define exactly: {', '.join(sorted({'path', 'blob'} | extra))}")
        relative_path(entry["path"], f"{key}.path")
        full_sha(entry["blob"], f"{key}.blob")
    extra_lines = spec["dev_requirements"]["extra_lines"]
    if not isinstance(extra_lines, list):
        raise SpecError("dev_requirements.extra_lines must be a list")
    for number, line in enumerate(extra_lines, 1):
        single_line(line, f"dev_requirements.extra_lines[{number}]")
    package = canonical(single_line(spec["package"], "package"))
    for key in ("original_declaration", "replacement_declaration"):
        if requirement_name(single_line(spec[key], key)) != package:
            raise SpecError(f"{key} must declare {spec['package']}")
    if spec["original_declaration"] == spec["replacement_declaration"]:
        raise SpecError("replacement_declaration must differ from original_declaration")
    relative_path(spec["output"], "output")
    if not spec["output"].startswith(SPEC_DIR + "/") or not spec["output"].endswith(".txt"):
        raise SpecError(f"output must be a .txt file under {SPEC_DIR}/")
    return spec


def read_source(repo, commit, entry, what):
    res = git(repo, "rev-parse", "--verify", "--quiet", f"{commit}:{entry['path']}")
    if res.returncode != 0:
        raise SpecError(f"{what} {entry['path']} does not exist at commit {commit}")
    blob = res.stdout.decode("ascii", "replace").strip()
    if blob != entry["blob"]:
        raise SpecError(f"{what} {entry['path']} at commit {commit} is blob {blob}, expected {entry['blob']}")
    res = git(repo, "cat-file", "blob", blob)
    if res.returncode != 0:
        raise SpecError(f"cannot read blob {blob}")
    try:
        text = res.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise SpecError(f"{what} {entry['path']} is not valid UTF-8") from None
    if "\r" in text or not text.endswith("\n"):
        raise SpecError(f"{what} {entry['path']} must use LF line endings and end with a newline")
    return text.splitlines()


def derive(root, spec_rel):
    """Return the derived requirements text and the specification, or raise SpecError."""
    root = os.path.realpath(root)
    spec = load_spec(root, spec_rel)
    repo = inside_root(root, spec["repository"], "repository")
    if not os.path.isdir(repo):
        raise SpecError(f"repository {spec['repository']} does not exist")
    res = git(repo, "rev-parse", "--show-toplevel")
    if res.returncode != 0 or os.path.realpath(res.stdout.decode("utf-8", "replace").strip()) != repo:
        raise SpecError(f"{spec['repository']} is not the top-level directory of a Git repository")
    commit = spec["commit"]
    res = git(repo, "rev-parse", "--verify", "--quiet", commit + "^{commit}")
    if res.returncode != 0 or res.stdout.decode("ascii", "replace").strip() != commit:
        raise SpecError(f"commit {commit} is not available in {spec['repository']}")
    req, dev = spec["requirements"], spec["dev_requirements"]
    requirements = read_source(repo, commit, req, "requirements")
    expected_dev = ["-r " + req["path"]] + dev["extra_lines"]
    if read_source(repo, commit, dev, "development requirements") != expected_dev:
        raise SpecError(f"{dev['path']} must contain exactly these lines: {expected_dev}")
    for number, line in enumerate(requirements, 1):
        if not line or line != line.strip() or line.startswith(("#", "-")):
            raise SpecError(f"{req['path']} line {number} is not a plain requirement")
    package = canonical(spec["package"])
    matches = [index for index, line in enumerate(requirements) if requirement_name(line) == package]
    if len(matches) != 1:
        raise SpecError(f"{req['path']} declares {spec['package']} {len(matches)} times, expected exactly once")
    index = matches[0]
    if requirements[index] != spec["original_declaration"]:
        raise SpecError(f"{req['path']} line {index + 1} differs from the expected original declaration")
    requirements[index] = spec["replacement_declaration"]
    header = [
        f"# Generated by scripts/environment_spec.py from {spec_rel}; do not edit.",
        f"# Source: {spec['repository']} {commit}",
        f"#   {req['path']} (blob {req['blob']})",
        f"#   {dev['path']} (blob {dev['blob']}), with -r expanded",
        f"# Only change: the {spec['package']} declaration below replaces",
        f"#   {spec['original_declaration']}",
    ]
    return "\n".join(header + requirements + dev["extra_lines"]) + "\n", spec


def check(root, spec_rel):
    text, spec = derive(root, spec_rel)
    path = inside_root(os.path.realpath(root), spec["output"], "output")
    try:
        with open(path, "rb") as fh:
            current = fh.read()
    except FileNotFoundError:
        raise SpecError(f"{spec['output']} does not exist") from None
    except OSError as exc:
        raise SpecError(f"cannot read {spec['output']}: {exc.strerror}") from None
    if current != text.encode("utf-8"):
        raise SpecError(f"{spec['output']} differs from the derivation; regenerate it with derive")
    return spec


def main(argv=None):
    here = os.path.dirname(os.path.realpath(__file__))
    parser = argparse.ArgumentParser(
        prog="environment_spec.py", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=EPILOG,
        description="Derive and verify the integrated DAGonWeb requirements from pinned original files.")
    parser.add_argument("--root", default=os.path.dirname(here), help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("derive", "print the derived requirements to standard output"),
                       ("check", "compare the derived requirements with the committed output file")):
        command = commands.add_parser(name, help=text)
        command.add_argument("spec", help=f"JSON specification under {SPEC_DIR}/, relative to the workspace root")
    args = parser.parse_args(argv)
    try:
        if args.command == "derive":
            text, _ = derive(args.root, args.spec)
            sys.stdout.write(text)
        else:
            spec = check(args.root, args.spec)
            print(f"{spec['output']} matches the derivation from {args.spec}")
    except SpecError as exc:
        print(f"environment_spec.py: error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
