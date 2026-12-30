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

- `.github/workflows/discovery-shadow.yml` provides an opt-in reusable
  diagnostic for pull requests. See
  [shadow isolation](#verify-discovery-shadow-isolation).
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
`Ledger.qualified_ids` exposes their immutable namespace/ID view in record
order. `jobsworth.toml_adapter.decode_document` converts TOML text to a typed
`Configuration` or `Ledger`. `check_documents` in that adapter returns sorted
immutable `Diagnostic` records for a document list. Those records and
source-pointer rendering live in `jobsworth.policy_diagnostics`. Domain
`PolicyViolationError` errors contain logical field coordinates. The adapter
maps them to schema-owned pointers without adding document locations to models.
These operations perform no filesystem, scanner, Git or clock operations. The
CLI reads files and serializes diagnostic records. Static codes and
schema-owned locations exclude arbitrary keys and parser excerpts. Authority
adapters retain the snapshot commit alongside the decoded ledger.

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

Policy field validators share `matching_text` for complete lexical grammars.
Only implementation-owned expressions enter this helper. Policy documents
cannot supply regular expressions or commands.

The existing field-table validator defaults to no optional fields and a root
location. Required-only wire shapes reuse those defaults. Nested shapes supply
their location and shapes with optional fields supply those fields explicitly.

`jobsworth.policy_match` is the concrete finding-identity codec. It owns the
ecosystem grammars and Packaging/semantic-version calls. `jobsworth.policy`
imports only the standard library. Lexical field admission remains in the
codecs, while model constructors protect cross-field policy constraints. Tests
keep the shared ledger text and its mutation matrix in a declarative TOML
fixture. Direct model tests require no serialized documents.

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

## Central authority object acquisition

`jobsworth.authority.acquire_snapshot` accepts a domain-owned object port,
resolves its reference once and validates the index and every central ledger
before returning an immutable snapshot. The index follows design section 5
without a document-type discriminator. Namespace, qualified grant IDs and
centrally defined group references are checked across all documents. Group
names and exact repository members are sorted deterministically. Duplicate
members fail validation. Explicit guardrail values are preserved as policy
data, and the sample lifetime limits have not been ratified as defaults.

The public acquisition function is the composition root. The pure transaction
receives object and document-decoder ports; it imports neither Git execution
nor TOML codecs. The concrete decoder admits each document once per acquisition
into an immutable `AuthorityIndex` or policy `Ledger`. Cross-document checks
use typed grant identifiers and group selectors. All three central guardrail
fields are required explicitly. Original byte evidence remains unchanged in the
snapshot. A later replay may decode that immutable evidence separately; this is
distinct from repeated admission inside one acquisition.

`jobsworth.authority_index` is the dedicated authority-index TOML adapter. It
owns UTF-8/TOML parsing and the closed section-5 wire schema, returning a frozen
`AuthorityIndex` from `decode_index`. The separate ledger wire shape is owned
by `jobsworth.toml_adapter.decode_document`. The composition root connects both
codecs; the index adapter does not invoke the ledger adapter. Parsing and
wire-field validation belong to these adapters; grant authorization and
snapshot-wide relationships do not. This division does not require relocating
one adapter's parser into another adapter.

`jobsworth.git_authority.LocalGitAuthority` reads an existing local Git object
store. It performs no remote fetch. Unqualified names resolve in `refs/heads`,
while `HEAD`, explicit references and full commit IDs remain explicit. Blob
reads reject symlinks, gitlinks and noncanonical relative paths, preflight
immutable object sizes and preserve original bytes outside the repository.
Limits are 1 MiB per object, 8 MiB per snapshot and 128 referenced ledgers.
Callers may lower the aggregate byte limit. Git replacement objects, lazy
fetching, system/global configuration and hooks are disabled. Each plumbing
command has a 15-second deadline. Git failures expose stable diagnostics.

A snapshot contains the commit, original document paths, bytes, digests and
normalized group membership. The caller must bind the authority identity and
requested index path alongside it. The
[policy authority cache](#policy-authority-cache) adds persistent caching and
explicit live, pinned and local-only orchestration. Remote transport remains
unsupported; local tests establish no remote-live qualification claim.

The package requires `cuprum==0.2.0b2` at runtime. `jobsworth/git_commands.py`
uses it for controlled Git plumbing; the pin and its resolved dependency graph
are recorded in `pyproject.toml` and `uv.lock`.

## Exact scope evaluation

`jobsworth.policy_scopes.match_scope` consumes immutable, validated scope
values, canonical repository and target context, and central group facts. Its
result is `matched`, `unmatched` or `unknown`, with every failed dimension
listed in repository, target and profile order. Missing context is unknown. A
known mismatch excludes scope even when another dimension is unknown. Global
scope still requires complete target context. Scope eligibility is one
condition used by policy composition. Occurrence acceptance remains separate.

## Policy composition

`jobsworth.policy_composition.compose_policy` consumes immutable policy ledgers
and an explicit composition context. It preserves every grant and its original
metadata. Output sorts by namespace-qualified identity and retains all
independent disabling reasons. A named withdrawal affects its central grant
only. Unmatched withdrawal names remain visible. Repeating a withdrawal name
has no additional effect. Duplicate qualified grants invalidate composition.

Central guardrails require explicit local permission. Optional lifetime limits
compare expiry minus review exactly, including microseconds. An absent limit
adds no ceiling. These mechanics do not adopt any organization policy values.
The output describes availability for later lifecycle and occurrence checks.

`jobsworth.policy_authority.snapshot_guardrails(snapshot)` converts the
acquired snapshot's original index controls into composition guardrails. It
reuses the index codec and performs no additional lookup. Pass those controls
and the snapshot's group facts to `CompositionContext`. A disabled local
permission therefore comes from the same immutable authority snapshot as the
ledgers. Positive lifetime limits retain arbitrary integer precision.
Comparisons use integer day, second and microsecond components, so a large
ceiling does not overflow a platform duration constructor.

The snapshot conversion adapter uses `authority_index.decode_index` to obtain a
frozen `AuthorityIndex` from original authority bytes. It projects explicit
permission and both required lifetime caps into composition controls.
Acquisition and later immutable-byte replay share this interpretation. The
domain receives immutable controls and performs no document decoding.

## Policy authority cache

The application service `acquire_authority` takes an explicit
`AuthorityRequest` and domain-owned source and cache ports. The selected source
is an existing local Git object store. Remote fetching requires separate
qualification. Live mode resolves its ref once before reading any cache. An
unavailable live source returns an incomplete selection with no snapshot, even
when valid cached evidence exists. Pinned mode requires a full immutable commit
and records that subsequent revocations have not been checked. Local-only mode
accesses neither source nor cache.

`ProofCache` construction only configures its path. `store` creates the private
directory; `load` treats an absent directory as a cold miss. The directory is
owned by the invoking account with mode 0700 and regular entries with mode
0600. It publishes one complete immutable file through atomic replacement and
syncs the file and directory. Readers retain one complete generation during
concurrent publication. The parent path is supplied by the trusted caller.
Temporary files left by process termination are unused and follow the
operator's cache retention policy.

Cache keys bind the authority identity, full commit, exact index path and
format version. Raw Git objects are verified against their object identifiers
and traversed from the requested commit through regular-file tree entries.
Policy validation runs again against the resulting original bytes. Sidecar
checksums alone cannot establish this membership. Encoded envelopes are capped
at 32 MiB, decoded proof bytes at 16 MiB, each object at 1 MiB and the object
count at 512. The policy snapshot retains its independent 8 MiB limit.

The cache adapter uses Linux directory descriptors and `/proc/self/fd` for
staging. Other platform support is unqualified. The cache port raises an
explicit failure for corrupt evidence; `acquire_authority` converts expected
failures to incomplete selections. It never silently changes authority mode.

`AuthoritySelection.status` is `complete` or `incomplete`. Incomplete results
carry no snapshot, a stable `diagnostic`, a document ordinal when available and
the resolved `commit` when known. Filesystem failures use
`authority-filesystem-error` without leaking paths. Interruption and
programming failures propagate. For example,
`AuthorityRequest("live", "github.com/example/policy", "main", "index.toml")`
explicitly selects live local authority. Pass it with `LocalGitAuthority` and
`ProofCache` to `acquire_authority`; inspect `status` before using its snapshot.

## Policy interaction verification

The policy interaction tests use disposable local Git authorities and private
verified caches. Selected snapshot bytes are decoded through `decode_document`
before being passed to composition and lifecycle evaluation. Assertions bind
results to the authority commit, document digests, explicit mode and fixed UTC
instant. A central deletion, a named local withdrawal and expiry have separate
witnesses, preserving overlapping grants throughout.

Run the policy interaction and behavioural test modules through the development
environment to replay these policy stages. They exercise the local
authoritative Git adapter. Remote fetching and audit occurrence evaluation need
their own qualification evidence. Explicit local-only selection reads no
central ports and leaves the caller's supplied local ledgers available to
composition.

## Python profile boundary

The `python_profile` entry point binds the static root project, direct
requirements, groups and explicit marker environment to a supplied lock.
`python_lock` decodes TOML and validates nodes and edge targets before
selection. `python_inventory` traverses the resulting in-memory graph once per
package, group and active extra. Preserve separate direct and transitive
memberships when adding callers. Use the existing packaging dependency for PEP
508 markers, version constraints and normalized names.

Both byte inputs have an 8 MiB limit. The supported profile bounds decoded
nesting to 32 levels, records to 4,096 and dependency edges to 16,384.
Traversal budgets 65,536 units. Each attempted edge costs one unit plus one per
requested extra before marker evaluation. This also bounds unique states.
Validate each direct declaration against root metadata, including unselected
groups. Reject unsupported input atomically. A digest identifies the supplied
bytes, without attesting to their origin.

## JavaScript inventory admission

The `js_inventory` boundary takes complete, caller-selected bytes. It does not
discover paths. The `js_wire` adapter checks duplicate keys and uses PyYAML
6.0.3 as a locked runtime dependency. YAML events reject aliases, anchors and
explicit tags before node composition. The adapter projects ordinary scalars as
text and never constructs application objects. Bound the aggregate to 4 MiB and
each document to depth 48 and 100,000 values. YAML also has a 100,000-event
ceiling.

The `js_workspace` module reconciles exact directory owners and simple
declarations. The npm adapter walks installed ancestor paths. The pnpm adapter
checks each importer specifier and resolves exact snapshot keys. Keep these
rules separate. The common `js_graph` reducer receives exact slots and
propagates runtime and development seeds independently. Its 20,000-edge and
50,000-state limits yield an explicit limit diagnostic. Test with
`uv run --locked pytest tests/test_js*.py`. The library is independent of
policy grants, native findings and CLI status selection.

The shared workspace module translates manifest fields for both adapters.
Registry syntax and integrity declarations belong to the wire adapter. The
graph receives opaque identifiers and supplies the rejection contract without
importing the decoders. In pnpm documents, reject peer-qualified snapshot keys
as unsupported before checking metadata key equality.

## Replaying a Bun profile

Share `js_wire.unique_pairs` across Bun, npm and pnpm to reject duplicate keys
before conversion loses evidence. Translate the duplicate key error at the Bun
boundary to preserve its diagnostic code.

Keep byte admission in `bun_document.decode`. The `bun_profile.inventory`
adapter reconciles the decoded root with the manifest, verifies patch bindings
and collects evidence gaps. It delegates package tuples to
`bun_records.records`, which bounds the graph and keys each record by its exact
slot. Use `bun_records.satisfies` for direct requests and overrides.
`bun_graph.reachable` walks runtime and development roots separately and
returns both sets alongside missing edges and uncertain peers. Retain both
diagnostic sets even when a slot is reachable from neither root class.

Pass immutable input bytes to the pure inventory adapter. Only supply patch
bytes from a separately verified snapshot. The keys must exactly match the
declared relative paths.

```python
from jobsworth.bun_profile import inventory

result = inventory("bun.lock", lock_bytes, manifest_bytes, patch_bytes_by_path)
print(len(result.slots), result.gaps)
```

The observation includes all locked platform variants. Resolution follows full
nested slots, then successive enclosing scopes and finally root slots. A
missing optional dependency is permissible. A missing required edge is a gap.
The adapter checks direct version requests and both exact and range overrides.
It does not replicate Bun's transitive version solver. Unknown sources,
mismatched names and unclassified slots prevent treating this as a verified
installation.

The immutable `Inventory.missing_edges` tuple records sorted, unique (owner
path, dependency name) pairs. The graph resolves all locked records once before
the two independent walks. Shared paths produce one diagnostic per missing
edge. Unclassified slots still contribute missing edge evidence. The root uses
Bun's empty workspace key.

The second registry tuple item is an opaque package URL. Preserve its exact
text in `Slot.package_url` and leave `Slot.registry` empty. Neither an HTTPS
origin nor a tarball path establishes an independently verified registry. Keep
URLs out of public artefacts because they may carry sensitive data.

Bun can list unresolved required peers in optionalPeers. The root manifest
settles optionality. For other packages, each unresolved peer marked this way
appears in `Inventory.uncertain_peers` with its exact owner and dependency
name. Such entries add the uncertain-peer gap. In the edge tuple, true means
optional, false means required and None means unknown peer optionality. A
required dependency takes priority over an optional declaration.

Keep Bun tuple parsing and semantic version matching in `bun_records`. The
traversal accepts typed records and two sets of root names. Its output contains
no document fields or version library objects. The profile adapter maps
observations to the public diagnostic strings. Exercise the single marked
Python fence in the Bun preview with the shared loader in
`tests/test_bun_example.py` for both integration and behavioural cases.

The graph record and public slot share `bun_graph.Package` for the path, name,
version and private package URL. Graph records distinguish three edge states
through `Optionality` and use None for an unknown registry. Only the profile
adapter converts these to the public edge and registry values.

### Review the Bun inventory snapshot

The development group installs Syrupy 8.0.2. Snapshots live under
`tests/__snapshots__/`. The Bun graph projection is recorded in
`tests/__snapshots__/test_bun_profile.ambr`. For an intentional change, run
`uv run --locked pytest tests/test_bun_profile.py --snapshot-update`. Inspect
the snapshot diff before committing. Check each changed edge and classification
against the independent assertions, then run the test again without the update
flag.

## Discovery boundary

`discovery_files` walks Linux directory descriptors without following links. A
stable tree is a caller precondition. Bound each walk to 32 directory levels,
20,000 entries and 1 MiB cumulative relative path bytes. A traversal budget
failure discards partial paths. Read configuration separately, with a 1 MiB
maximum. Never execute or import the observed project.

`discovery.reconcile` consumes typed targets and canonical regular paths. It
compares claim counts and candidate sets in both directions. Each profile
defines a filename contract only. This reducer never makes grant or execution
coverage decisions. The Cyclopts adapter `discover_command` preserves traversal
errors independently of path discrepancies. Keep unsupported profile
generations, workspace ownership and execution verification at the relevant
profile boundary. No digest or report is produced by enumeration.

The reader probes regular file access with a nonblocking, no-follow descriptor
and checks its kind before closing it. No bytes are consumed from observed
files. The root Git exclusion also checks the kind first. The reducer omits
unsafe declared targets and observed names before constructing diagnostics and
reports an independent `unsafe_name` gap. Recognized lock names overlapping
workflow YAML cause `ambiguous_kind`. The parser adapter uses the inventory
envelope for invalid discovery options and internal failures while other
commands retain their existing error contracts.

Duplicate paths yield a `duplicate_path` gap even when their set agrees with
the targets. Claim rules stay beside the profile tables because both use the
same filename vocabulary and only reconciliation consumes them. The discovery
command accepts a configuration reader and an inventory source. The file
adapter accepts a descriptor opener and a readability probe. These seams let
tests observe read-only operations without replacing process-wide functions.
Only the command edge renders the inventory envelope and selects exit status.

Use `discovery_io.FileAccess` to supply descriptor opening, directory listing,
entry metadata and descriptor metadata for a single query. Pass it as `access`
to `enumerate_inputs` or `read_configuration`. A separate `opener` argument
takes precedence for compatibility. A custom readability probe still receives
the selected opener. The traversal module re-exports the bounded configuration
reader. It checks encoding and size without admitting TOML.

Import `read_configuration` and `Opener` from `discovery_io` for new callers.
The reader raises `ConfigurationReadError`, a `ValueError` with an empty
message, for a non-regular file, an oversized file or a change in size. The
`discover_command.admit_configuration` query returns a configuration or the
specific reason `non_regular`, `oversized`, `size_changed`, `io`, `parse` or
`wrong_kind`. Check the result type before use. The command maps every
rejection to the same `invalid_configuration` gap and status
3. Do not expose details of the private authority document.

## Verify discovery shadow isolation

The reusable inventory workflow installs the pinned candidate under `tool`
before checking out either consumer revision. It uses the event's base and head
commit IDs in separate directories. All checkouts disable persistent
credentials, submodules and large file storage (LFS). The checking step runs
only the installed entry point from the runner workspace, with safe Python path
handling. Keep the runner ephemeral and the workflow unprivileged.

When updating the tool revision, verify its lock and installation separately.
Run `uv run --frozen pytest tests/test_discovery_shadow.py` on Linux. These
tests exercise the literal checking step with an installed command and confirm
that a proposed configuration would mask a new input if substituted for the
base. They cannot establish GitHub event provenance, protected branch
enforcement, evidence access or actual hosted invocation.

The authority property samples eight examples per run. Each uses a fresh
workspace, a subset of Cargo manifests, lockfiles and Go module declarations,
and independent proposed document bytes up to 64 bytes each. A leading NUL
makes the selected base document invalid regardless of its generated suffix.
Two literal replays per example retain their individual 30-second timeouts. The
example deadline allows 65 seconds for both calls and setup. This bounds the
exercise without claiming exhaustive coverage of every input ecosystem.

The project test environment exercises the current branch. To verify the actual
shadow pin separately, archive its exact Git revision into an empty tool
directory and run the workflow's frozen installation there. Point the replay
workspace at that installation. Check the installed Python modules against the
archive before comparing exit statuses, fixed status lines and the proposed
executable sentinel. Repeat for the proposed replacement revision before
considering any pin change.

Redirect each tool command separately. Preserve its exit status immediately,
stop before discovery on a base failure and map the result to one fixed
message. Do not retain a descriptor to the job log in the child process. The
test double writes private markers to both streams. The assertions require
exactly one approved line on standard output and empty standard error.
