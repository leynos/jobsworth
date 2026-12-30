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
nor TOML codecs. The concrete decoder parses each document once per acquisition
into an immutable `AuthorityIndex` or policy `Ledger`. Cross-document checks
use typed grant identifiers and group selectors. All three central guardrail
fields are required explicitly. Original byte evidence remains unchanged in the
snapshot.

`jobsworth.authority_index` owns UTF-8/TOML parsing and the closed section-5
wire schema. Its `decode_index` constructs
`jobsworth.authority_types.AuthorityIndex`. Use this domain constructor for
every decoder. It enforces distinct canonical ledger paths, the 128-ledger
bound, positive lifetime limits, Boolean permission and exact group membership.
The constructor and transaction both call `AuthorityIndex.validated_contents`.
This method returns the namespace, declared paths and sorted groups as
immutable values before any ledger read. This checks even a decoder that
skipped initialization, without parsing the index bytes twice. Invalid values
fail at document zero. Ledger declaration order is preserved.

The separate ledger wire shape is owned by
`jobsworth.toml_adapter.decode_document`. The composition root connects both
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

Instrument `acquire_snapshot` at the calling application's boundary. Record the
static `AuthorityError` code and document ordinal when present. Enable debug
logging on `jobsworth.git_commands` to collect operation outcomes. The adapter
supplies `operation`, `category`, `elapsed_s` and `timeout_s` without
installing handlers. Operations are limited to `rev-parse`, `ls-tree`,
`cat-file` and `other`. Exclude raw arguments, payloads, exception chains and
unfiltered Cuprum events from public logs.

- `success` records a completed query or a size-checked capture.
- `git-timeout` signals a command timeout. `git-executable-missing` requires a
  missing file error naming the configured executable.
- `git-object-unavailable` means Git returned a non-zero status. This alone
  cannot distinguish a corrupt object from a missing one.
- `object-size-mismatch` means captured bytes disagree with the preflight
  size. Other execution or capture I/O failures use `git-execution-failed`.
- `metadata-limit` marks bounded output overflow. `invalid-git-metadata`
  reports a decoding failure.

A snapshot contains the commit, original document paths, bytes, digests and
normalized group membership. The caller must bind the authority identity and
requested index path alongside it. The
[policy authority cache](#policy-authority-cache) adds persistent caching and
explicit live, pinned and local-only orchestration. Remote transport remains
unsupported; local tests establish no remote-live qualification claim.

The package requires `cuprum==0.2.0b2` at runtime. `jobsworth/git_commands.py`
uses it for controlled Git plumbing; the pin and its resolved dependency graph
are recorded in `pyproject.toml` and `uv.lock`.

GitCommands.run accepts metadata queries only. Use GitCommands.capture for
preflighted object bytes. It owns the temporary file. The invocation helper
shares failure translation and logging across both operations. Monotonic
elapsed time serves diagnostics only. The output settings explicitly discard
Git stderr in both modes.

### Executable guide examples

Use `tests.guide_examples.example` to load a marked example by identifier in
integration tests and behavioural steps. The development dependency
`markdown-it-py` locates fences. Close with the same character at least as many
times as it opens. Keep the marker immediately above the opening fence.
Exercise commands with controlled arguments and disposable inputs. The workflow
example dry-runs the repository test recipe with and without the opt-in. It
checks the pytest environment assignment without launching a workflow. The
refresh test supplies the published preview option to the real CLI with an
offline archive.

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
and the snapshot's group facts to `CompositionContext`. Supply the central
ledgers from that same snapshot. The caller must enforce this association. A
disabled local permission therefore comes from the same immutable authority
snapshot as the ledgers. Positive lifetime limits retain arbitrary integer
precision. Comparisons use integer day, second and microsecond components, so a
large ceiling does not overflow a platform duration constructor.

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
the admission and collection pair. The storage adapter supplies the filesystem
error boundary. Supply `admit=services` to `acquire_authority` to customize
both steps. Import the command directly from `jobsworth.authority_wiring`. The
default `git_membership` adapter in `jobsworth/git_membership.py` alone
requires raw Git object reads.

Use `Acquisition(...).run(request, source, cache)` for custom observation. The
constructor accepts a monotonic seconds callable as `clock` and a trusted
callback as `observe`. The latter receives the final selection and elapsed
seconds. It replaces the default logging adapter in
`jobsworth/authority_events.py`. Custom observers must protect the full
selection from disclosure. The default adapter publishes only bounded fields
and retains the original logger name.

Observe `jobsworth.authority.selection` at the `acquire_authority` boundary,
after publication when needed. The read-only query emits no selection event.
Use only `mode` and `cache` as counter labels. Count `published`,
`publication-failed` and `miss` as cold reads. Keep `operation`, `diagnostic`,
`elapsed_s`, `revocation_unchecked` and `commit` (a short fingerprint) in
restricted logs. Unknown modes and diagnostics become `other`. See
[monitor acquisitions](users-guide.md#monitor-acquisitions) for the handler
contract and [cache outcomes](users-guide.md#cache-outcomes) for definitions.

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

### Direct HTTPS authority

`jobsworth/https_authority.py` binds a protected authority and creates one
`HttpsTransfer` and `LooseObjects` per selection. Keep the existing mode
command as the sole owner of cache admission and publication. See
[the HTTPS example](users-guide.md#retrieve-policy-from-a-named-https-git-origin).
The host and numeric address come from protected configuration. The caller
owns address resolution and rotation. An origin mismatch must precede any
network or cache effects.

`jobsworth/https_transfer.py` uses the standard TLS client and the locked `h11`
parser for HTTP response headers. A single monotonic deadline covers network
operations. Each read debits HTTP bytes, including response headers.
`jobsworth/https_objects.py` checks loose framing and delegates object hashes
and path membership to the existing Git proof code. Each retained object is
charged once. The shared `https_checks.require` translates failed protocol
invariants into fixed proof diagnostics without echoing remote input. No object
files are written to disk by the transport.

Run `uv run --locked pytest -n 0 tests/test_https_git.py` for the network
boundary. The development dependency `trustme` issues a temporary certificate.
The fixture redirects only the TCP port to a loopback listener. It compares two
real Git revisions with local snapshots, tests an unavailable branch and checks
an offline pin and a hostname mismatch. Focused transfer tests use socket
doubles for time, fragmentation and exact byte limits.
