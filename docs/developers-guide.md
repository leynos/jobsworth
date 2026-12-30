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

## Supplied package evaluation

Use `jobsworth.package_evaluation.evaluate_package` for one normalized package
occurrence and a complete set of admitted policy ledgers. The caller supplies
an offset-aware instant, verified report digest and pointer, exact normalized
identity, and trusted local repository and authority facts. The evaluator binds
composition to the occurrence's own repository, root and profile, then checks
lifecycle and every literal selector. This prevents reuse of a composition
built for a different target. No data is read from the filesystem or clock.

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

## Reconciling supplied configuration evidence

Use `jobsworth.check_coverage.reconcile_checks` once per canonical target and
report. Pass tuples of `CheckPair` requirements and `CheckRecord` observations.
Keep all strings exact. Use a relative slash-separated path, a qualified rule
such as `checkov:CKV_A`, a state (`passed`, `failed`, `skipped` or
`parsing_error`) and a non-root JSON pointer. For a file-level parser error
without a rule, retain the record with an empty rule. Missing identity and the
parser error will both be visible.

The caller must supply bounded, typed inputs and independently verify
inventory, file processing, provenance and pointer resolution. The result
retains both multisets in canonical order. Diagnostic keys such as `check:0`
index the private sorted `pairs` tuple for this result only. Never publish the
private records or use these ordinals as authorization selectors. The coverage
status alone cannot authorize a finding. Repeated resource-level executions of
one pair remain ambiguous pending native qualification.

For configuration coordinates, both file policy and execution evidence use
`policy_values.path` in file mode and `policy_values.checkov_rule`. These pure
validators reject surrounding whitespace and control characters. Rule names
after `checkov:` contain only ASCII letters, digits and underscores. Inventory
paths additionally exclude colons and whitespace-padded traversal segments.
Keep each diagnostic with its capability key, including every key that shares a
report pointer.

Treat `check_coverage` as the adapter from supplied configuration records to
the shared coverage model. Its input types retain the original coordinate,
pointer and outcome strings, even for malformed evidence. The adapter checks
syntax, identifies repeated references and maps those fields to opaque keys,
observations and diagnostics. Keep vendor rule grammar and JSON pointer syntax
at this boundary. The shared `outcomes.summarize` function receives only domain
observations, diagnostics and required keys. A caller must still combine this
coverage result with policy decisions and other evidence.

## Compare file identities

Pass an admitted file selector and a `FileEvidence` observation to
`jobsworth.file_identity.compare_file`. The caller must supply complete bytes
from the same revision as the observation. Supply `None` if completeness is
uncertain. Empty bytes are a valid file. The comparison and the document
adapters share the policy domain's qualified rule grammar and canonical text
and relative path checks. Only the adapters decode document tables and attach
locations to errors. The comparison constructs a domain match with the SHA-256
digest of all bytes, including line endings. Malformed or missing observations
yield `FileComparison.UNKNOWN`. Compare explicitly with `FileComparison.SAME`
for identity. Scope, lifecycle and coverage remain separate obligations.

## Bind supplied configuration evidence to files

Use `jobsworth.ansible_profile.reconcile_playbooks` with a
`configuration_profile.ProfileInput`. The caller verifies the capture revision,
pointer resolution, admission and rule selection for one target. Bound the
product of declared files and selected rules before calling. Supply each
`SourceFile` with the exact path, complete bytes or `None`, the original
`sha256:` digest and an admission boolean. Do not recalculate the expected
digest from untrusted replacement bytes. Keep source captures, file paths and
raw records private.

The profile wrapper supplies a fixed profile name, capability and ownership
predicate to `reconcile_profile`. Callers cannot select these through policy.
The shared operation hashes each complete capture once using
`file_identity.file_digest`, independently of the rule count.
`check_coverage.executed_pairs` interprets the private pair keys at their point
of definition, keeping invalid, unexpected and ambiguous coordinates out of
attribution. A failure's `identity` is a `policy.Match` or `None`. Use the
independent `compare_file` operation to compare a grant selector against the
original bytes. Scope and lifecycle still apply separately.

Read `ProfileResult.complete` for combined file and check evidence, including
the case where pair coverage alone is clear but source admission failed. Retain
`checks.records`, `checks.coverage.diagnostics`, `gaps` and `findings`. A
complete result can contain failed checks. Treat the result as supplied
evidence only until native execution and inventory integration are qualified.

## Supplied workflow evidence

Pass a bounded `configuration_profile.ProfileInput` to
`workflow_profile.reconcile_workflows`. The caller must independently verify
the target inventory, selected rules, report pointers, full file bytes, capture
digests and schema admission. Set `SourceFile.admitted` only with positive
evidence for that definition. A missing or rejected schema receipt cannot be
inferred from a passing record.

The wrapper fixes the profile and capability and tests direct ownership of
canonical paths. It delegates the file and rule product, evidence binding and
attribution to `configuration_profile.reconcile_profile`. Inspect
`result.complete` before using any coverage claim. The pair summary alone
cannot see a rejected schema. Preserve findings for separate evaluation even
when an unrelated workflow is missing. No YAML loader, workflow executor or
file discovery pass is part of this interface.

For example, consider one ordinary definition and a supplied failing check.
This self-contained fixture computes the capture digest locally. A real adapter
must verify an independent digest from the capture.

```python
from dataclasses import replace
from hashlib import sha256

from jobsworth.check_coverage import CheckPair, CheckRecord
from jobsworth.configuration_profile import ProfileInput, SourceFile
from jobsworth.policy import Target
from jobsworth.workflow_profile import reconcile_workflows

root = ".github/workflows"
path = f"{root}/build.yaml"
rule = "checkov:CKV_GHA_1"
content = b"on: push\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ':'\n"
digest = "sha256:" + sha256(content).hexdigest()
source = SourceFile(path, content, digest, admitted=True)
target = Target("build", root, (path,), "github-actions-v1", ("workflow-configuration",))
record = CheckRecord(CheckPair(path, rule), "failed", "/failed/0")
request = ProfileInput(target, (rule,), (source,), (record,))
result = reconcile_workflows(request)
assert result.complete
assert result.findings[0].identity.content_digest == digest

rejected = replace(source, admitted=False)
partial = reconcile_workflows(replace(request, files=(rejected,)))
assert not partial.complete
assert partial.findings[0].record == record
assert partial.findings[0].identity is None
```

The check ran in both cases. Schema rejection prevents attributing the failure
to an admitted file, even though its report pointer survives.
