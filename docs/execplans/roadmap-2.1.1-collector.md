# 2.1.1 Collect bounded Trivy and Cargo evidence for one lock

This ExecPlan (execution plan) is a living document. The sections `Constraints`,
`Tolerances`, `Risks`, `Progress`, `Surprises & discoveries`, `Decision log`,
`Outcomes & retrospective`, `Conformance basis` and `Verification plan` must be
kept up to date as work proceeds.

Status: COMPLETE

Branch: `roadmap-2.1.1-collector`

Roadmap items: 1.1.1 (Trivy with Cargo only) and 2.1.1 in `docs/roadmap.md`.

## Purpose / big picture

Jobsworth can already evaluate a finding, retain a report and explain a
decision, but nothing in it runs a scanner. This change adds the collector: it
runs a pinned Trivy over one Cargo lock file, captures the matching Cargo
dependency graph, and says plainly whether the evidence is complete.

The operator will use it through the next change's command:

```plaintext
jobsworth audit jobsworth.toml --source SRC --evidence STORE --trivy BIN --trivy-db DB --cargo BIN --cargo-home HOME
```

The inputs are a source tree with `Cargo.toml` and `Cargo.lock`, the released
Trivy 0.77.0 binary, a Trivy database directory, a Cargo binary from a real
toolchain and its package cache. This change ships the library behind that
command. The next change documents the command for users. Tests here run
stand-in tools as real processes, and a recorded qualification runs the same
functions against real Trivy and Axinite.

Success means that a complete scan returns the native report bytes, unchanged,
with no problems listed. Every failure returns named problems and never looks
like a clean scan.

## Constraints

- Keep Trivy's report bytes unchanged. Never filter or rewrite them.
- Never trust Trivy's exit status as proof of coverage. It exits zero for a
  malformed or missing lock.
- Take package sources from the scanned lock. Trivy reports none.
- Run both tools through Cuprum with a replaced environment and private working
  directory, so no ambient ignore file or configuration can hide a finding.
- Never use a shell or the network, and never write to the source tree.
- Raise no exception text, path or finding into a problem name.
- Follow ADR 0001 and add no runtime dependency.

## Tolerances (exception triggers)

ExecPlan files are excluded. Compare with the merge of #120 and #124. Stop
beyond 1,300 net lines of production code (first set at 800, then 1,000, 1,100
and 1,200), 1,250 net lines of tests (first set at 900, then 1,000, 1,050,
1,100 and 1,200), 200 lines of documentation or 19 files (first set at 16, then
18). No configuration change is expected. The closest precedent is report
retention (#97), which used 452 production lines and 637 test lines. No earlier
plan covers running an external scanner.

## Risks

- Trivy may write into the database directory. Mitigation: use the memory scan
  cache and check the database's identity after the scan.
- Cargo probes `rustc`, so a rustup shim fails without a home directory.
  Mitigation: document the need for a real toolchain path and report a failed
  capture as incomplete.
- Each report has a random identifier and time, so two scans never share a
  digest. Mitigation: compare meaning rather than bytes between scans.
- A runaway tool could fill the disk until its timeout. Mitigation: bound the
  time and reject oversized output. A disk quota is left to the operator.

## Progress

- [x] 2026-12-31. Measure native Trivy 0.77.0 behaviour on witness locks.
- [x] 2026-12-31. Capture Axinite `e5e477b8` metadata in an isolated
      environment and bind it with the existing modules.
- [x] 2026-12-31. EP-M1. Bounded source reads and isolated tool runs.
- [x] 2026-12-31. EP-M2. Report decoding and Trivy collection.
- [x] 2026-12-31. EP-M3. Cargo capture.
- [x] 2026-12-31. EP-M4. Real qualification, guides and gates.

## Surprises & discoveries

- With `Cargo.toml` beside the lock, Trivy omits development-only packages
  without a warning: 943 of Axinite's 999. A directory holding only the lock
  reports all 999.
- Two sources of one name and version produce one finding with no source.
- A malformed lock, a missing lock and an empty directory all exit zero with no
  `Results` member.
- `.trivyignore` in the working directory hides a finding. `--ignorefile ""`
  and `--config ""` prevent it.
- `cargo metadata --all-features` without a platform filter resolves exactly the
  999 packages in Axinite's lock.
- Trivy's `Results` entries have no `Vulnerabilities` member when clean.

## Decision log

- Scan a staged copy of the lock alone. It gives complete coverage of the lock
  and leaves nothing in the scanned tree that could change the result.
- Pin Trivy by version and binary digest. The digest is that of the Linux
  x86-64 release, whose archive checksum and Sigstore signature were verified.
- Compare the reported packages with the lock as a multiset of names and
  versions. A count alone could hide a substitution.
- Refuse unknown members in the report envelope. The version is pinned, so a
  new member means that something unexpected ran, such as a suppression list.
- Capture every workspace member, feature, platform and dependency kind. That is
  the widest selection, needs no per-project option and cannot understate use.
- Derive the expected package set from the captured metadata, and check each
  package against the lock. Nothing independent supplies that set, so a Cargo
  binary that lies consistently is outside this boundary. The operator chooses
  the binary.
- Record the feed's age but set no limit, because no limit has been agreed.
- Return problems as data. Several can occur together, and each must survive
  into the audit's diagnostics.
- The first implementation reached 1,059 production lines and breached the
  800-line tolerance. The estimate used one adapter as its precedent, but this
  change has five modules, and required docstrings are a large part of each.
  Splitting the change would publish helpers with no caller. Removing schema
  checks that `inspect_binding` already makes brought it to about 980 lines,
  and the limit became 1,000. Scope did not change. The owner's standing
  instruction to continue without pausing covers this revision, which the pull
  request reports.
- The assessment of #125 found five faults that the tests had missed. Cargo
  could read configuration from a parent of its temporary directory, which
  could itself be inside the source tree. A scanner swapped between its digest
  and the first file check could go unnoticed. Unread output streams had no
  limit. A digest of a pipe could block for ever. A failure to create the
  private directory raised an exception. Each now has a test that failed first.
  The repairs need about 100 production lines and 100 test lines, so both
  limits rose by 100.
- The first repairs detected most swaps but not all, so the second assessment
  replaced checks with stronger designs. Cargo now runs from the root
  directory, which has no parent for another user to configure. The scanner and
  database stay open from their digest until the scan ends, and Trivy reaches
  them only through those descriptors. A swapped path therefore changes
  nothing. This needs no executable copy, which some hosts forbid in the
  temporary directory. The limits rose again, by 100 production lines and 50
  test lines.
- The third assessment found two remaining gaps. Cargo's working directory,
  `/`, can itself hold configuration, so the capture now refuses to run if it
  does. A descriptor fixes which file is used but not its contents, so the
  scanner and database must now belong to root or the current user, and nobody
  else may be able to write to them. The current user can already control the
  whole audit, so preventing that user's writes would gain nothing. The later
  check still reports them. The test limit rose by 50 lines.
- The fourth assessment found two narrower gaps. Settings could appear in an
  existing `/.cargo` after the check, so the capture now refuses that entry
  even when it is empty. Python's `tempfile` writes a probe file while it
  chooses a directory, so the collectors now read `TMPDIR` themselves.
- The fifth assessment found that `cargo metadata` writes `.rustc_info.json` to
  an existing `target` directory. A run of Cargo 1.100.1 confirmed it, and
  `CARGO_CACHE_RUSTC_INFO=0` prevents it. The capture now also refuses a Cargo
  home inside the workspace, and a staging directory that another user could
  replace.
- A pre-merge check asked for clearer fallibility and dependencies.
  `HeldFile.is_unchanged` is now a method that never raises, `trivy_feed.py`
  interprets the database's metadata, and each tool carries its staging
  directory. The temporary-directory factory itself is not injected, because
  the location controls all of its behaviour. The two size limits rose by 100
  lines each for these repairs.
- The sixth assessment found that the collectors checked the resolved staging
  path but then used the original one, whose link could change. They now use
  only resolved paths, for the Cargo home too.
- The audit's first assessment found that Cargo's home and staging directory
  were checked against the workspace only. In a larger source tree, either one
  could be inside the tree but outside the workspace. `capture_workspace` now
  requires the whole tree, so that a caller cannot forget it.
- The seventh assessment found that a lock could change and be restored while
  Cargo ran. Its inode, size and change times are now compared as well as its
  bytes. `hold` was not used, because it refuses the group-writable files that
  are normal in a source tree.
- Those two repairs took the tests to 1,208 lines, past the limit of 1,200. The
  tests cover real faults, so the limit rose to 1,250 instead of losing them.
  The owner's standing instruction to continue without pausing covers this, and
  the pull request reports it.
- The eighth assessment noted that a user who can rename the workspace could
  replace it during a capture and restore it. The capture does not prevent
  this. Refusing every parent that a group can write to would reject ordinary
  checkouts where each user has a private group, and Cargo accepts only a path.
  Whoever can replace a checkout can also choose what is audited, so a stable
  source tree is an operator requirement, which both guides now state.
- A shell makes its background jobs ignore interrupts, and Python inherits
  that. Tests of an interrupt therefore restore the normal handler first. The
  product keeps the inherited choice, as other command-line tools do.
- `collect_lock` takes the audited tree, only to refuse a temporary directory
  inside it.
- The owner's instruction to continue issue 117, whose slice S1 defines this
  scope and its acceptance, serves as approval to implement.

## Outcomes & retrospective

The change adds 1,285 production lines, 1,208 test lines and 144 documentation
lines in 17 files including the two spelling files. Every Make gate passed with
1,464 tests, and CodeScene CLI 1.0.67 found no issues.

The wheel built from tree `e6fb39dd` has SHA-256
`1d5a15a6f21cfddd5370170e80471607c069620a3fa414b275e20e3c9edb06de`. In a fresh
offline CPython 3.14.7 environment all 44 modules matched and the 149 collector
tests passed against the installed package. The same wheel then ran the real
tools, with a hostile ignore file, configuration file and environment around it:

- Axinite `e5e477b8` gave complete evidence for 999 packages and 5 workspace
  members. It returned the three expected findings, and each one bound to a
  selected crates.io package. The source tree was unchanged.
- The source twin, clean and malformed locks gave one finding, no findings and
  `lock-invalid` respectively.
- A lock that did not match its manifest and a rustup proxy each gave
  `cargo-failed`. Another executable in Trivy's place gave `trivy-unpinned`.

The lock's SHA-256 is
`11af1ebf20525d53d7455905129e327c758602b53921b032f743f175a54a68d3`. The native
report's is `1c46fed134793c63d5d4e50411414ecd3f13022df30f1ce945a68f09b51b6cbf`,
and the database's is
`8fc6aee6ac06632189d18e6b1a30ded7aec23b5baca0c7223c8a9976ed11a135`. Cargo
1.100.1 made the capture. The private evidence manifest has SHA-256
`19b6c7a2e3bcd1ca15d4bec8133667c19f521ed55ba796d259070205fb4dffcf`. This
receipt changed only the plan, and a later commit changed only documentation.

Trivy itself never produced a partial inventory for an admitted lock, so that
case is proved with a stand-in scanner. Roadmap tasks 1.1.1 and 2.1.1 stay
open: Python fixtures belong to slice S3, and the audit command must still
retain these reports.

Two lessons apply to later adapters. The spelling gate reads tracked files
only, so stage new files before running the gates. An isolated environment does
not isolate a tool that searches parent directories for settings.

## Context and orientation

- `jobsworth/git_commands.py` shows the existing isolated Cuprum pattern.
- `jobsworth/cargo_lock.py` admits lock rows and binds a reference to a source.
- `jobsworth/cargo_graph.py` validates Cargo metadata against a selection.
- `jobsworth/explanation_json.py` decodes strict JSON and names digests.

New modules:

- `jobsworth/source_files.py` reads a bounded regular file below a trusted
  directory without following links. Policy loading will reuse it.
- `jobsworth/tool_runs.py` runs one external program with fixed arguments and
  bounded output.
- `jobsworth/trivy_report.py` decodes the native report. It does no input or
  output.
- `jobsworth/trivy_collection.py` checks the scanner and feed, stages the lock,
  scans it and compares the result with the lock.
- `jobsworth/cargo_capture.py` captures metadata and builds the selection.

A sweep found no existing file reader, process runner or report decoder that
covers these boundaries. `GitCommands` is specific to the Git object store.

## Conformance basis

- `docs/roadmap.md` 1.1.1: pinned scanner versions with positive, negative and
  partial-input fixtures. Only Trivy with Cargo is covered here -> EP-M2, EP-M4.
- `docs/roadmap.md` 2.1.1: immutable reports, with scanner failure, missing
  input and truncation incomplete -> EP-M1, EP-M2, EP-M3.
- `docs/adr/0001-python-exception-cli.md`: external scanners and complete
  coverage -> all milestones.
- [Issue 117](https://github.com/leynos/jobsworth/issues/117), slice S1.

## Verification plan

Axioms: Trivy 0.77.0 behaves as measured above. Cargo's format 1 metadata
follows its documentation. Linux honours `O_NOFOLLOW`. SHA-256 has no practical
collisions.

- INV-1. A collection without problems has a report whose packages equal the
  lock's rows as a multiset. Method: a Hypothesis property over generated row
  multisets and one edit (drop, add, duplicate or change a version). The
  identical case must pass, and every edit must fail.
- INV-2. A finding is returned only if its package is listed. Method: malformed
  report cases, each changing one field of a valid witness.
- INV-3. Every tool failure yields a problem. Method: stand-in executables that
  exit nonzero, stall, write nothing, truncate their output or exceed the limit.
- INV-4. No ambient setting reaches a tool. Method: a stand-in that records its
  environment, arguments and working directory, while the parent has hostile
  variables and an ignore file.
- INV-5. Reads stay below the root. Method: links, a pipe, parent references,
  absolute paths and one byte over the limit.
- INV-6. A lock, scanner or database that changes during collection is reported,
  even if the change is undone. Method: stand-ins that modify each one, and one
  that restores the lock. Member manifests and directories are not watched, so
  the operator must keep the tree and its parents unchanged during a capture.
- INV-7. A capture has a receipt only if its document describes this workspace
  and every resolved package is in the lock. Method: change one member of a
  passing document at a time.

Every negative case differs from a passing witness in one respect, so none can
pass because its setup was broken.

Suggested scenario, in `tests/features/trivy_collection.feature`:

```gherkin
Feature: Collect native vulnerability evidence
  Scenario: A silent partial scan is not a clean scan
    Given a scanner that exits successfully without listing one locked package
    When the lock is collected
    Then the native report is kept unchanged
    And the collection reports an incomplete inventory
```

## Milestones

Each milestone starts with failing tests and ends with every Make gate passing.
They land together in one pull request, because nothing calls the earlier parts
alone.

EP-M4 runs the published functions from an installed wheel against real Trivy
and Axinite `e5e477b8`. It expects 999 packages, a complete collection and the
three findings recorded in issue 117: CVE-2026-50185 (`cmov` 0.5.3),
CVE-2025-47736 (`libsql-sqlite3-parser` 0.13.0) and GHSA-7gcf-g7xr-8hxj
(`serde_with` 3.20.0). A later database may add more. It also expects a
malformed copy of the lock to be incomplete.

## Interfaces and dependencies

```python
read_member(root: Path, relative: str, limit: int) -> bytes
is_current(root: Path, relative: str, expected: bytes, since: tuple[int, ...]) -> bool
member_state(root: Path, relative: str) -> tuple[int, ...]
file_digest(path: Path, limit: int) -> str
hold(path: Path, limit: int) -> Generator[HeldFile]
run_tool(call: ToolCall, stdout: Path, stderr: Path) -> str | None
decode_report(raw: bytes) -> TrivyReport
collect_lock(lock: bytes, source: Path, scanner: Scanner, pin: ScannerPin = TRIVY) -> Collection
capture_workspace(root: Path, lock: bytes, tool: CargoTool, source: Path) -> CargoCapture
```

`run_tool` returns a problem name, or `None` for a successful run.
