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
exits with status 3. Interruption exits with status 130. No arguments produces
a missing-document diagnostic. Valid structure exits zero and does not
authorize an exception or claim scanner coverage.

Every supplied document rejects unknown fields, including nested fields. Ledger
namespace and ID pairs must be unique across the invocation. All stored states
(`draft`, `active`, `withdrawn`) require complete metadata. Dates are quoted
ISO-8601 offset timestamps with at most six fractional second digits. Unquoted
TOML datetimes are rejected to avoid precision loss in TOML parsing. Temporal
ordering and lifetime eligibility are evaluated by the separate lifecycle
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
Unicode alphanumeric spelling. npm, pnpm and Bun keep exact legacy case and
scoped names. Go keeps module path case. No codec silently merges these
occurrence identities. Invalid names produce `invalid_name` without echoing the
rejected value. Repository hosts require lowercase DNS labels, with no empty
labels or leading/trailing hyphens. These are syntax checks; source identity
and scanner coverage require separate qualification.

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

## Python inventory admission

Use `jobsworth.python_profile.admit_python` with the raw bytes of
`pyproject.toml`, the raw bytes of `uv.lock`, and an explicit
`packaging.markers.Environment` containing all eleven target values. The
optional fourth argument is a frozen set of group names. Runtime dependencies
are always selected. For example, `frozenset({"dev"})` adds the development
group. A package reached from both roots records both memberships. Inspect
`direct_groups` for direct requirements and `extras` for the union of selected
extra activations.

The supported input is a single static project with an editable root at `.`,
lock version 1 revision 5, one record per canonical package name and matching
Python constraints. Registry sources require HTTPS. Git sources require an
HTTPS URL with the same full commit in the revision and fragment. Direct Git
requirements must explicitly pin that commit. Other local sources, workspaces,
dynamic declarations, root extras, multiple version candidates, source
overrides and unknown groups are unsupported. Group entries must be individual
requirement strings. Specify the target environment independently of the
machine running Jobsworth.

A successful result contains sorted packages and both input SHA-256 digests. On
failure, `error` contains a stable code and `packages` is empty. Treat this as
incomplete coverage. An inventory alone cannot establish audit coverage,
advisory applicability, artefact availability or lock regeneration parity. The
library performs no installation, fetching or execution.

Root lock metadata must include `requires-dist` and any `requires-dev`
declarations. Direct bounds, markers, extras and Git pins must agree with the
manifest. Git subdirectory fragments are unsupported. Each attempted edge and
requested extra consumes one unit of the 65,536-unit traversal budget. Overflow
returns `work_limit` without a partial inventory. Exclusion counts in the
Ghillie pilot compare the inventory with the original lock. The library returns
selected records only.

## npm and pnpm workspace inventories

The Python library accepts supplied npm package-lock generation 3 and pnpm lock
generation 9. Use `jobsworth.js_inventory.admit_npm(manifests, lock)` or
`admit_pnpm(manifests, lock, workspace)`. Supply bytes for the lock and pnpm
workspace YAML. Map each directory, including `.` for the root, to its
package.json bytes. The caller must supply the complete manifest inventory. For
example, a single package can use `{".": manifest_bytes}` and omit the pnpm
workspace argument.

Rows retain the workspace, category, installed slot, package name, exact
version, declared tarball URL and integrity string. A package reached from both
development and runtime dependencies has two rows. A nonempty `errors` tuple
means the result is incomplete. Missing sources, integrity declarations,
orphaned slots and missing edges permit inspection of known rows. Malformed
documents, stale declarations, ambiguous owners and unsupported versions reject
the inventory atomically.

A repeated key in any JSON object in `package.json` or `package-lock.json`, or
any YAML mapping in `pnpm-lock.yaml` or `pnpm-workspace.yaml`, rejects the
whole inventory. Both adapters return `duplicate-key` in `errors` and no rows,
even when both values agree. Remove the duplicate before retrying.

The admitted subset permits literal directories and terminal single-level
wildcards such as `apps/*`. Direct selectors support full SemVer versions,
caret or tilde followed by a full version, and `*`. Peer contexts, aliases,
local dependency selectors, overrides, optional or platform-dependent packages
and registry URLs with credentials or queries are unsupported. Even on plain
snapshot keys, pnpm rejects `transitivePeerDependencies` and manifest
`peerDependenciesMeta` with `unsupported-feature`. npm workspace links
establish ownership only. Missing explicit pnpm tarball URLs remain unknown
even when integrity metadata is present. No registry is inferred. The library
does not install dependencies, verify downloaded bytes or supply an audit
verdict.

## Bun text inventory preview

Call `jobsworth.bun_profile.inventory` with the original file bytes.

<!-- tested-example: bun-inventory -->
```python
from pathlib import Path

from jobsworth.bun_profile import inventory

lock = Path("bun.lock")
result = inventory(lock.name, lock.read_bytes(), Path("package.json").read_bytes())
print(len(result.slots), result.gaps, result.missing_edges)
```

Omitted declaration maps and empty maps are equivalent. A missing required root
appears in `missing_edges` even when no package resolved. A root with only
omitted optional dependencies can have zero slots. Empty declarations produce
the `empty` gap. None of these inventories proves scan coverage.

The Python library accepts one root package.json paired with bun.lock
(lockfileVersion and configVersion both 1). It rejects bun.lockb and additional
workspaces. Matching direct declarations and overrides are required. Slots
retain runtime and development membership independently. Optional and peer
dependencies present in the lock participate in this conservative inventory
regardless of installation platform.

A repeated key in any object in `bun.lock` or `package.json` rejects the whole
inventory, even when both values agree. The Bun adapter returns `duplicate` in
`gaps` and no slots. Remove the duplicate before retrying.

Inspect every gap. An empty registry string cannot identify the registry used
for installation. A root-name mismatch preserves the observed slots with an
explicit gap. Supplying a declared patch records its SHA-256 without applying
it. Missing patch bytes remain a gap. This surface does not evaluate grants,
import historical ignores, invoke scanners or establish coverage.

A root may declare only development or only runtime dependencies. The other
class then has no direct roots. A root without either class is rejected.
Membership records declared reachability across all platforms. It cannot
establish applicability to a selected operating system or processor.

Flat manifest resolutions must agree with lock overrides. Declaring both
resolutions and overrides in the manifest is unsupported. A missing optional
dependency is permitted unless another declaration requires it. A present peer
still participates in runtime classification. All package URLs retain the
unknown-registry gap. For each missing required dependency, inspect
`result.missing_edges` for the owning slot and dependency name. The empty owner
denotes the root workspace.

The root manifest determines whether an absent peer is required. A lock marker
alone cannot excuse its absence. For package peers without a supplied manifest,
inspect `result.uncertain_peers` for unresolved optionality. Each pair
identifies the owning slot and peer name. Present peers still contribute to the
observed classes.

Jobsworth checks each flat override against every observed slot of that name.
For example, `^1.0.0` matches `1.0.0` and leaves `2.0.0` with an `override`
gap. Unparsable requests also leave a gap. A matching range cannot supply
missing registry evidence. The
[Wildside shadow](https://github.com/leynos/jobsworth/pull/91) uses
`configVersion` 0, which this profile rejects.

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

## Try the inventory shadow on a pull request

The reusable `.github/workflows/discovery-shadow.yml` workflow compares the
proposed checkout with the pull request's base configuration. It is an optional
diagnostic. Keep all existing required checks. A caller can alter or omit the
call, and a successful result leaves scan coverage unverified.

Use a protected base with regular, non-symlink files `jobsworth.toml` and
`jobsworth.exceptions.toml` at its root. These names are a convention for this
example only. The first file must configure the accepted inventory. Both files
undergo generic policy syntax validation. This does not establish the second
file's role, evaluate grants or retrieve a central ledger.

Call the workflow from a `pull_request` job using
`leynos/jobsworth/.github/workflows/discovery-shadow.yml@REVISION`. Substitute
a reviewed full commit ID containing the workflow for `REVISION`. Grant only
`contents: read`, with no inputs or inherited secrets. The workflow skips other
events. It uses a separate public Jobsworth candidate at
`d8f94cf98ccac5edc7a561697307e4b5cced5335` from pull request #82, with CPython
3.14.7 and uv 0.13.2 on Ubuntu. No release is implied.

An unsuccessful comparison fails the job. The checking step withholds both
command streams and publishes no artefacts. It prints one of these fixed lines
without paths, file contents or tool diagnostics.

- `Inventory agrees (exit 0)`
- `Inventory incomplete (exit 2)`
- `Invalid configuration or policy (exit 3)`
- `Internal error (exit 4)`
- `Interrupted (exit 130)`
- `Unexpected command failure` for any other status

The step preserves the first failing exit code. To investigate privately,
repeat the policy check on the two base files and run discovery on the exact
head checkout with the base configuration. Review proposed policy changes
separately. Never run the proposed checkout's scripts for this comparison.

The tool retains observations from readable siblings when a directory cannot be
read. The shadow still fails. Resolve the access problem and repeat the
comparison before interpreting the inventory. Updating the workflow's base
branch does not update the tool pin.
