# Developer guide

This guide explains the contributor workflow for the generated project.

## Local workflow

The public entrypoint for formatting, linting, typechecking, tests, and
spelling is `make all`. Narrower Make targets may be invoked when investigating
a specific failure, and changes should be reconciled with the aggregate gate
before being considered complete.

`make lint` checks tracked and untracked Python sources discovered by Git,
including sources under hidden action directories. It runs Ruff 0.17.8,
Interrogate for 100% docstring coverage, Pylint, the DF12 Python lint plugin,
Ambrleaks on `tests/`, the strict Skylos gate and Vulture on test helpers, the
shared Nose duplication gate, and workflow/action validation. Pylint's base
sweep runs on PyPy 3.12 when the selected Python baseline is exactly 3.12; for
a newer baseline it runs on CPython at that baseline. The baseline is the
selected `python_version`, with 3.12 as the minimum supported version. The DF12
Python Lints v0.4.0, Ambrleaks, Skylos, Vulture, and duplication tools run as
isolated tools on Python 3.14.

With default Git source discovery, `fmt`, `check-fmt`, `lint-python`, and
`typecheck` stop with a diagnostic before running tools if Git or repository
metadata is unavailable. GNU Make 4.2 or newer captures one Git result and
checks its `.SHELLSTATUS` immediately; the tools share that captured source
list. `help` and `build` do not depend on source discovery; initialize the
generated project with `git init` before its first quality-gate run.

Rust-enabled projects declare only the PyO3 module initializer as a runtime
entrypoint. The native import tests exercise that boundary, and unused sibling
functions remain blocking.

`make typecheck` runs `ty`, pinned at `0.0.56`: unpinned installations broke
repositories when ty 0.0.56 landed. Bump the pin deliberately — update the
version and fix any new diagnostics in the same pull request.

Ruff and `ty` run from isolated tools on Python 3.14; their versions are pinned
to Ruff 0.17.8 and `ty` 0.0.56. `make check-fmt` and `make fmt` also check or
apply Markdown table formatting with mdtablefix 0.6.1.

`make lint-actions` validates YAML under `.github/` with yamllint 1.38.0,
workflow syntax with actionlint, composite actions with action-validator, and
shell scripts with shellcheck. `make markdownlint` runs markdownlint-cli2 and
the spelling gate. Spelling uses `typos-config-builder` with scope `all`.

Run `make audit` as the dependency vulnerability gate. It runs `pip-audit` for
Python dependencies, and Rust-enabled projects also run `cargo audit` from the
`rust_extension` crate directory.

## Automation scripts

### Refreshing shared documentation

Run `uv run --script scripts/docs_refresh.py --dry-run` to preview updates,
then omit `--dry-run` to apply them. The script downloads a single snapshot of
`leynos/agent-helper-scripts` on `main` and replaces existing files under
`docs/` whose relative paths match files in `documentation-library/`.

The refresh helper is specific to this maintenance command; it is not an
application interface. Matching uses the complete relative path, including
subdirectories. Project-specific documents and symbolic links are skipped, and
missing documents are not added. Identical files are left untouched. Reference
copies replace the entire local document, including local edits; review the Git
diff after refreshing. Download or archive errors stop the command before any
document writes.

The default target is this checkout's `docs/`, independent of the current
working directory. Use `--docs-dir /path/to/project/docs` to target another
directory. Cyclopts provides the CLI; standard-library HTTPS and ZIP handling
avoid external command dependencies. Tests exercise the CLI with an in-memory
upstream archive, plus byte-level convergence properties.

Behavioural tests use pytest-bdd step decorators. Vulture recognizes
`@given_step`, `@when`, and `@then` as runtime entry points; unregistered test
helpers remain subject to the dead-code gate.

### Script conventions

The [Scripting standards](scripting-standards.md) document provides guidance
for adding or updating helper scripts. New and updated scripts are expected to
use `Cyclopts` for command-line interfaces, `cuprum` for typed and
catalogue-bound external command execution, `pathlib` for filesystem paths, and
`cmd-mox` for tests that mock external executables.

Script changes should update the scripting guide when they introduce a new
convention, command catalogue, testing pattern, or operational expectation that
future contributors need to follow.

## GitHub Actions

The generated repository includes GitHub Actions workflows and local composite
actions under `.github/`.

- `.github/workflows/ci.yml` runs on pushes to `main` and on pull requests. It
  sets up the selected `python_version` baseline (at least 3.12), installs
  `uv`, validates the generated `Makefile` with `mbake`, installs CLI tools,
  then runs `make build`, `make check-fmt`, `make lint`, `make typecheck`,
  `make markdownlint`, and `make audit` except for Dependabot pull requests via
  `if: github.actor != 'dependabot[bot]'`. The Markdown target includes
  repository-wide spelling. CI provisions Go and Rust/Cargo toolchains for
  installing CLI tools, then delegates coverage generation to the shared
  coverage action. Rust lint and test tools are installed and
  `rust_extension/Cargo.toml` is passed to coverage only when the Rust
  extension is enabled.
- `.github/workflows/audit.yml` runs `make audit` against the default branch
  weekly as the compensating control for the Dependabot CI bypass.
- `.github/workflows/act-validation.yml` runs rendered workflow validation in a
  separate workflow. It installs `act`, checks Docker availability, and runs
  `make test WITH_ACT=1` outside the coverage path.
- `.github/workflows/release.yml` publishes wheels when a `v*.*.*` tag is
  pushed. It builds a pure Python wheel, creates a GitHub release with
  generated release notes, downloads wheel artefacts, and uploads them to the
  tag release.
- `.github/workflows/build-wheels.yml` is a reusable workflow for extension
  builds. It accepts a Python version and builds wheels across Linux, Windows,
  and macOS architectures via `.github/actions/build-wheels`.
- `.github/workflows/coverage-main.yml` is the one CodeScene publisher. It runs
  on pushes to `main` and on manual dispatch, in the `codescene` environment,
  and uploads coverage when that environment holds a token. Pull requests
  measure and ratchet coverage in `ci.yml` without contacting CodeScene.

- `.github/workflows/mutation-testing.yml` runs daily at 09:30 UTC and supports
  manual dispatch. It delegates to reusable workflows from
  `leynos/shared-actions`; stagger the generated cron schedule before adopting
  it alongside other repositories.

  The mutmut job is generated only when the minimum Python version is 3.13 or
  newer because the shared workflow helpers require Python 3.13 or newer.

- `.github/actions/build-wheels` wraps `cibuildwheel` with `uvx` and uploads
  architecture-specific wheel artefacts.
- `.github/actions/pure-python-wheel` builds a pure Python wheel with
  `uv build --wheel` and uploads the resulting artefact.
- `.github/dependabot.yml` enables dependency update pull requests for GitHub
  Actions and Python packages. Rust-enabled projects also receive Cargo updates.

CI provisions Go 1.27 before installing Actionlint 1.7.12, whose minimum is Go
1.25; module caching is disabled because the project has no Go module. It also
provisions stable Rust/Cargo for the `mdtablefix` `cargo-binstall` installer in
both pure-Python and Rust-enabled projects. These prerequisites do not change
the selected `python_version` application baseline. In Rust-enabled projects,
the Rust lint and test cache uses the `rust_extension -> target` workspace
while retaining the tool-cache directories; Rust-specific cache configuration
and tools remain conditional on the extension.

The `CS_ACCESS_TOKEN` secret belongs in the `codescene` environment, whose
deployment policy admits `main` alone. Without it the publisher records a
skipped upload and the run still succeeds. `make test-workflow-contracts` holds
this shape.

## Shared spelling configuration

Run `make spelling` to enforce en-GB-oxendict spelling. The shared
`typos-config-builder` gate regenerates `typos.toml` from the live estate
dictionary in `leynos/agent-helper-scripts` and the `typos.local.toml` overlay
on every run, then checks tracked Markdown. A word added to the shared
dictionary therefore needs no change here, and `typos.toml` must never be drift
checked in continuous integration. `typos.toml` is generated output, but it is
tracked: commit the regenerated file after a `make spelling` run changes it.
The local cache that keeps the gate usable when the authority is temporarily
unreachable is ignored by Git. Add only narrow project-specific terms and
exclusions to `typos.local.toml`; never edit generated `typos.toml` by hand.

The builder requires Python 3.14 or newer, so the Makefile passes
`--python 3.14` to `uv tool run`; keep it when the interpreter matrix changes.

Every other uv call goes through the vendored `scripts/uv_gate.py` helper
(`UV_GATE`), which `make` runs with `python3` 3.9 or newer. It finds `uv` on
`PATH` (outside `~/.lody`), uses the global uv cache and runs offline first
with at most one online attempt; there is no `UV` override. `make build` runs
`prepare`, so a stale `uv.lock` fails the build instead of being rewritten.
`scripts/uv_gate.py` is the shared-actions helper copied byte for byte: update
it by copying the canonical file, never by editing it, and it is excluded from
the Python targets and from the duplication gate. A `uv` that reports only
`Git operation failed` for a Git source missing from the cache is not retried
online by the helper: warm the cache once with `uv tool run` on that source.
The helper was verified here with uv 0.13.7, which names the offline reason for
a cold cache; an older uv needs that warm-up before the first `make` run.

## Policy admission boundary

`jobsworth.policy` holds immutable configuration, ledger, grant and selector
models. Constructors enforce scope, authority and inventory invariants.
`admit_document` checks qualified-ID uniqueness across validated ledgers.
`jobsworth.policy.admit_ids` updates the caller's seen set atomically and raises
`PolicyViolationError` on duplicates within or across ledgers.
`Ledger.qualified_ids` exposes their immutable namespace/ID view in record
order. `jobsworth.toml_adapter.decode_document` converts TOML text to a typed
`Configuration` or `Ledger`. `check_documents` in that adapter returns sorted
immutable `Diagnostic` records for a document list. Those records and
source-pointer rendering live in `jobsworth.policy_diagnostics`. Domain
`PolicyViolationError` errors contain logical field coordinates. The adapter
maps them to schema-owned pointers without adding document locations to models.
These operations perform no filesystem, scanner, Git or clock operations. The
CLI reads files and serializes diagnostic records. Its private
`_read_documents` helper preserves argument positions for unreadable files.
Only the CLI uses placeholders to align read errors with decoder output. Static
codes and schema-owned locations exclude arbitrary keys and parser excerpts.
Authority adapters retain the snapshot commit alongside the decoded ledger.

The installed `jobsworth policy check` command enters through `main()` in
`jobsworth/cli.py`. Status 0 means structurally valid policy, 3 means invalid
or unreadable input, 4 means unexpected internal failure and 130 means
interruption. Preserve the command's status when consuming the JSON output.

`make build-release` uses the development-only `build` frontend to produce
source and wheel distributions. Install the locked development group first. The
installed wheel requires Python 3.14, Cyclopts, Packaging and semantic-version.
Version admission delegates to those established parsers.

Policy tests combine exact diagnostic assertions, generated independent
selector oracles, executable valid/invalid BDD scenarios and an installed
wheel. Its fixture explicitly provisions exported, locked runtime requirements
with hash verification. The built wheel then installs offline without fetching
dependencies, and `uv pip check` verifies its metadata against the installed
set. Installed CLI scenarios run outside the checkout. Qualified `@bdd.given`,
`@bdd.when` and `@bdd.then` decorators register runtime steps. Existing Vulture
decorator registrations cover these entry points without excluding their bodies
or unrelated helpers.

`jobsworth.policy_values` holds the shared structural field validators.
Failures raise `InvalidDocumentError` with a location and error code.

- `table` checks required and permitted fields.
- `nonempty_text` checks individual strings and `texts` checks selector arrays.
- `choice` checks closed vocabularies and `identifier` checks ID components.
- `hostname` checks DNS labels and lengths. `repository` checks repository
  identity, including the host.
- `path` checks canonical relative paths. `timestamp` checks offset instants.
- `matching_text` matches a whole string against an implementation-owned
  expression. Documents cannot supply regular expressions or commands.

The existing field-table validator defaults to no optional fields and a root
location. Required-only wire shapes reuse those defaults. Nested shapes supply
their location and shapes with optional fields supply those fields explicitly.

`jobsworth.policy_match` applies ecosystem grammars and delegates version
parsing to Packaging and semantic-version. Its `decode_match` builds an exact
package or file selector and raises `InvalidDocumentError` for invalid fields
or inconsistent selectors. The standard-library-only `jobsworth.policy`
constructors protect cross-field policy constraints. Tests keep the shared
ledger text and its mutation matrix in a declarative TOML fixture. Direct model
tests require no serialized documents.

## Lifecycle domain boundary

`jobsworth.lifecycle.LifecycleTimes` is an immutable value containing the
stored state and three timezone-aware instants. Construction normalizes UTC and
rejects unsupported states, naive instants and UTC overflow. Policy parsing
owns timestamp syntax and the complete grant schema.
`evaluate_lifecycle(times, now)` performs no I/O and returns a
`LifecycleResult`. Its reasons follow state, creation ordering, review ordering
and expiry. Empty reasons establish temporal eligibility only. Consumers must
supply one evaluation instant for the complete evaluation. The integer-timeline
property oracle and exact-boundary mutation witness exercise these contracts
without introducing a second production evaluator.

## Binding supplied Cargo evidence

Import `CargoGraph`, `CargoPackage`, `CargoSelection` and `Capture` from
`jobsworth.cargo_domain`. The adapter still exposes the same classes for
compatibility. The domain checks dependency kinds, expected identities and
closure independently of JSON, paths and hashing. Supply a complete document
within the caller's byte limit. Neither public query nor the JSON decoder
imposes that limit.

Use `jobsworth.cargo_graph.bind_metadata` as the sole adapter between supplied
Cargo format 1 bytes and the ancestry graph. The caller must bound the bytes
and independently authenticate a `Capture` containing their SHA-256 digest and
invocation context. Construct the expected `CargoSelection` from trusted target
and inventory evidence. Copying these facts out of the same unchecked document
defeats the comparison.

Supply the workspace path, selected member IDs, platform, feature flags,
lockfile digest and complete package inventory. In `CargoSelection`, put only
explicitly requested feature names in `features`. An empty set gives no
explicit names. Record `--no-default-features` and `--all-features`
independently as `no_default_features` and `all_features`. Each boolean
defaults to false when its switch was absent. Preserve both when both were
supplied. A literal feature named `all-features` never sets a switch. A
producer that cannot establish the switches must provide no capture. Package
features describe the observed resolution, independently of these invocation
facts.

Each package includes its opaque Cargo ID, name, version, source, absolute
manifest path and activated features. A null source requires an independently
matched local manifest path. Supply the complete resolution for the requested
platform. `CargoSelection.kinds` must be `"all"`. Runtime-only graphs are
unsupported. Paths currently require absolute POSIX spelling.

The adapter checks the graph projection of format 1. Each expanded edge needs a
nonblank name and destination ID and at least one dependency kind. Cargo
represents a normal dependency with a null kind. Build and development edges use
`build` and `dev`. Each kind supplies a null or nonblank target. The private
edge reader checks every alias and kind before reducing the edge to a
destination ID. The trusted capture producer remains responsible for target
filtering. Fields outside the graph projection are outside this validation.

A successful binding provides frozen roots and read-only adjacency including
leaves. Resolve occurrences and approved ancestors within that capture only. An
absent receipt, incompatible selection or malformed graph returns `None`.
Propagate this as unknown. Do not infer success from absent graph evidence. The
capture adapter and audit integration remain pending task 2.1.2.

Use `jobsworth.cargo_graph.inspect_binding` when the caller must distinguish
unknown outcomes. Supply the same bounded input, selection and capture as
`bind_metadata`. A successful call returns a `CargoGraph`. On failure the
result is a nonempty string, so check the type rather than truthiness. The
first failing stage returns one of `missing_capture`, `selection_mismatch`,
`digest_mismatch`, `invalid_context`, `malformed_json` or `invalid_schema`.
Every reason means unknown. Keep raw values out of diagnostics. The
compatibility entry point maps all six reasons to `None`.

## Dependency ancestry

Use `jobsworth.ancestry.all_paths_through_any(graph, target, approved)` only
with an admitted graph for the exact selection. Pass `None` if binding fails.
The domain owns the frozen `jobsworth.ancestry.DependencyGraph` value. Both
`jobsworth.cargo_domain` and the metadata adapter expose this class as
`CargoGraph` for existing callers. Construct it through the binder for
operational decisions. No adapter import is needed in the predicate. Roots and
adjacency use opaque, source-qualified Cargo package identifiers. Include
explicit empty adjacency for leaves. The caller must keep these inputs stable
during the call.

An unreachable target yields `UNKNOWN`. A reachable one yields `DISPROVEN` with
a shortest surviving path or `PROVEN` when every path crosses an approved
proper ancestor. The target cannot count as its own ancestor. Only the latter
proof can satisfy this one condition of a grant. The library alone establishes
neither grant validity nor application-level removal criteria.

## Bind supplied Cargo references

Use `jobsworth.cargo_lock.inventory` for the identity projection only. It
bounds lock bytes to 8 MiB and rows to 32,768 and records the raw SHA-256. It
admits version 4 package arrays with source-free local records or literal HTTPS
registry and Git sources. Git sources need the full lowercase 40-character
revision. Treat source strings as private evidence. The projection does not
verify dependency lists, checksums or source availability.

Call `bind_reference` with a `Reference`, independent `CargoSelection` and
`Evidence` containing original lock and metadata bytes and the trusted receipt.
The adapter limits metadata to 32 MiB and reuses `bind_metadata`. The supplied
selection must already describe the exact graph. Every selected package must
own a unique lock key. Local records need an exact manifest under the selected
workspace. A local key shared across multiple manifests cannot establish
identity. The returned package identifier belongs only to that capture.
Preserve selection receipts alongside the result.

The `unused_patches` set records version 4 `[[patch.unused]]` identities.
Active and unused rows must be disjoint and share one total row limit. Neither
set substitutes for the other. The source subset requires a DNS-style HTTPS
host and optional valid nonzero port. Local manifest paths must be unique
across all selected local packages, independent of lock keys.

The bytes entry point in `cargo_lock` is an adapter. It checks Cargo package
identifier starts and continuations, retaining literal Unicode spelling, and
validates local POSIX manifest paths. The caller authenticates the capture
independently. The adapter compares its digest and invocation context. Only
after admission does it delegate to `cargo_binding.select_reference`. This
domain function compares an admitted inventory, reference and validated
selection directly. It does not interpret file formats or authenticate caller
assertions. Never call it on unverified data.

The adapter now projects each authenticated graph package into a
`SelectedPackage`. Only local entries carry a `LocalManifest`, which validates
the workspace-relative relationship and exact POSIX spelling. `Selection`
rejects duplicate identifiers, lock keys and local paths before any index is
built. Domain selection imports neither the graph nor the wire adapter. Both
use the same unresolved result. Malformed inventory and contradictory selection
evidence remain unknown to callers of `bind_reference`.

Rejected lock bytes produce `None` from `inventory`. The `Binding` result from
`bind_reference` carries a `State`. Only `SELECTED` sets `identifier`. A known
unselected external source yields `LOCK_ONLY`. Any failed admission step yields
`UNKNOWN`, which includes missing local path evidence.

For each invocation, record the literal feature names separately from
`CargoSelection.no_default_features` and `CargoSelection.all_features`. Even if
two invocations produce identical bytes, a change to either switch makes the
capture incompatible. The adapter checks this through `bind_metadata` before
projecting packages into the domain selection.
