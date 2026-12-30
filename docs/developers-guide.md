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

## Aggregating audit outcomes

Use `jobsworth.outcomes.summarize` with typed tuples of required keys,
observations for required capabilities and reported diagnostics. Keep optional
observations separate. Supply the original sequences so duplicate keys remain
detectable. Empty requirements, blank keys, missing or unexpected observations,
duplicates and partial or failed states yield incomplete diagnostics. Pass
blocking findings after policy evaluation. Keep accepted occurrences in the
evidence store. The summary preserves all supplied diagnostics and observations
in canonical order while choosing one exit according to the design. This pure
library does not implement the audit command or authenticate evidence.

Use `jobsworth.package_outcomes.summarize_packages` to connect supplied package
decisions to this calculation. Pass each decision with its observed capability
key. The caller must retain the complete original decisions and ensure every
occurrence is supplied. Zero decisions can accompany a complete observation. A
missing observation, repeated coordinate within one capability, mixed
evaluation times or a decision evidence gap makes the result incomplete. The
summary uses capability keys and stable reasons, never raw report fields. An
unaccepted occurrence remains blocking even when another problem wins.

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
CLI reads files and serializes diagnostic records. Its private
`_read_documents` helper preserves argument positions for unreadable files.
Only the CLI uses placeholders to align read errors with decoder output. Static
codes and schema-owned locations exclude arbitrary keys and parser excerpts.
Authority adapters retain the snapshot commit alongside the decoded ledger.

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

The local authority binds one `GitRunner` per object store. The Cuprum
implementation uses immutable `GitSettings` supplied by trusted application
wiring. Neither settings nor invocation callbacks come from policy. Reference
qualification and regular tree entry parsing are pure. The runner captures
object bytes in private temporary storage outside the checkout and rejects a
size mismatch before returning any bytes.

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

Callers supply validated policy values implementing the read-only `Scope`
protocol. Its members are `kind`, `repositories`, `groups`, `target_paths` and
`profiles`. Supply canonical facts in `ScopeContext` through `repository`,
`target_path`, `profile` and `local_repository`. A value of `None` means the
fact is missing. Bind `local_repository` to the trusted repository identity for
the local ledger, independently of the proposed source.

A `global` scope allows any known repository. A `repository` scope lists exact
repositories. A `local` scope requires equality with `local_repository`. A
missing local binding yields unknown membership. For a `group` scope, pass
`AuthoritySnapshot.groups` as the `groups` argument. Its type is
`tuple[tuple[str, tuple[str, ...]], ...]`, pairing each group name with its
member repositories. An undefined referenced group leaves membership unknown
unless another referenced group establishes membership. A matched `ScopeResult`
has an empty `reasons` tuple.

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

Composition checks each withdrawal component against the same identifier
grammar as document admission. A malformed component raises `CompositionError`
without a document coordinate. The public façade prepares each grant using
`policy_values.timestamp`, the shared timestamp codec. Invalid direct grant
intervals raise `CompositionError` even without a lifetime cap. The original
strings remain intact for replay.

The internal `composition_core.PreparedGrant` binds the original grant and
origin to an exact duration. Only the admission façade constructs these values
for evaluation. The core compares typed intervals without decoding documents or
timestamps. Keep external callers on `compose_policy` so they cannot omit
admission.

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

The Linux adapter checks ownership with `os.getuid()` and stages entries
through directory descriptors under `/proc/self/fd`. Each `ProofCache` binds
its own `FileOperations` so failure tests exercise real descriptors without
changing process-wide functions. Other platform support is unqualified. The
cache port raises an explicit failure for corrupt evidence; `acquire_authority`
converts expected failures to incomplete selections. It never silently changes
authority mode.

`AuthoritySelection.status` is `complete` or `incomplete`. Incomplete results
carry no snapshot, a stable `diagnostic`, a document ordinal when available and
the resolved `commit` when known. Filesystem failures use
`source-filesystem-error`, `cache-load-failed` or `cache-publish-failed`.
Interruption and programming failures propagate. For example,
`AuthorityRequest("live", "github.com/example/policy", "main", "index.toml")`
explicitly selects live local authority. Pass it with `LocalGitAuthority` and
`ProofCache` to `acquire_authority`; inspect `status` before using its snapshot.

### Cache commands and measurements

In `jobsworth/authority_modes.py`, `query_authority` never writes. A cold read
returns a pending proof. Only `publish_proof` replays that proof and stores it
against the original request. The application command `acquire_authority`
orchestrates these steps. Pass the same trusted admission callable at both
steps and to the `ProofCache` facade. The default uses the TOML adapter.
Pending data is internal to the trusted process. Never deserialize pending
records from a client or treat them as authority selections.

The `VerifiedCache` facade in `jobsworth/verified_cache.py` validates before
publication and after retrieval. The injected `EnvelopeStorage` handles opaque
bytes. `ProofCache` in `jobsworth/authority_wiring.py` binds admission to
`file_storage` in `jobsworth/cache_storage.py`. The earlier
`jobsworth.cache_files` import path remains available to consumers. The storage
adapter does not select policy. The `jobsworth/cache_codec.py` codec owns both
directions and binds the same format version to the key and envelope.
Membership and Git object validation belong to `jobsworth/git_membership.py` and
`jobsworth/git_proof_codec.py`.

Pass explicit `services=membership_services()` to both the mode query and
publication. The application edge in `jobsworth/authority_wiring.py` supplies
the admission and collection pair and the filesystem error boundary. Supply
`admit=services` to `acquire_authority` to customize both steps. Import the
command directly from `jobsworth.authority_wiring`. The default
`git_membership` adapter in `jobsworth/git_membership.py` alone requires raw
Git object reads.

Hosts can count one event per acquisition using the bounded
[cache outcomes](users-guide.md#cache-outcomes). Count `published`,
`publication-failed` and `miss` as cold reads. Use only known mode and
diagnostic labels, mapping others to unknown. Never attach paths, identities,
commits or raw errors to counters.

The policy port in `jobsworth/policy_cache.py` supplies `ProofObjects` and the
single `ProofError` shared by the codecs, storage boundary and mode service.
The Git adapter defines `GitProof` values. Verified storage uses the cache
codec's `cache_key`, `encode_envelope` and `decode_envelope` functions. Import
`acquire_authority` from `jobsworth.authority_wiring` when migrating callers of
the earlier draft re-export.

Inject `FileOperations` per cache to exercise directory creation, relative
opens, metadata and owner checks, stream construction, publication and cleanup.
Both metadata checks compare the expected user ID before accepting the
descriptor. On Linux, `FileOperations.stage` directs the temporary file factory
to the pinned directory through `/proc/self/fd`. This preserves the directory
binding if its path moves during staging.

The private cache adapter owns each directory and entry descriptor in
`_owned_descriptor` before reading metadata or wrapping a stream. The stream
borrows its descriptor with `closefd=False`. Never retry a failed close on a
descriptor number that the kernel can reuse. Unlinking a failed staging file is
best effort. A cleanup error must preserve the initial publication error or
interruption. If the filesystem refuses cleanup, a private staging file can
remain. It is never read as the keyed generation.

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

### Compose a selected policy

Call `jobsworth.selected_policy.compose_selection(selection, local, scope)`
after acquisition. Supply admitted local ledgers and the trusted scope for the
repository. The function takes the central ledgers, group membership and limits
from the same selected snapshot. Keep the returned selection with the result so
an explanation can distinguish a current revision from a pin with unchecked
revocation.

Check the diagnostic before using the composition. An incomplete selection
provides no policy, even when a local ledger contains an otherwise eligible
grant. Finish any pending cache publication through the acquisition path. Never
substitute a local-only request after a failed live selection. Explicit
local-only mode uses no central ledgers or groups.

The function consumes trusted acquisition results. It cannot authenticate a
selection constructed from arbitrary data. It does not evaluate expiry. Use the
same explicit UTC instant for every lifecycle decision after scanning.

See [composition semantics](users-guide.md#composition-semantics) for the
public call. The adapter reuses `jobsworth.authority.decode_ledger` to admit
each central document. `SelectedPolicy.diagnostic` preserves an acquisition
diagnostic, reports `publication-pending` for unfinished publication or
`invalid-selection` for inconsistent provenance, and is `None` on success.
`CompositionError` and `AuthorityError` propagate to the caller.

## Supplied package evaluation

Use `jobsworth.package_evaluation.evaluate_package` for one normalized package
occurrence and a complete set of admitted policy ledgers. The caller supplies
an offset-aware instant, verified report digest and pointer, exact normalized
identity, and trusted local repository and authority facts. The evaluator binds
composition to the occurrence's own repository, root and profile, then checks
lifecycle and every literal selector. This prevents reuse of a composition
built for a different target. No data is read from the filesystem or clock.

The public function is the application boundary. It normalizes the instant to
UTC and constructs one frozen, private admission record. Its constructor uses
`package_admission.coordinates` once for the supplied occurrence and pairs each
composed entry with its own `package_admission.grant_times` result. Callers
cannot inject independent validity flags, times or a composition for a
different target. The private domain decision consumes the bound facts without
parsing timestamps, digests or pointers. The original strings remain available
for replay. A blank selector is missing evidence and carries no known mismatch
reason.

Each assessment retains the original entry and all rejection reasons. The
decision also preserves unmatched withdrawals and evidence gaps independently.
An exact central match can coexist with unknown local scope. Such a decision
has is_accepted true and is_complete false. Neither flag implies complete audit
coverage. The caller must separately verify report membership, digest and
provenance, the authority selection and every required capability.

A known target mismatch can coexist with unknown repository authority. The
combined scope status excludes the grant, while the independent scope_unknown
gap keeps decision completeness false. Known exclusions alone leave no evidence
gap.

## Record package decisions

Use `jobsworth.explanation.encode_decision(decision)` to project one
PackageDecision to private JSON bytes. Retain the returned bytes and its
`occurrence` value in the protected evidence store alongside the immutable
report. A missing digest or pointer cannot identify a recorded occurrence. No
filesystem path is part of the interchange format.

The closed schema contains `schema_version` (integer 1), `occurrence`,
`report_digest`, `pointer`, `evaluated_at`, `evidence_gaps`,
`unmatched_withdrawals` and `grants`. Each sorted grant has `qualified_id`,
`owner`, `expires_at`, `removal_criteria`, `scope_reasons` and `reasons`. The
two derived fields `accepted` and `complete` appear only in the rendered
explanation. The reader rejects duplicate keys, invalid Unicode, non-finite
numbers and ambiguous array indices. A JSON null at the recorded location is
distinct from a missing member. Protect parent directories as well as file
contents.

The syrupy development dependency records one focused grant projection. Pair
snapshot updates with the semantic assertions in the behaviour test.

### Recorded explanation boundary

Treat `jobsworth.explanation` as the private output adapter. Its public
`explain_record(occurrence, sidecar, report)` entry point accepts an occurrence
ID and two immutable byte strings. The implementation in
`jobsworth.explanation_schema` checks the closed envelope and version,
identifier, original digest, resolved pointer, UTC instant and grant fields. It
uses `explanation_pointer` for resolution after shared coordinate admission.
`explanation_grants` projects the ordered grant facts. The schema adapter
returns a typed `VerifiedRecord` containing fields, grant outcomes and evidence
gaps. Call `jobsworth.explanation.render_verified(verified)` only after
verification and any further provenance checks. It derives both status fields
from the supplied `VerifiedRecord` and returns canonical ASCII JSON bytes
without reading the report again. `explanation_json` owns strict decoding,
canonical encoding, occurrence identifiers, digests and `EvidenceError`. No
evaluator imports either adapter.

The Linux `jobsworth.explain_command` adapter owns bounded reads from regular
file descriptors and the Cyclopts command. Python callers can supply a reader
taking a path and byte limit. Pass either `sidecar` and `report` or `record`,
`store` and `source_root` as keywords to `explain`. Its `ExplainOptions`
preserves the distinction between absent and empty options. Cyclopts excludes
both the reader and the store factory from parsing. The
`jobsworth.cli.run(argv, *, store_factory=ReportFiles)` dispatcher accepts
arguments without the executable name and uses Cyclopts to select the command
once. Before parsing, the dispatcher checks the registered command prefix for
privacy. This protects the error stream even if the sole parser invocation
fails. The prefix check stops at the command, so policy file names cannot
switch the output format. Register private commands in `_PRIVATE_COMMANDS` to
select their sanitized error envelope by callable identity. It disables
automatic parser diagnostics for this command so an unexpected option cannot be
reflected. Successful rendering exits zero. Incomplete evidence, usage and
internal errors return two, three and four with fixed diagnostics on standard
error. Interruption exits 130 silently. Policy commands retain their existing
machine-readable failure envelope.

The immutable decision and historical reader share the domain functions
`GrantOutcome.is_match`, `any_grant_matches` and `evidence_complete` in
`jobsworth.package_evaluation`. The reader rejects an excluded scope without a
corresponding grant rejection. Domain tests and generated sidecar projections
compare the complete ordered traces and derived outcomes. Neither command
trusts a sidecar to authorize an audit.

## Offline policy explanation

The `policy_explain` command in `jobsworth.policy_explain_command` binds a
`jobsworth.policy_loader.PolicyReader` to the verified proof cache and
`jobsworth.policy_files` for bounded configuration and ledger reads. The reader
walks components using directory descriptors with link following disabled and
reads only regular files. The operator supplies trusted parent directories.
Pinned mode uses the existing `ProofCache.load` read boundary and reconstructs
the snapshot from that verified in-memory proof. No source adapter or cache
writer is available through this command. Safe opening requires O_NOFOLLOW,
O_DIRECTORY, O_NONBLOCK and descriptor-relative open. If a capability is
absent, policy reads fail with `incomplete_evidence` and exit 2 without a
fallback. Native Windows execution remains unverified.

`jobsworth.policy_explanation.describe_policy` composes admitted policy for one
scope context and UTC instant. It takes `PolicyInputs` from
`PolicyReader.configured_policy`, which requires a unique root and profile.
`jobsworth.policy_composition.Guardrails.local_only()` allows local exceptions
with no central limits only in explicit local-only mode. Pinned mode requires
the selected verified proof. `jobsworth.policy_files.read_policy_file` reads
bounded UTF-8 documents. The loader classifies missing evidence separately from
invalid text and never falls back to another authority.

The command binds a `Request` and uses `parse_instant` to require exact UTC.
The returned `PolicyReview` preserves qualified order and unmatched
withdrawals. Each `ReviewedGrant` shares `package_admission.grant_times` and
`lifecycle.evaluate_lifecycle` with package evaluation. Its `eligible` property
is true only when composition and timing reasons are both empty. Extend the
explicit field list in `jobsworth.policy_review_json.render_review`
deliberately to avoid disclosing new selector fields. Only the adapter renders
the private schema and serializes UTC timestamps. Unexpected projection
failures return 4 with empty standard output and the fixed `internal_error`
category on standard error. Exception class names and messages are private.

The offline command loads the cache adapter through `open_proof_cache` only for
a pinned request. Platforms without an owner identity operation must refuse the
cache read. Keep CLI help and policy validation independent of these cache
capabilities.

## Retain a supplied report

Use `jobsworth.report_store.retain` to publish a report and a separate
version-one receipt. Keep the receipt digest alongside the trusted decision,
coverage and diagnostics. The receipt binds scanner identity and version,
document and feed revisions, source and named input digests, policy revision
and one UTC evaluation instant. Supply a complete immutable policy revision,
including the local ledger identity if applicable. These are assertions by the
caller. The storage adapter cannot establish their truth.

For example, the following offline round trip uses synthetic evidence and an
existing private directory outside the source tree.

```python
import datetime as dt
from pathlib import Path
from tempfile import TemporaryDirectory

from jobsworth.explanation_json import digest
from jobsworth.report_files import ReportFiles
from jobsworth.report_store import Provenance, recover, retain

with TemporaryDirectory() as directory:
    parent = Path(directory)
    source = parent / "source"
    source.mkdir()
    root = parent / "private"
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    store = ReportFiles(root, source)
    facts = Provenance(
        scanner="fixture",
        version="1",
        document="schema-1",
        feed="snapshot-1",
        source=digest(b"revision"),
        inputs=(("Cargo.lock", digest(b"input")),),
        policy=digest(b"policy"),
        evaluated_at=dt.datetime(2026, 1, 1, tzinfo=dt.UTC),
    )
    key = retain(store, b"{}\n", facts)
    assert recover(store, key) == (b"{}\n", facts)
```

The `ReportStore` port separates publication from retrieval. Unlike the
replaceable authority cache, a report object cannot be superseded. The
`ReportFiles` adapter uses unnamed files, a single hard link per object and
directory synchronization after each link. A retry verifies existing bytes and
synchronizes again. Use the six `ObjectKind` namespaces for report, receipt,
record, sidecar, coverage and diagnostics. The record index is limited to
`RECORD_LIMIT` (1 KiB). Object filenames have distinct prefixes followed by the
lower-case SHA-256 hex digest. Reading verifies the exact receipt encoding and
both object digests. A missing file raises `OSError`. Invalid evidence raises
`RetentionError`. Treat either as incomplete and retain other diagnostics. Do
not retry with a different receipt.

### Bind the trusted decision record

Use `jobsworth.retained_decision` when the trusted publisher has the original
receipt, the version-one decision and supporting bytes for one occurrence.
Given the `ReportFiles` store and the receipt key returned by `retain`, the
following calls publish and verify the association.

```python
from jobsworth.explanation import explain_record
from jobsworth.retained_decision import publish_record, replay_record

record = publish_record(
    store, occurrence, key, sidecar=decision, coverage=manifest, diagnostics=diagnostics
)
assert replay_record(store, occurrence, record) == explain_record(occurrence, decision, report)
```

Keep `record` in the trusted audit log. Supply bytes for each document, even
when diagnostics are empty. Each has a separate 1 MiB maximum. The index is
limited to 1 KiB. Preserve the original bytes and restrict access to all
objects. Supporting bytes are opaque. Their presence cannot establish that a
capability ran or that the scanner succeeded.

Publication checks the decision against the retained report and its UTC
evaluation instant. It writes the index last. Retry with the same inputs if
publication fails, even if an index is visible after a failed directory sync.
Do not infer success from the existence of files. Keep the externally recorded
key separate from the store and never choose it by listing files.

The CLI supplies the private store factory to the explanation command after
argument parsing. Python callers of `jobsworth.cli.run` can inject a factory
using the keyword `store_factory`. It accepts the store and source paths in
that order. Construct the adapter without accessing evidence. Retrieve objects
through `ReportStore.get` only during replay. Missing and unreadable objects
become `RetentionError` at this boundary. The lower-level `recover` operation
still propagates filesystem errors.

The `jobsworth.record_codec` module owns the canonical version-one index and
verifies the four labelled references. Reuse it for retained decisions only.
The existing receipt codec continues to own report provenance. The two file
options bypass retained storage and keep the original diagnostics.

### Publish a package evaluation

For normalized observations, use `jobsworth.package_publication` to evaluate
and publish together. Select the policy and receipt from the same trusted run.
Given that run's aware instant, receipt key and supporting bytes, use the
returned identifiers for replay.

```python
from jobsworth.package_publication import publish_package
from jobsworth.retained_decision import replay_record

result = publish_package(
    store, occurrence, policy, evaluated_at=instant, receipt=key,
    coverage=manifest, diagnostics=diagnostics,
)
rendered = replay_record(store, result.occurrence_id, result.record_digest)
```

Record both identifiers privately after success. Publication also succeeds for
rejected grants and missing source facts. Inspect `result.decision` for
occurrence eligibility and consult the independent coverage record for scan
status. A missing report coordinate prevents publication.

## Selected package decisions

Use `jobsworth.package_evaluation.evaluate_selected_package` to apply the
selection to each occurrence. Reuse acquisition across the report, but derive
the target for every call. `LocalPolicy` keeps the local repository and its
ledgers together. The returned `SelectedPackageDecision` retains the
occurrence, UTC instant and policy trace even when acquisition withholds
composition. Admission errors propagate to the caller. The shared admission and
decision functions also serve the existing package evaluator.

## Verify selected policy during publication

Use `SelectedPackagePolicy.reference` for both retention and selected
publication. The version-one reference joins the prefix `selected-v1`, mode,
central commit (or a hyphen for local-only) and lower-case SHA-256 hex with
colons. The existing canonical JSON encoder serializes an object containing
ordered `documents` pairs of path and algorithm-qualified digest, snapshot
`groups` and `local` from dataclasses.asdict on LocalPolicy. Missing central
documents and groups use empty arrays. A change to this encoding requires a
version decision. Cache hit state is intentionally excluded.

The trusted publisher uses `PolicyReceipt` to check the reference at the same
verified read as the time and report. It projects the original decision and
publishes the index last. Keep this low-level API private to trusted callers.
Replay accepts the historical receipt without recomputing current policy.
Retain original local bytes separately. Comments and whitespace in local policy
are outside the effective policy reference.

### Combining selection and package coverage

Pass a `PackageBatch` to `jobsworth.package_outcomes.evaluate_batch` with one
verified selection, admitted local policy and an aware evaluation time. Supply
all required keys, observations, keyed occurrences and safe diagnostics. Keep
the authority trace alongside the returned batch and keyed decisions. The
summary is canonical. Decisions follow input order.

Each occurrence determines its own scope. An empty batch checks composition
with unknown target facts solely to detect policy errors. Acquisition failure
withholds decisions across the batch. The shared coordinate check therefore
operates directly on evidence. Withheld rows reuse the evaluator's identity and
coordinate validation. Never pass a withheld row as a rejected decision to the
lower-level summary. The caller still owns input admission, evidence retention
and the completeness of the occurrence list.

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

### Bind inventory to package outcomes

Use `inventory_outcomes.evaluate_inventory` with the admitted configuration, an
immutable `Evidence`, the verified `SelectedPackagePolicy` and one aware
instant. Pass the paths and traversal gaps from the same observation. Derive
each observation and row key with
`coverage_key(repository, target, capability)`. It hashes a canonical array
containing repository, root path, profile, sorted declared inputs and
capability. Display IDs do not affect it. This key is private correlation data.
It does not authenticate a report or its origin.

The domain module `inventory_binding` constructs a `CoverageIdentity` for each
declared obligation. The application entry point `inventory_outcomes` supplies
`inventory_keys.encode` to the binder. This adapter shares the canonical
evidence codec and preserves the version-one ordered tuple. Neither the report
nor policy can choose an encoder. The public `coverage_key` helper follows the
same path.

The caller verifies the exact upstream authority repository, reference and
index before supplying the selection. The integration checks mode, pinned
commit and local repository. It retains private inventory details and withheld
rows separately. Use the returned package outcome for status. Its inventory
diagnostics omit paths. Supply safe diagnostic codes and keys.

Only dependency-vulnerabilities observations on recognized package profiles are
supported here. The Python profile permits the python and pypi ecosystem
spellings. Bun and pnpm also permit npm identities. The evaluator still
requires exact grant identity. Configuration checks need separate evidence and
stay incomplete here. Use the shared withheld-reason calculation for cross-row
duplicates, unobserved keys and missing identities. Never treat a withheld row
as an evaluated rejection.

The returned `InventoryResult` separates the original evidence, reconciled
inventory and package batch result. Call
`package_outcomes.withheld_reasons(batch, prior)` with withheld rows in `batch`
and bound rows in `prior`. The latter seeds the set of observation key, report
digest and pointer triples. Reusing one across the two sets produces a
duplicate diagnostic without evaluating the bound rows again. The default empty
tuple applies when the entire batch is withheld.
