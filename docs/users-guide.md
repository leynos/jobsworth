# jobsworth Users' Guide

## Quality Gates

Before the first quality-gate run, initialize Git at the generated project root
with `git init`. Python source discovery and Markdown table formatting use Git
repository metadata.

Generated projects use `make all` as the standard local quality gate. It runs
these targets in order:

- `build`: create the local virtual environment and install development
  dependencies with `uv sync --group dev`.
- `check-fmt`: check Ruff formatting for Python sources and, when Rust is
  enabled, `cargo fmt` for the Rust extension.
- `lint`: run `lint-python` and, when Rust is enabled, `lint-rust`.
- `typecheck`: run `ty check`.
- `test`: run pytest and, when Rust is enabled, Rust tests.
- `spelling`: regenerate `typos.toml` and check repository-wide spelling.

Run `make markdownlint` separately to lint Markdown and run the same spelling
gate. Run `make audit` separately to check dependencies with `pip-audit` and,
when Rust is enabled, `cargo audit`.

The Python baseline is `3.14` (minimum: 3.12). The `.python-version` file
selects Python 3.14 for local uv commands.

Git discovers Python sources from tracked and untracked files, including hidden
action directories. `lint-python` runs Ruff 0.17.8 and Interrogate for 100%
docstring coverage, followed by the pinned base Pylint (`PYLINT_VERSION`). It
uses the interpreter selected for the baseline:

uv-managed CPython 3.14 (`PYLINT_PYTHON`)

The base sweep keeps `syntax-error` enabled, so a module that the interpreter
cannot parse fails linting rather than being skipped.

The DF12 Python Lints v0.4.0 Pylint plugin adds its configured project rules.
DF12 Pylint, Ambrleaks, Skylos, Vulture, and the duplication detector run as
isolated tools on Python 3.14. Ambrleaks checks `tests/`; Skylos checks the
repository, and Vulture checks test helpers. The duplication gate installs its
pinned Nose detector with the shared verified installer before checking
duplication families. `make lint-actions` validates GitHub Actions sources with
actionlint, action-validator, yamllint, and shellcheck.

Ruff and `ty` run as isolated tools on Python 3.14; `ty` is pinned to 0.0.56.
The Makefile pins mdtablefix to 0.6.1 for Markdown table formatting. CI
installs these CLI tools and runs `make markdownlint`.

The spelling target regenerates `typos.toml` from the live shared dictionary
and the `typos.local.toml` overlay on every run, so `typos.toml` is never drift
checked in continuous integration. Run `make spelling` directly when updating
documentation; commit the regenerated `typos.toml`. An ignored local cache
remains usable when the shared source is temporarily offline.

Pytest discovery is limited to the top-level `tests/` tree. Keep generated
project unit tests there rather than in package module directories or
`unittests/` subdirectories, because CI coverage runs through xdist-backed
SlipCover support.

When the Rust extension is enabled, `lint-rust` runs:

- `cargo doc` with warnings denied;
- `cargo clippy` with the generated Clippy configuration; and
- Whitaker with `whitaker --all`.

The generated Makefile never installs Whitaker; it fails with a clear error
when the wrapper is missing. Install it yourself with `whitaker-installer` (see
<https://github.com/leynos/whitaker>) before running local Rust linting.

## Dependency Auditing

Run `make audit` to check generated project dependencies for known
vulnerabilities. All generated projects run `pip-audit` against the Python
environment created by `uv sync --group dev`. CI skips `make audit` for
Dependabot pull requests; a weekly scheduled audit on the default branch is the
compensating control. Rust-enabled projects also run `cargo audit` from the
`rust_extension` crate directory.

## Scheduled Mutation Testing

The `.github/workflows/mutation-testing.yml` workflow runs mutation testing
daily at 09:30 UTC and can also be started manually from GitHub Actions. Adjust
the generated cron schedule to stagger it against other repositories.

For projects whose minimum Python version is 3.13 or newer, the workflow runs
mutmut against `jobsworth/`. The Python mutation job is omitted for older
baselines because the shared workflow helpers require Python 3.13 or newer.

## Rust Test Behaviour

Rust-enabled projects use `cargo nextest run` when `cargo-nextest` is
available. If `cargo-nextest` is not installed, the generated `test` target
falls back to `cargo test`. Rust documentation tests still run through
`cargo test --doc`.

If cargo is missing from the local environment, generated Rust test targets
fail early with a clear error instead of falling through to an unusable `cargo`
invocation.

## Local GitHub Actions Validation

The generated Makefile supports optional local workflow validation using
[`act`](https://github.com/nektos/act). When `act` is installed and Docker is
available, pass `WITH_ACT=1` to the `test` target:

<!-- tested-example: local-workflow -->
```bash
make test WITH_ACT=1
```

This sets `RUN_ACT_VALIDATION=1` for the pytest invocation, enabling the
act-based integration tests that run the generated CI workflow locally. Omitting
`WITH_ACT` (or setting it to `0`) skips act validation; the rest of the test
suite runs unchanged.

## Refreshing shared documentation

Preview updates to existing reference documents with:

<!-- tested-example: refresh-preview -->
```bash
uv run --script scripts/docs_refresh.py --dry-run
```

Omit `--dry-run` to replace matching documents with the latest versions from
`leynos/agent-helper-scripts` on `main`. This overwrites local edits to shared
documents; review the resulting Git diff. Project-specific documents are left
untouched. See the
[developer guide](developers-guide.md#refreshing-shared-documentation) for
matching rules and directory options.

## Cleaning Local State

Run `make clean` to remove local build and cache outputs, including `.venv`,
`.uv-cache`, `.uv-tools`, Python cache directories, coverage outputs, and Rust
`target` output when the Rust extension is enabled.

## Validate policy documents

Run `jobsworth policy check jobsworth.toml jobsworth.exceptions.toml` to
validate consumer configuration and local or central exception ledgers. The
installed wheel supplies the `jobsworth` command on Python 3.14. The command
writes one JSON object to stdout with `schema_version = 1`, a `valid` boolean
and `diagnostics`. Diagnostics contain the zero-based document position, a
schema-owned location and a static error code. Invalid or unreadable policy
exits with status 3. Unexpected runtime failure exits with status 4 and
publishes no policy value. Standard error names only the broad category
(`ValueError`, `OSError` or `Exception`). The JSON on stdout is unchanged.
Interruption exits with status 130. An invocation without arguments produces a
missing-document diagnostic. Valid structure exits zero and does not authorize
an exception or claim scanner coverage.

When adding this command to an existing project, run it alongside the existing
audit. Pass the configuration and all applicable ledgers together so duplicate
IDs across files are visible. Check the process status before reading version 1
JSON. Fix rejected fields at the reported document and location, then rerun the
same command. Keep existing expiry, removal and coverage checks in place even
when structural validation passes.

Every supplied document rejects unknown fields, including nested fields. Ledger
namespace and ID pairs must be unique across the invocation. All stored states
(`draft`, `active`, `withdrawn`) require complete metadata. Dates are quoted
ISO-8601 offset timestamps with at most six fractional second digits. Unquoted
TOML datetimes are rejected to avoid precision loss. `policy check` does not
run the [lifecycle evaluator](#grant-lifecycle), which checks timestamp
ordering and eligibility. An expired grant can pass structural validation.

An authority declaration is mandatory. Explicit local-only validation uses
`[authority]` with `mode = "local-only"` alone. Live and pinned declarations
require repository, ref and path as shown in the design. This command checks
those fields without fetching Git authority. Exact timestamp offsets require
hours below 24 and minutes below 60. File paths identify a file and cannot be
`.`. File rule identifiers include the nonempty `checkov:` qualified rule.

Package version syntax is checked with PyPA Packaging for `python` and `pypi`,
and strict Semantic Versioning for `cargo`, `npm`, `pnpm` and `bun`. The `go`
spelling admits a leading `v` before a strict Semantic Versioning value.
Unknown ecosystem spellings fail explicitly. Wildcards such as `1.x` and `1.X`
fail; an exact prerelease such as `1.2.3-x` remains valid. These are policy
schema spellings and syntax rules. The Cargo adapter can bind supplied metadata
to a trusted selection. Scanner coverage and the source of each reported
occurrence still need separate evidence.

Package names are checked by ecosystem. Python grants require normalized names
such as `friendly-bard`; alternate spellings are rejected. Cargo keeps case and
Unicode identifier spelling, with hyphens and continuation joiners. npm, pnpm
and Bun keep exact legacy case and scoped names. A scoped package may start
with an underscore (`@scope/_pkg`) but cannot start with a period
(`@scope/.pkg`). Go keeps module path case and rejects a leading hyphen. No
codec silently merges these occurrence identities. Invalid names produce
`invalid_name` without echoing the rejected value. Repository hosts require
lowercase DNS labels, with no empty labels or leading/trailing hyphens. These
are syntax checks; source identity and scanner coverage require separate
qualification.

## Cargo metadata binding

Use `jobsworth.cargo_graph.bind_metadata(raw, expected, capture)` to check
supplied Cargo format 1 metadata. Enforce a byte limit before passing `raw`.
Build the expected `CargoSelection` from trusted workspace and inventory facts.
Authenticate the `Capture` independently. Deriving both from the same
unverified input defeats the check.

A `CargoGraph` describes the selected dependencies. Treat `None` as unknown.
For the reason, call `inspect_binding` with the same arguments. It returns the
graph on success or one of these diagnostics.

- `missing_capture` means the independent receipt is absent.
- `selection_mismatch` means the recorded selection differs from the request.
- `digest_mismatch` means the bytes differ from the recorded digest.
- `invalid_context` means the selection itself is invalid.
- `malformed_json` means the adapter could not decode the document.
- `invalid_schema` means the decoded facts fail structural or graph checks.

See the [binding contract](developers-guide.md#binding-supplied-cargo-evidence)
for feature flags, platform and source identity. The library does not invoke
Cargo or establish that a capture came from a trusted process.

## Grant lifecycle

Temporal eligibility uses a single caller-supplied UTC instant. A grant must be
active and satisfy `created_at <= reviewed_at <= now < expires_at`. At the
exact expiry instant it becomes ineligible. Draft and withdrawn records never
become eligible. Lifecycle evaluation retains every failed condition in
deterministic order. Eligibility still requires complete evidence and exact
occurrence matching in the audit evaluator.

## Scope matching

Call `jobsworth.policy_scopes.match_scope` with a validated `Scope`, a
`ScopeContext` and the group definitions from `AuthoritySnapshot.groups`. A
result of `matched` means every dimension matches. A known mismatch returns
`unmatched` even if another dimension is unknown. Otherwise incomplete evidence
returns `unknown`. Failed dimensions appear in repository, target and profile
order.

Local membership is unknown without a trusted `local_repository` binding. An
undefined group leaves membership unknown unless another referenced group
establishes membership. Scope eligibility alone cannot authorize an occurrence.
See the [caller contract](developers-guide.md#exact-scope-evaluation) for the
required facts.

## Local authority library

`jobsworth.authority.acquire_snapshot` reads an existing local Git object store
through `jobsworth.git_authority.LocalGitAuthority`. It resolves the supplied
reference once and validates the index and every referenced ledger before
returning a snapshot. It does not fetch remote objects or invoke a scanner.

Run this example from the policy repository root with an index at `index.toml`
on its `main` branch.

<!-- tested-example: local-authority -->
```python
from pathlib import Path

from jobsworth.authority import acquire_snapshot
from jobsworth.git_authority import LocalGitAuthority

source = LocalGitAuthority(Path(".git"))
snapshot = acquire_snapshot(source, "refs/heads/main", "index.toml")
print(snapshot.commit)
```

The snapshot contains the resolved commit, original document paths and bytes,
SHA-256 digests and normalized groups. Bind the authority repository identity
and index path alongside it. Collection allows at most 1 MiB per object, 8 MiB
per snapshot and 128 referenced ledgers. Stable `AuthorityError` codes identify
failures without including policy contents. Its optional `document` ordinal is
zero for the index and starts at one for referenced ledgers. Failed collection
never returns a partial snapshot.

Live authority resolution, pinned/cache modes and their orchestration remain
separate task 3.1.2 work. They are not provided by this local-store API. The
package uses the locked `cuprum==0.2.0b2` runtime dependency for controlled Git
commands. This is additive pre-release library functionality; it changes no
existing CLI invocation and requires no migration of stored policy. No next
release version or publication is implied by these instructions.

The local object adapter has been qualified with Git 2.52.0. Transport denial
was also exercised directly with native Git 2.45.2 using the same fixed argv
and isolated environment, with positive and denied inert-marker controls. That
older transport witness does not establish a minimum Git version or full
installed-wheel qualification on the older image.

## Composition semantics

Local and central exceptions combine additively. Overlapping grants retain
separate identities and review metadata. A local withdrawal names one central
grant using its namespace and ID. It leaves other grants visible. Central
permission can disable local exceptions while retaining their submitted records
for explanation. Lifetime ceilings, when explicitly configured by policy
owners, use exact instants without rounding. These library semantics are
implemented independently of the [audit command](#audit-a-cargo-workspace),
which does not yet use central policy.

Use the acquired `snapshot` from the local authority example and a validated
local `Ledger` named `local_ledger`. The first snapshot document is the index.
Read the central ledgers, groups and guardrails from that same snapshot.
Replace the example repository, target and profile with trusted values. Bind
`local_repository` to the repository that owns the local ledger.

<!-- tested-example: compose-policy -->
```python
from jobsworth.policy import Ledger
from jobsworth.policy_authority import snapshot_guardrails
from jobsworth.policy_composition import CompositionContext, compose_policy
from jobsworth.policy_scopes import ScopeContext
from jobsworth.toml_adapter import decode_document

repository = "github.com/example/project"
target = ScopeContext(repository, ".", "cargo-v1", local_repository=repository)
context = CompositionContext(target, snapshot.groups, snapshot_guardrails(snapshot))
central = []
for document in snapshot.documents[1:]:
    ledger = decode_document(document.content.decode("utf-8"))
    if not isinstance(ledger, Ledger):
        raise ValueError("Expected a central ledger")
    central.append(ledger)

result = compose_policy(tuple(central), (local_ledger,), context)
for entry in result.entries:
    print(entry.qualified_id, entry.reasons)
```

`snapshot_guardrails` requires explicit central permission settings and both
lifetime ceilings in the index. Missing or invalid controls raise
`AuthorityError`. When `allow_local_exceptions` is false, local entries remain
visible with the `local_disabled` reason. Composition adds no default ceiling.
A configured ceiling compares expiry minus review, allowing equality.

`compose_policy` raises `CompositionError` for malformed withdrawal names or
invalid review or expiry timestamps on directly constructed grants. A valid
withdrawal names a grant as `namespace:identifier`. An empty reasons tuple
means composition found no restriction. Lifecycle and occurrence checks still
determine whether a grant authorizes a finding.

## Check supplied Cargo identities

The library accepts a bounded version 4 Cargo lock inventory. A lock records
possible package identities. It cannot establish which roots, features or
platform were selected. The caller must supply those facts independently with a
matching metadata capture.

A selected result identifies one exact package within that capture. A lock-only
result means the named external source is present in the lock but absent from
the selected package set. Unknown means the supplied evidence cannot establish
either outcome. For example, a missing Git revision or an ambiguous local
manifest cannot identify a selected package. Unknown results cannot authorize
exceptions. The library does not run Cargo or perform an audit.

Unused Cargo patches are separate inventory entries. They never establish
selection or lock-only status. Invalid semantic versions, malformed HTTPS
authorities and contradictory active and unused rows invalidate the whole
inventory. If two selected local packages share a manifest, binding remains
unknown even when their names differ.

Package names must begin with a Unicode identifier start or underscore. Later
positions also allow hyphens and Unicode join controls. Names retain their
exact spelling. A malformed name in any row invalidates admission. Use only
metadata receipts from a trusted caller. Digest equality alone cannot identify
the producer of a receipt.

Call `jobsworth.cargo_lock.inventory` on the original lock bytes to inspect the
inventory. For binding, supply a package reference, an independently chosen
`CargoSelection` and authenticated `Evidence` containing the lock, metadata and
capture receipt. For example, with those inputs already in hand:

<!-- tested-example: cargo-binding -->
```python
from jobsworth.cargo_lock import bind_reference, inventory

lock = inventory(evidence.lock)
binding = bind_reference(reference, selection, evidence)
```

If `lock` is `None`, binding returns `UNKNOWN`. Only `SELECTED` supplies an
identifier. Keep it with the capture that established it. A different feature
switch can invalidate that capture even when the bytes are unchanged.

## Native Cargo evidence library

The Python functions `jobsworth.trivy_collection.collect_lock` and
`jobsworth.cargo_capture.capture_workspace` collect evidence for one Cargo
workspace without changing it or using the network. They need Linux on x86-64,
Trivy 0.77.0 with its database already downloaded, and Cargo from a real
toolchain directory with every locked package in its home.

Nobody may change the source tree, or replace it or a parent directory, while
these functions run. They report a changed lock, but cannot detect every other
change. Use a checkout that nothing else can write to.

Both return a `problems` tuple. Evidence is complete only when it is empty,
even if a report was also returned. These are the only names that it can hold:

| Problem                                                      | Meaning                                                                      |
| ------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| `lock-invalid`                                               | The lock is malformed or uses an unsupported form                            |
| `source-unreadable`                                          | The workspace cannot be read, or is outside the source tree                  |
| `source-changed`                                             | `Cargo.lock` is missing, or differs from the supplied bytes                  |
| `temporary-in-source`                                        | The staging directory is inside the source tree                              |
| `temporary-unprotected`                                      | Another user could replace the staging directory                             |
| `trivy-setup-failed`, `cargo-setup-failed`                   | The staging directory could not be used                                      |
| `trivy-missing`, `cargo-missing`                             | The executable could not be started                                          |
| `trivy-failed`, `cargo-failed`                               | The tool could not finish, or returned an error status                       |
| `trivy-timeout`, `cargo-timeout`                             | The tool exceeded its time limit                                             |
| `trivy-output-limit`, `cargo-output-limit`                   | The tool wrote too much output                                               |
| `trivy-unusable`                                             | Trivy is unreadable, or another user can write to it                         |
| `trivy-unpinned`, `trivy-version`                            | Trivy is not the accepted build                                              |
| `feed-invalid`                                               | The database is missing, invalid, or writable by another user                |
| `scanner-changed`                                            | Trivy or its database changed during the scan                                |
| `report-unreadable`                                          | Trivy wrote no usable report file                                            |
| `malformed-report`, `malformed-package`, `malformed-finding` | The report does not have the expected structure                              |
| `missing-result`, `unexpected-result`                        | The report does not describe exactly one Cargo lock                          |
| `unexpected-field`                                           | The report has an unknown member, which could mean that findings were hidden |
| `unlisted-finding`                                           | A finding names a package that the report does not list                      |
| `incomplete-inventory`                                       | The scanned packages differ from the lock                                    |
| `cargo-configured`                                           | `/.cargo` exists, so its settings could affect the result                    |
| `cargo-home-in-source`                                       | The Cargo home is inside the source tree                                     |
| `cargo-metadata-invalid`                                     | Cargo's description of the workspace is invalid                              |
| `cargo-workspace-mismatch`                                   | The directory is a member of a larger workspace                              |
| `cargo-lock-mismatch`                                        | Cargo resolved a package that is not in the lock                             |

This additive pre-release library needs no migration. The
[audit command](#audit-a-cargo-workspace) uses these functions. The
[developers' guide](developers-guide.md#collect-native-cargo-evidence) shows
how to call them and lists what each tool must provide.

## Audit outcome aggregation library

This additive pre-release library needs no migration.
`jobsworth.outcomes.summarize` aggregates required capability observations and
diagnostics. Use `jobsworth.package_outcomes.summarize_packages` to include
individual package decisions. Keep optional observations separate.

Each required key needs exactly one observation. Empty inventories, blank keys,
duplicates, missing keys and unexpected observations are incomplete. Only
`Coverage.COMPLETE` confirms coverage. Both `Coverage.PARTIAL` and
`Coverage.FAILED` leave gaps, even with accepted findings. Missing evidence,
repeated coordinates within one capability and mixed evaluation instants also
leave gaps.

The first applicable `Exit` wins, in descending priority. Interruption
(`INTERRUPTED`, 130) precedes internal error (`INTERNAL`, 4), invalid policy
(`INVALID`, 3), incomplete coverage (`INCOMPLETE`, 2), blocking findings
(`BLOCKING`, 1) and success (`CLEAR`, 0). All diagnostics remain available.

The library does not authenticate evidence. The
[audit command](#audit-a-cargo-workspace) uses it. See
[aggregating audit outcomes](developers-guide.md#aggregating-audit-outcomes).

## Package decision library

A blank package selector produces a missing-evidence reason. Only a known value
that contradicts a grant also produces a mismatch reason.

The package evaluation library explains supplied package records. It compares
the exact advisory, ecosystem, canonical name, resolved source and version at
one explicit instant. For example, an accepted version from one registry does
not authorize that version from another. An expired or withdrawn grant remains
visible alongside independent matches. A missing source leaves a gap, even with
no grants. This library does not collect evidence. The
[audit command](#audit-a-cargo-workspace) does.

## Audit a Cargo workspace

`jobsworth audit` scans one Cargo workspace, applies its reviewed exceptions
and keeps the evidence. It needs Linux on x86-64 and these inputs:

- Trivy 0.77.0. Any other executable is refused by its digest.
- A Trivy cache directory that already contains `db/trivy.db`.
- Cargo from a real toolchain directory, with `rustc` beside it. A rustup proxy
  does not work.
- A Cargo home outside the source tree that already holds every locked package.
  The audit works offline, and Cargo still reads this directory's settings.
- An [evidence directory](#private-report-storage) with mode 0700, outside the
  source tree.

Only root or the current user may be able to write to the Trivy files.
Temporary files go to `TMPDIR`, or `/tmp` by default, which must also be
outside the source tree. The audit downloads nothing, writes nothing to the
source tree and ignores the project's own Trivy and Cargo settings.

Use a checkout that nothing else changes or replaces during the audit. A
changed manifest or lock gives status 2, but other changes may not be noticed.

Declare the workspace in a configuration. List exactly its `Cargo.toml` and
`Cargo.lock`.

<!-- tested-example: audit-configuration -->
```toml
schema_version = 1
repository = "github.com/example/project"
local_exceptions = "exceptions.toml"

[authority]
mode = "local-only"

[[targets]]
id = "root"
path = "."
inputs = ["Cargo.toml", "Cargo.lock"]
profile = "cargo-locked-v1"
required_capabilities = ["dependency-vulnerabilities"]
```

The exception file is found beside the configuration, not in the source tree. A
gate can therefore keep both on a protected branch while it scans proposed
source. Each exception accepts one advisory for exact versions from one source,
until its expiry:

<!-- tested-example: audit-ledger -->
```toml
schema_version = 1
document_type = "local-exceptions"
namespace = "local"

[[exceptions]]
id = "SMALLVEC"
state = "active"
category = "vulnerability"
owner = "team:example"
reviewed_by = "team:example"
issue = "https://example.invalid/1"
rationale = "The affected function is not called"
removal_criteria = "Upgrade smallvec"
created_at = "2026-12-01T00:00:00Z"
reviewed_at = "2026-12-01T00:00:00Z"
expires_at = "2027-01-01T00:00:00Z"

[exceptions.scope]
kind = "local"
target_paths = ["."]
profiles = ["cargo-locked-v1"]

[exceptions.match]
identifier = "CVE-2021-25900"

[exceptions.match.subject]
type = "package"
ecosystem = "cargo"
name = "smallvec"
source = "registry+https://github.com/rust-lang/crates.io-index"
versions = ["1.6.0"]
```

A workspace without exceptions still needs this file, with `exceptions = []`
after `namespace`. Run the audit with every location named:

<!-- tested-example: audit-command -->
```sh
jobsworth audit "$POLICY/jobsworth.toml" --source "$SOURCE" --evidence "$EVIDENCE" \
  --trivy "$TRIVY" --trivy-db "$TRIVY_CACHE" --cargo "$CARGO" --cargo-home "$CARGO_HOME"
```

Use the exit status as the gate:

| Exit | Meaning                                                        |
| ---- | -------------------------------------------------------------- |
| 0    | Evidence is complete, and every finding, if any, is accepted   |
| 1    | Evidence is complete, and at least one finding is not accepted |
| 2    | Evidence is incomplete, whatever was found                     |
| 3    | The request, configuration or exception file is invalid        |
| 4    | An internal error occurred                                     |
| 130  | The audit was interrupted                                      |

An exception stops working at its exact expiry instant. The host clock is read
once, when all scans have finished, and no option can change it.

Status 2 needs a repair, never an exception. If the lock holds two sources of
the same package version, Trivy does not say which one is affected. The finding
then has no source, so no exception can accept it, and the reason is
`missing_source`. Other target profiles, capabilities and input files are not
supported yet, and also give status 2. Live and pinned central authority give
status 3. They never fall back to local exceptions.

The command prints one JSON summary with its status, reasons and findings. It
names dependencies and advisories, so keep it private. Each finding includes an
`occurrence` and a `record`, which are the values that
[replay](#replay-without-extracting-a-report) needs. A malformed command line
prints only `invalid_request` on standard error, and an internal error prints
only `internal_error`. An interrupted audit prints nothing.

A reason for missing evidence is usually a
[collection problem](#native-cargo-evidence-library), written with underscores.

This command does not replace an existing gate. Run both, and compare their
results, until the migration of that repository is complete.

## Explain a recorded decision

Supply a trusted private decision record, its occurrence ID and the original
report. Use the same access controls as the policy ledger. Owner and removal
text are private and must be suitable for the intended reader. Never publish
the output directly. This command neither runs an audit nor updates grants.

<!-- tested-example: explain-decision -->
```sh
jobsworth explain "$OCCURRENCE" --sidecar decision.json --report original.json
```

The version-one JSON output identifies the occurrence, original report digest,
JSON pointer, UTC evaluation instant and outstanding evidence gaps. Each grant
has its qualified ID, owner, expiry, removal criteria, scope dimensions and
reasons. An empty reasons array means a match. A match sets `accepted` even if
an unrelated grant was rejected. `complete` describes recorded package facts.
It cannot establish coverage of the entire audit.

Exit zero means the historical explanation was rendered. A verified rejection
also returns zero. Missing, inconsistent or unreadable evidence returns two with
`incomplete_evidence`. Missing arguments return three with `invalid_request`.
Unexpected failures return four with `internal_error` on standard error.
Interruption returns 130. The command checks report bytes and pointer
resolution. A writer who replaces a sidecar can change its claims. Obtain the
record from trusted storage and never follow a path supplied inside it.

Use regular files up to 1 MiB for the sidecar and 32 MiB for the report. The
Linux reader refuses final symbolic links and special files.
[An audit](#audit-a-cargo-workspace) stores its decisions for the retained form
below. The Python projection in the developers' guide creates a record from an
existing package decision.

### Replay without extracting a report

When the publisher gives you a trusted record digest, use the same private
store and source directory as the original capture.

<!-- tested-example: explain-retained -->
```sh
jobsworth explain "$OCCURRENCE" --record "$RECORD" --store "$STORE" --source-root "$SOURCE"
```

Obtain the record digest through a trusted channel. It identifies one decision
and its supporting evidence. The report or receipt digest alone cannot select
that decision. Keep the source directory available for the storage boundary
check. Replay does not scan it or read current policy.

Choose either the two file options or the three retained options. Empty, mixed
or incomplete options and a malformed record digest return three. Missing,
damaged or inconsistent evidence returns two, even when the report alone would
verify. The command never falls back to another record. Successful output
matches file replay byte for byte. It omits the private coverage document and
diagnostics. Check those separately before drawing conclusions about the whole
audit.

For retained replay only, exit two leaves standard output empty and prints
`incomplete_evidence` followed by one fixed reason on standard error. File
replay still prints only `incomplete_evidence`.

- `missing` means a required directory or object is absent. Confirm the
  original store, source root and record digest and restore missing evidence
  from a trusted copy.
- `unreadable` means another filesystem operation failed. Check access and
  storage availability before retrying.
- `damaged` means a digest or size check failed. Preserve the affected
  store for investigation. Verify an independent copy before restoring it.
- `unsafe` means the storage boundary rejected a location, owner, mode or
  object type. Check the
  [private storage requirements](#private-report-storage).
- `binding` means the decision failed verification against its occurrence,
  report or evaluation time. Confirm the original record with its publisher.
- `invalid-record` covers malformed records and other evidence errors.
  Confirm the publisher format and obtain a verified record.

These reasons exclude exception text, locations and identifiers. Keep the
original diagnostics private when investigating a failure.

## Private report storage

The [Python retention interface](developers-guide.md#retain-a-supplied-report)
stores supplied bytes for later explanation. It adds no command or mandatory
migration. A stored report may be empty, malformed or incomplete. Retaining it
cannot satisfy a coverage requirement. Protect original evidence separately
from any redacted copy.

Use an existing, owner-only directory with mode 0700 outside the source tree.
The Linux filesystem must support unnamed temporary files (`O_TMPFILE`), hard
links and directory synchronization. Mount procfs at `/proc`. Keep both
directories and their ancestors stable, including during replay. Check the
exact mode after creation because a parent may pass on its set-group-ID bit.
Avoid bind mount aliases. The store cannot protect against another writer with
the same account. Use trusted storage for the receipt digest, decision and
original diagnostics.

A report may contain at most 32 MiB. A receipt may contain at most 1 MiB. After
a failed publication, retry the same capture. A private object may remain even
when the caller received no success confirmation. A corrupt object requires
operator investigation. The library never overwrites it. Operators control
access and retention independently of grant expiry.
