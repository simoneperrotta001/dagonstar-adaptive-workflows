# Reference environments

Specifications of the three reference environments of Step 24. All use the system CPython 3.12.3 and live as separate virtual environments under the ignored root `venvs/<environment-id>/`. A, B and C are installed and smoke-validated (dependency consistency, provenance, imports and CLI help; for B and C also a signature-level contract between DAGonWeb and DAGonStar), and their constraints and manifests are recorded; Step 24.3 is approved. Full functional baseline validation is pending.

A is installed at `venvs/dagonstar-c5ae84a-attempt2/`: the failed first attempt is preserved at `venvs/dagonstar-c5ae84a/`, which contains only pip and is not a usable environment.

| ID | Configuration | Direct specification |
|---|---|---|
| `dagonstar-c5ae84a` (A) | Standalone DAGonStar `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b` | [dagonstar-c5ae84a/requirements.txt](dagonstar-c5ae84a/requirements.txt) |
| `dagonweb-baseline-efcf77b` (B) | Original DAGonWeb `efcf77b4ebe9dd63debb762349c0c0c57b9f1f29` with its declared DAGonStar `f62ceea7757ae313ce8d7fc6130896c9e7e83326` | The fork's own `DAGonWeb/requirements-dev.txt` at `efcf77b`, unchanged (blobs listed in [derivation.json](dagonweb-integrated-c5ae84a/derivation.json)) |
| `dagonweb-integrated-c5ae84a` (C) | DAGonWeb `efcf77b` with DAGonStar `c5ae84a` | [dagonweb-integrated-c5ae84a/requirements-dev.txt](dagonweb-integrated-c5ae84a/requirements-dev.txt), derived |

As resolved on 5 December 2026, B and C have identical index distributions (65, same artifacts and hashes) and differ in the DAGonStar commit.

C is an integrated compatibility environment. It does not decide where the thesis implementation will live, and its compatibility is not assumed.

## Principles

- DAGonStar is always installed non-editable from Git, pinned to a full commit SHA. Both DAGonStar commits declare version 3.0.0, so the package version is never evidence of the commit: identity is established from the installed `direct_url.json` and from a comparison of the installed files with the Git tree of the commit.
- The forks' requirements and packaging files are never modified. The integrated specification is derived from the original DAGonWeb files read at the pinned commit and replaces only the DAGonStar declaration. Its dependencies are resolved together, in one installation.
- Editable installations are reserved for development, in fork worktrees ([ADR-0003](../docs/adr/0003-git-worktrees.md)).
- [build-constraints.txt](build-constraints.txt) pins the build backend of the source builds. The pins remain provisional: the A installation built DAGonStar and Fabric3 with setuptools 79.0.1, and its evidence does not show the `wheel` pin being exercised.
- [fabric3-pin.txt](fabric3-pin.txt) is installed in the same resolution as each environment's requirements (done for A, B and C). DAGonStar requires `paramiko==3.4.1` and an unversioned `fabric3` whose wheels all require `paramiko<3`; the pin selects the source distribution 1.10.2.post3 by URL and SHA-256. It establishes resolver compatibility only. For B it is an addition next to the fork's unchanged requirements.
- Source SHAs and version pins do not make an installation binary-reproducible. Resolved artifacts are recorded only from real installation evidence.

## Integrated specification

`scripts/environment_spec.py` derives the C requirements from [derivation.json](dagonweb-integrated-c5ae84a/derivation.json). It checks the commit, the Git blob of both source files, the exact development requirements and a single occurrence of the expected original DAGonStar declaration, and fails on any difference. From the workspace root:

```bash
python3 scripts/environment_spec.py check environments/dagonweb-integrated-c5ae84a/derivation.json
python3 scripts/environment_spec.py derive environments/dagonweb-integrated-c5ae84a/derivation.json
```

`derive` prints to standard output. Redirect it to the `output` file named in the specification, then run `check`.

## Recording constraints and provenance

Each environment has a `record.json` naming its requirement files, expected DAGonStar commit, repository SHAs, evidence directories, scripts, smoke phases and limitations. `scripts/environment_record.py` (standard library) verifies it against the local evidence of one installation and one smoke run, then writes `constraints.txt` and `manifest.json`. Dependency lists are never written by hand: direct pins come from the requirement files and resolved versions from the pip report. From the workspace root:

```bash
python3 -B scripts/environment_record.py check-spec environments/<id>/record.json    # before installation
python3 -B scripts/environment_record.py check-report environments/<id>/record.json  # installation report
python3 -B scripts/environment_record.py generate environments/<id>/record.json      # never overwrites
python3 -B scripts/environment_record.py verify environments/<id>/record.json        # byte-for-byte
```

It checks that the requested distributions are exactly the declared ones, the pins, the DAGonStar commit and the fork blobs, artifact origins and SHA-256, installed metadata against report and freeze, phases, provenance counts and smoke snapshots. Installed packages are read as metadata, never imported or executed. Missing or inconsistent evidence and any confidentiality finding abort without writing; the scan is pattern-based. `generate` and `verify` need the local environment and its ignored evidence, so they run only on the machine that holds them. A's `record.json` was added after its approval: `verify` reproduces the approved files unchanged.

DAGonWeb is not installed into B or C: its `pyproject.toml` has no build system, and upstream runs it from the source tree. Their manifests record the application commit separately from the installed distributions.

## Reference CI (R0)

Completed and technically validated on 7 December 2026 at `39e27c81a96c857f5a80df0837ba6d2f1670a53c`: runs `47905353068` (pull request) and `47906469579` (manual dispatch on `main`) passed for A, B and C at the first attempt. [reference-ci.yml](../.github/workflows/reference-ci.yml) and `scripts/reference_check.py` rebuild A, B and C on a GitHub-hosted `ubuntu-24.04` runner from the specifications and `constraints.txt`, then compare with `manifest.json`: platform, installation, dependency consistency, provenance and the import-level smoke. R0 itself runs no upstream test. All commands except `inputs` refuse to run elsewhere.

The validation covers reconstruction and provenance at those two runs, within the limits below. It does not establish that later runs will pass.

Trigger limits: manual dispatch and pull requests that change the workflow, its scripts or the R1 test selection. Changes to specifications, constraints, records, manifests, `environment_record.py`, `environment_spec.py` or the fork SHAs do not start it. Nothing runs on a schedule, so decay stays unnoticed until the next run.

Reconstruction limits:

- It resolves with the recorded constraints; the original installations resolved without them.
- Artifact hashes are compared after installation: a difference is detected, not prevented.
- Hashes of the locally built DAGonStar and Fabric3 wheels are not compared; their installed files are compared with the Git tree and the source archive.
- The build-backend pins stay provisional, and the `wheel` pin is not observed.
- The runner is not a sandbox: builds and imports have network access and `sudo` exists on the image.
- A pass is not binary reproducibility, functional validation or a statement about the original environments. A failure is reported; recorded artifacts are never regenerated to obtain a pass.

## Reference CI (R1)

Completed and technically validated on 8 December 2026 at `ba4fcc2b35d6abbc77ba11092197068738a0bf5f`: runs `48038876972` (pull request) and `48042519628` (manual dispatch on `main`) passed at the first attempt, each with 64 of 64 executions and isolation verified in A, B and C. After the R0 steps, each job runs the tests listed in [reference-tests.json](reference-tests.json) with `scripts/reference_test.py` and `scripts/reference_guard.py`: A 28, B 18 and C 18 (46 distinct), the Phase 4 `strict` selection. A pass requires the executed identifiers to equal the list and every test to pass, with no skip, expected failure, unexpected success, xfail, xpass or deselection.

The tests run as the runner user with group 65534, no supplementary group, no capability and `no_new_privs`, in new network (loopback only), PID and mount namespaces. The step uses `sudo` on the ephemeral GitHub-hosted runner only, to run system programs that create the namespaces and drop privileges; no Python of this repository runs as root. The child verifies this state by inspection before any test. There is no fallback without isolation.

Limits:

- Neither the namespaces nor the Python audit guard is a complete filesystem sandbox. The guard sees audited Python operations only, not native code; the filesystem is not isolated, and filesystem sockets accessible to the user remain reachable by native code.
- Definition-level tests only: no task or workflow execution, scheduler, container, LLM, agentic or browser coverage; not functional or scientific baseline validation.
- It runs on the R0 reconstruction, not on the workstation environments.
- The validation refers to those two runs; it does not establish that later runs will pass.

## Artifacts

Each kind of artifact is kept separate:

| Artifact | Location | Published | Status |
|---|---|---|---|
| Direct dependency specification | `environments/<id>/` (B: the fork's file, referenced) | Yes | Present |
| Resolved constraints (`name==version`, no URLs, no editable or VCS entries, with their platform scope) | `environments/<id>/constraints.txt` | Yes | A: [constraints.txt](dagonstar-c5ae84a/constraints.txt); B: [constraints.txt](dagonweb-baseline-efcf77b/constraints.txt); C: [constraints.txt](dagonweb-integrated-c5ae84a/constraints.txt) |
| Normalized provenance manifest (interpreter, platform, repository SHAs, DAGonStar commit evidence, consistency results, relative paths only) | `environments/<id>/manifest.json` | Yes | A: [manifest.json](dagonstar-c5ae84a/manifest.json); B: [manifest.json](dagonweb-baseline-efcf77b/manifest.json); C: [manifest.json](dagonweb-integrated-c5ae84a/manifest.json) |
| Raw local evidence (pip reports and logs, `pip freeze`, `direct_url.json`, `pyvenv.cfg`) | `exports/evidence/step24/<id>/` (A: `-attempt2` suffix), ignored | No | Present for A, B and C |

The constraints and manifests of A, B and C were each derived from the evidence of one installation and its smoke run. Their statements that no reinstallation had been verified describe their recording date; reconstruction from the constraints was later verified by Reference CI (above). No binary reproducibility is claimed.

Raw evidence can contain absolute local paths and is never published. Selected evidence is shared only through `scripts/review_export.py`, which scans it and refuses virtual-environment directories such as `venvs/`.
