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

```bash
make test WITH_ACT=1
```

This sets `RUN_ACT_VALIDATION=1` for the pytest invocation, enabling the
act-based integration tests that run the generated CI workflow locally. Omitting
`WITH_ACT` (or setting it to `0`) skips act validation; the rest of the test
suite runs unchanged.

## Refreshing shared documentation

Preview updates to existing reference documents with:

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
Interruption exits with status 130. No arguments produces a missing-document
diagnostic. Valid structure exits zero and does not authorize an exception or
claim scanner coverage.

Every supplied document rejects unknown fields, including nested fields. Ledger
namespace and ID pairs must be unique across the invocation. All stored states
(`draft`, `active`, `withdrawn`) require complete metadata. Dates are quoted
ISO-8601 offset timestamps with at most six fractional second digits. Unquoted
TOML datetimes are rejected to avoid precision loss in TOML parsing. Temporal
ordering and lifetime eligibility are planned for a separate lifecycle
evaluator.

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
schema spellings and syntax rules. Scanner profile qualification and source
binding remain separate roadmap work.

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

## Grant lifecycle

Temporal eligibility uses a single caller-supplied UTC instant. A grant must be
active and satisfy `created_at <= reviewed_at <= now < expires_at`. At the
exact expiry instant it becomes ineligible. Draft and withdrawn records never
become eligible. Lifecycle evaluation retains every failed condition in
deterministic order. Eligibility still requires complete evidence and exact
occurrence matching in the audit evaluator.

## Local authority library

`jobsworth.authority.acquire_snapshot` reads an existing local Git object store
through `jobsworth.git_authority.LocalGitAuthority`. It resolves the supplied
reference once and validates the index and every referenced ledger before
returning a snapshot. It does not fetch remote objects or invoke a scanner.

```python
from pathlib import Path

from jobsworth.authority import acquire_snapshot
from jobsworth.git_authority import LocalGitAuthority

source = LocalGitAuthority(Path("policy-repository/.git"))
snapshot = acquire_snapshot(source, "refs/heads/main", "policy/index.toml")
print(snapshot.commit)
```

The snapshot contains the resolved commit, original document paths and bytes,
SHA-256 digests and normalized groups. Bind the authority repository identity
and index path alongside it. Collection allows at most 1 MiB per object, 8 MiB
per snapshot and 128 referenced ledgers. Stable `AuthorityError` codes identify
failures without including policy contents. Its optional `document` ordinal is
zero for the index and starts at one for referenced ledgers. Failed collection
never returns a partial snapshot.

The [authority trust modes](#authority-trust-modes) layer adds live resolution
and pinned cache replay to this local-store API. Remote fetching remains
unsupported. The package uses the locked `cuprum==0.2.0b2` runtime dependency
for controlled Git commands. This is additive pre-release library
functionality; it changes no existing CLI invocation and requires no migration
of stored policy. No next release version or publication is implied by these
instructions.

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
implemented independently of the pending scanner and audit command integration.

Call `jobsworth.selected_policy.compose_selection` with the result of
[authority acquisition](#authority-trust-modes), admitted local ledgers and the
trusted `ScopeContext`. Use the actual target and repository values. Bind
`local_repository` to the repository that owns the local ledger.

```python
from jobsworth.policy_scopes import ScopeContext
from jobsworth.selected_policy import compose_selection

repository = "github.com/example/project"
target = ScopeContext(repository, ".", "cargo-v1", local_repository=repository)
selected = compose_selection(selection, (local_ledger,), target)
if selected.composition is None:
    raise RuntimeError(selected.diagnostic)
for entry in selected.composition.entries:
    print(entry.qualified_id, entry.reasons)
```

A failed live lookup, pending cache publication or inconsistent selection
withholds the entire composition. Check `SelectedPolicy.diagnostic` for the
reason. Only explicit `local-only` mode omits central policy. Retain the
selection alongside the result to explain the revision and revocation status.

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

## Authority trust modes

Policy authority integration currently exposes an internal application API for
explicitly selected local Git stores. Remote network authority retrieval and
the audit CLI remain unqualified. Live mode requires a successful ref
resolution for every invocation. Cached policy cannot hide a live outage.
Pinned mode uses one full immutable commit and reports that later revocations
have not been checked. Local-only mode deliberately avoids central authority.
No failure automatically selects local-only mode.

Cached policy preserves original bytes and validates Git commit membership
before reuse. Keep its private cache outside source trees and published
artefacts. Operators choose cache retention separately from policy expiry. A
retained cache entry never extends a grant's lifetime.

See the [developer API example](developers-guide.md#policy-authority-cache) for
explicit mode selection through `AuthorityRequest` and `acquire_authority`.
Expected failures return an incomplete selection with no usable snapshot and a
stable diagnostic; they never select another mode automatically.

Use the result directly for [policy composition](#composition-semantics).

### Cache outcomes

The acquisition command exposes `cache` as `bypassed` when no lookup occurs,
`hit` for a verified entry, `miss` when cold collection fails, `rejected` for
refused cache reads, `published` after replacement or `publication-failed` on
refusal. Filesystem failures report `source-filesystem-error`,
`cache-load-failed` or `cache-publish-failed`. An incomplete result never
provides a snapshot. A complete pinned result still carries
`revocation_unchecked`. It only verifies the selected pin.

### Policy freshness and grant expiry

Policy authority mode and grant lifetime are independent decisions. A live
lookup must fail if its authoritative source cannot be resolved, even when a
previous snapshot is cached. An explicit commit pin can replay a verified
historical snapshot offline and records that revocation has not been checked.
Explicit local-only operation uses local policy without consulting a central
source or cache. The policy interaction suite exercises these modes against
local Git.

A cached grant still expires at its exact recorded UTC instant. Central removal
of one grant and a local withdrawal naming that grant each leave other
overlapping grants visible. Temporal eligibility and composition alone do not
establish that a specific audit occurrence is accepted.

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

The library does not authenticate evidence or implement the audit command. See
[aggregating audit outcomes](developers-guide.md#aggregating-audit-outcomes).

## Package decision library

A blank package selector produces a missing-evidence reason. Only a known value
that contradicts a grant also produces a mismatch reason.

The package evaluation library explains supplied package records. It compares
the exact advisory, ecosystem, canonical name, resolved source and version at
one explicit instant. For example, an accepted version from one registry does
not authorize that version from another. An expired or withdrawn grant remains
visible alongside independent matches. A missing source leaves a gap, even with
no grants. This library does not collect evidence or provide an audit command.

## Explain a recorded decision

Supply a trusted private decision record, its occurrence ID and the original
report. Use the same access controls as the policy ledger. Owner and removal
text are private and must be suitable for the intended reader. Never publish
the output directly. This command neither runs an audit nor updates grants.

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
Interruption returns
130. The command checks report bytes and pointer resolution. A writer who
replaces a sidecar can change its claims. Obtain the record from trusted
storage and never follow a path supplied inside it.

Use regular files up to 1 MiB for the sidecar and 32 MiB for the report. The
Linux reader refuses final symbolic links and special files. No native audit
producer is available yet. The Python projection in the developers' guide
creates a record from an existing package decision.

### Replay without extracting a report

When the publisher gives you a trusted record digest, use the same private
store and source directory as the original capture.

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

## Explain configured policy

Inspect grants and withdrawals at one explicit UTC instant. Supply a trusted
configuration file. Select exactly one configured root and profile pair.
Display IDs cannot select a target.

```sh
jobsworth policy explain --config jobsworth.toml --root . \
  --profile cargo-locked-v1 --at 2026-12-29T10:00:00Z
```

Include seconds and the final `Z`. Optionally use one to six fractional digits.
Jobsworth reads `local_exceptions` relative to the configuration directory. Use
regular files up to 1 MiB each and avoid symbolic links. Protect the directory
and all its ancestors.

For local-only mode omit `--cache`. For pinned mode add
`--cache /private/policy-cache` to read an existing verified proof for the
configured authority, commit and index. Use an owner-only directory with mode
0700 for the cache root. Pinned policy misses revocations made after that
commit. This offline command refuses live mode and never refreshes the cache or
falls back to local policy.

Protect standard output like the original ledger. Version-one JSON includes
repository, root, profile, UTC evaluation time, authority mode, commit (null
locally), delayed revocation flag, guardrails, unmatched withdrawals and every
grant in qualified ID order. A null lifetime limit means no configured cap.
Each record includes review metadata, scope results, composition and timing
reasons, and eligibility. Review text must be safe for the intended reader.
Keep credentials out of ledger prose. Raw matching selectors are omitted.

An eligible record still requires an exact occurrence match. This command
evaluates no occurrences and establishes no scan coverage. Zero means the
explanation succeeded, even when every grant expired. Missing or unsafe files,
unavailable proof and live mode return two with `incomplete_evidence`. Invalid
arguments or policy return three with `invalid_request`. Unexpected errors
return four with only `internal_error` on standard error. Interruption returns
130.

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

## Evaluate a package under selected policy

Call `evaluate_selected_package(occurrence, selection, local, now)` from
`jobsworth.package_evaluation` with the trusted acquisition result,
`LocalPolicy(ledgers, repository)` and an aware evaluation time. Use the same
instant for every occurrence in a report. Supply the trusted repository for the
local ledgers independently of the package being checked.

When `result.decision is None`, retain the diagnostic in `result.policy`. The
authority is incomplete or publication is pending. Do not retry with local
grants alone. An admitted empty policy still yields a package decision. Check
its evidence gaps independently of any grant. This Python call takes supplied
observations and does not run an audit.

## Retain a selected decision

For a trusted Python publisher, pair the acquisition result with the admitted
local ledgers in `SelectedPackagePolicy`. For a successful selection use
`policy.reference()` as the policy field of the private report provenance.
Retain the report, then pass the receipt key and the same instant to
`publish_selected_package` in `jobsworth.package_publication`.

A pending or failed selection has no usable reference. The publisher returns
the evaluation trace and no publication without touching the store. A valid
empty policy produces a record. Keep the returned occurrence identifier and
record digest in trusted storage for historical explanation. Protect the
receipt and supporting bytes separately from public output.

New publications using a plain receipt cannot claim the reserved `selected-v1:`
prefix. Existing records remain readable. A reference proves neither
acquisition freshness nor coverage. A trusted caller still has to obtain the
original policy and supply accurate occurrence and report facts.

### Selected package results

A complete package report with no occurrences can still fail. For example, when
a required live policy is unavailable, the batch result is incomplete (2).
Conflicting admitted ledgers produce invalid policy (3). Neither case creates a
rejection for a package that could not be evaluated. Missing sources and
duplicate evidence coordinates remain visible even during an outage. An exact
acceptance cannot make a partial observation complete.

This library result describes the supplied evidence only. It does not collect
evidence, publish a decision or change a required workflow.

## Compare a local file inventory

Discovery is a new, optional command. Existing callers can try it alongside
their current checks without changing policy or replacing a required gate.

On Linux, point `jobsworth discover` at a stable project tree and a trusted
version-one configuration file. A clean checkout avoids build artefacts and
unrelated dependency files. Relative inputs in the configuration start at the
project root, including the target directory itself.

```sh
jobsworth discover ./project --config ./accepted.toml
```

The command returns private JSON with `schema_version`, sorted `observed` paths,
`diagnostics` and `coverage` set to `unverified`. Exit zero means file
agreement only. No package or configuration check has run. Exit two indicates
incomplete inventory. Inspect each diagnostic before updating the trusted
configuration. Exit three indicates invalid configuration or request. Invalid
options return the same unverified inventory JSON on standard output with an
`invalid_request` diagnostic. The invalid option text is withheld. Unexpected
command failures return four with the same envelope and an `internal_error`
diagnostic. Interruption returns 130 silently.

- A `missing` path was declared but absent. An `unexpected` path has no owner.
  A `duplicate` has multiple claims. A `missing_pair` identifies an omitted
  mandatory input, even if it is also absent from disk. A `duplicate_target`
  means that the same root and profile occur twice.
- At each project root, `cargo-locked-v1` expects Cargo.toml and Cargo.lock,
  `uv-locked-v1` expects pyproject.toml and uv.lock, and `go-mod-v1` expects
  go.mod with optional go.sum. The profiles `npm-locked-v1`, `pnpm-locked-v1`
  and `bun-locked-v1` expect package.json and respectively package-lock.json,
  pnpm-lock.yaml or bun.lock.
- `terraform-v1` covers direct .tf and .tf.json filenames. Use
  `github-actions-v1` at .github/workflows for direct .yml and .yaml files.
  Other YAML files, binary Bun locks, workspace markers and nested project
  roots of the same family need separate ownership or profile evidence. A
  declared Cargo pair at the root and a separately declared uv pair under
  `sub/` can agree because the manifest families and file claims are disjoint.
  Without the nested declaration, both uv inputs are unexpected.
- The command opens regular files to check access without reading contents.
  A denied open gives `unreadable`. A dependency YAML file inside the workflow
  directory gives `ambiguous_kind` even with a dependency owner. It cannot
  verify lock generation, actual workspace membership, later readability or
  rule execution. Other ordinary files are ignored. Unsupported filenames
  outside this vocabulary cannot be inferred.
- Symlinks, special files, inaccessible directories, unsafe names and limits
  make the inventory incomplete. Only a regular root .git file or directory is
  excluded. Unsafe paths are withheld from diagnostics. Keep paths private. An
  inspection failure preserves readable siblings and adds `unreadable` for the
  affected path. If listing the root fails, its diagnostic uses an empty path.
  A partial listing can omit unseen files. Exceeding the entry or path-byte
  limit still discards the entire partial inventory. This command makes no
  atomic snapshot guarantee.

### Inventory gaps during package review

The package inventory library checks every declared capability even if the
report contains no occurrences. For example, an unexpected uv.lock makes a
Cargo-only inventory incomplete even if every supplied Cargo occurrence has an
active grant. A package from another repository or project root cannot borrow
that grant by reusing the observation key. Original observations and inventory
details remain private.

This library relies on trusted report mappings and complete observations. The
discovery command continues to report unverified coverage. The library does not
run checks or change existing workflow requirements.

#### Evaluate a supplied inventory

Call
`jobsworth.inventory_outcomes.evaluate_inventory(config, evidence, policy, now)`
after verifying the authority request and the report mapping. Pass the
admitted configuration, immutable `Evidence`, selected package policy and one
timezone-aware UTC instant in that order. Use
`coverage_key(repository, target, capability)` for the observation and every
package row it supports. A display name change leaves this key unchanged.
Changing the accepted inputs requires a new observation.

Read `result.packages.outcome.status` and all its diagnostics before using
`result.packages.decisions`. An unsupported capability remains incomplete even
when its observation says complete and there are no rows. A withheld row has no
decision. The original evidence and inventory can contain private paths, so
keep both out of public logs. This pre-release library addition needs no
migration of existing policy files.

Use `jobsworth.package_outcomes.evaluate_batch` only when you already have
trusted requirements and bound rows. Use `summarize_packages` in that module
when decisions are already available. Neither call reconciles files. For
file-backed review, follow the
[inventory integration guide](developers-guide.md#bind-inventory-to-package-outcomes).

The existing pre-release package interfaces remain available. This addition
changes neither their call signatures nor the policy format. There is no
released predecessor to migrate and no release version has been selected.
