# Jobsworth technical design

**Status:** proposed, revision 0.4, 2026-12-29. **Scope:** the local and
trusted-CI audit contract for the supported dependency and configuration
inputs. **Audience:** maintainers implementing, reviewing, or operating the
audit. **Runtime:** Python 3.14. See
[terms](terms-of-reference.md), [ADR](adrs/adr-0001-scanner-and-policy-boundary.md),
and [roadmap](roadmap.md).

## 1. Architecture

Jobsworth uses **Trivy** for dependency vulnerabilities and **Checkov** for
configuration checks. It plans exact targets, resolves one coherent
central-policy snapshot, collects immutable native JSON, evaluates scoped
grants, and writes a decision sidecar plus coverage manifest. A passing result
means the *declared* checks completed and no finding remains unaccepted; it is
not a vulnerability-free certificate.

| Ecosystem      | Scanner                                             | Explicit limitation                                                                         |
| -------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Rust           | Trivy on Cargo.lock/manifests                       | No RustSec health or function-reachability claim                                            |
| Python         | Trivy on supported locked inputs, initially uv.lock | No implicit environment resolution                                                          |
| Go             | Trivy module inputs                                 | No vulnerable-symbol analysis                                                               |
| Bun, npm, pnpm | Trivy on supported text lockfiles                   | bun.lockb unsupported; no runtime bundle analysis                                           |
| Terraform      | Checkov static configuration                        | No provider/module advisory completeness                                                    |
| Ansible        | Checkov selected rules                              | No Galaxy or managed-host vulnerability coverage                                            |
| GitHub Actions | Checkov github_actions rules                        | No third-party action dependencies, remote workflow expansion, or repository-settings audit |

Each versioned profile specifies scanner version, expected inputs, selected
checks, dependency groups, and required capabilities. A profile ships only
after pinned scanner fixtures prove its claimed coverage. New/unconfigured
inputs, unsupported formats, missing files, or ambiguous workspace ownership
produce explicit incomplete status. Scan each Cargo workspace graph once, not
once per member.

## 2. Trust and evidence

Use Cyclopts, pathlib, and the repository's cuprum executable-catalogue
standard. Invoke scanners with argument vectors, pinned versions, controlled
environments, timeouts, output limits, and no policy-controlled commands.
Scanner output and repository content are untrusted data. Store reports outside
the scanned tree and preserve raw bytes, SHA-256, diagnostics, source/input
digests, scanner identity, policy revision, and UTC evaluation time.

A decision references a native report digest and unambiguous JSON pointer,
never a fabricated permanent finding identity. Accepted findings remain
visible. Coverage has independent `complete`, `partial`, or `failed` status per
required capability. Exceptions cannot make incomplete coverage pass.

Trivy must not inherit ambient ignores or filters. Package grants require
actual source-qualified identity; missing registry/Git revision is unknown, not
an assumed public registry. Checkov's full JSON must retain passed, failed,
skipped, and parsing-error records. Inline-skipped checks are **unevaluated**,
not accepted; native skips or silently schema-rejected workflows make required
coverage incomplete. Verify file processing and check execution against the
accepted inventory rather than trusting exit zero.

## 3. Proposed consumer configuration

```toml
schema_version = 1
repository = "github.com/example/product"
local_exceptions = "jobsworth.exceptions.toml"

[authority]
repository = "example/security-policy"
ref = "main"
path = "jobsworth/policy.toml"
mode = "live"

[[targets]]
id = "rust-root"
path = "."
inputs = ["Cargo.toml", "Cargo.lock"]
profile = "cargo-locked-v1"
required_capabilities = ["dependency-vulnerabilities"]

[[targets]]
id = "workflows"
path = ".github/workflows"
inputs = [".github/workflows/ci.yml"]
profile = "github-actions-v1"
required_capabilities = ["workflow-configuration"]
```

Target IDs are display metadata, not authorization selectors. Identity binds
canonical repository, exact target-root path, and versioned profile.

## 4. Exception and expiry semantics

Strict TOML ledgers have schema version, document type, namespace, and
exception records. Active grants require ID, category, owner, reviewer,
tracking issue, rationale, removal criteria, `created_at`, `reviewed_at`,
`expires_at`, scope, and exact match. Reject unknown fields, duplicate IDs,
empty selectors, invalid dates, and unsupported schemas.

Package matches require ecosystem, canonical name, **resolved source**, exact
version(s), and advisory identifier. File matches require scanner-qualified
rule ID, exact path, and SHA-256 of complete file bytes. A file grant knowingly
accepts every occurrence of that rule in the unchanged file; line numbers and
task names do not create a stable narrower identity.

```toml
schema_version = 1
document_type = "local-exceptions"
namespace = "local"
withdrawals = ["example-central:OLD-GRANT"]

[[exceptions]]
id = "EXAMPLE-WORKFLOW-001"
state = "draft"
category = "misconfiguration"
owner = "team:example"
reviewed_by = "team:example"
issue = "https://example.invalid/issues/1"
rationale = "Illustrative acceptance of this rule in the unchanged file."
removal_criteria = "Remove on correction, file change, or expiry."
created_at = "2026-11-01T00:00:00Z"
reviewed_at = "2026-11-01T00:00:00Z"
expires_at = "2026-12-01T00:00:00Z"

[exceptions.scope]
kind = "local"
target_paths = [".github/workflows"]
profiles = ["github-actions-v1"]

[exceptions.match]
identifier = "checkov:CKV_GHA_2"

[exceptions.match.subject]
type = "file"
path = ".github/workflows/ci.yml"
content_digest = "sha256:0000000000000000000000000000000000000000000000000000000000000000"
```

This synthetic draft grants nothing. Require
`created_at <= reviewed_at <= now < expires_at`. Expiry is **exclusive**: at
`now == expires_at`, the grant is invalid. Evaluate after scanning. Proposed
lifetime ceilings are 90 days central and 30 days local from review, subject to
pilot approval. Draft, withdrawn, and expired records never authorize. Every
selector must be true; unknown source, scope, or graph evidence cannot
authorize. Arrays are OR within a dimension, AND between dimensions.

## 5. Central Git authority

An external repository publishes an index and central ledgers:

```toml
schema_version = 1
namespace = "example-central"
exception_files = ["global.toml", "products.toml"]

[groups]
products = ["github.com/example/product", "github.com/example/worker"]

[guardrails]
allow_local_exceptions = true
max_exception_days = 90
max_local_exception_days = 30
```

Central scope is global, explicit repositories, or centrally defined groups,
optionally restricted to exact target paths and profiles. Local scope inherits
trusted repository identity. Resolve a live ref once to an immutable commit,
retrieve every ledger at that commit, validate all records and groups, then
publish atomically. A failed live authority lookup is incomplete even with a
warm cache. Pinned mode documents delayed revocation; local-only mode is
explicit and never an outage fallback.

Merge independently valid central and local grants additively, apply named
local withdrawals, reject duplicate qualified IDs, and sort deterministically.
Withdrawing one grant does not withdraw another overlapping grant. Deleting a
central grant is not a subject prohibition; central guardrails can disable
local grants. Subject bans and general local overrides are deferred.

The domain-owned `AuthorityObjects` port supplies immutable objects to the
acquisition transaction. `LocalGitAuthority` in `jobsworth/git_authority.py`
implements the port against an existing local object store without remote
fetching. The index follows the example above without a `document_type`
discriminator. Collection is bounded to 1 MiB per object, 8 MiB per snapshot
and 128 referenced ledgers. Remote transport remains unsupported.

### Implemented authority modes and cache

The application service `acquire_authority` takes an explicit
`AuthorityRequest` and domain-owned source and cache ports. Live mode resolves
the authoritative local Git store once before cache lookup. An unavailable live
source fails even with a warm cache. Pinned mode selects one full immutable
commit and records that later revocations have not been checked. Valid cached
pins remain eligible while their source is unavailable; invalid entries fail.
Local-only mode accesses neither port. Expected evidence or filesystem failures
return a structured incomplete selection with no snapshot and a stable
diagnostic; interruption and programming failures propagate. No failure changes
the mode.

`ProofCache` binds authority identity, commit and canonical index path in a
versioned JSON envelope. Base64-encoded raw commit, tree and blob objects
retain original bytes. Public cache reads verify object hashes and exact
tree-path membership, then revalidate the complete policy snapshot. Sidecar
checksums alone cannot establish membership. Bounds are 32 MiB encoded, 16 MiB
decoded, 1 MiB per object and 512 objects. The snapshot keeps its separate 8
MiB limit.

The adapter is qualified on Linux using directory descriptors and
`/proc/self/fd`. It requires an account-owned private 0700 directory and
regular 0600 entries; nonblocking admission rejects special files. Atomic
replacement publishes complete generations while existing readers retain their
original inode. The caller supplies the trusted parent path; operators manage
retention separately from expiry. This format decision stays within the
existing Git authority boundary and does not change ADR 0001. Remote live
qualification is still absent.

## 6. Cargo ancestry

Where Axinite-style exceptions need it, obtain complete source-qualified Cargo
metadata for the selected target, roots, features, and platform.
`all_paths_through_any` means every root-to-vulnerable-package path crosses an
approved ancestor. Remove approved ancestor nodes and search from all remaining
roots; a surviving route is a counterexample. Cycles terminate through a
visited set. Missing graph identity or incomplete context yields unknown. This
proves dependency ancestry, **not** vulnerable-function unreachability.
Preserve application-level removal tests during migration.

## 7. CI and failure semantics

The authoritative pull-request gate uses protected-base target configuration
and local policy against proposed source content; a head-ledger proposal may be
evaluated separately but cannot satisfy the required check. Never execute
untrusted PR code with privileged pull_request_target credentials. Pin scanner
artefacts, verify available digests, keep evidence in access-controlled CI
artefacts, and redact publication separately from original bytes.

| Exit | Meaning                                           |
| ---- | ------------------------------------------------- |
| 0    | Required coverage complete, no blocking findings  |
| 1    | Coverage complete, blocking findings              |
| 2    | Required scan or live policy authority incomplete |
| 3    | Invalid configuration or policy                   |
| 4    | Internal error                                    |
| 130  | Interrupted                                       |

Interruption outranks internal error, invalid policy, incomplete coverage, and
findings. Preserve all diagnostics even when only one exit code is returned.

`jobsworth policy check FILE...` validates document structure.
`jobsworth discover ROOT --config FILE` implements the
[local inventory milestone](#local-inventory-milestone).
`jobsworth policy explain`, `jobsworth audit` and
`jobsworth explain OCCURRENCE` remain proposed.

### Optional discovery shadow

The reusable [discovery shadow](../.github/workflows/discovery-shadow.yml)
implements a read-only diagnostic within the boundary of
[ADR 0001](adrs/adr-0001-scanner-and-policy-boundary.md). It is opt-in and
leaves required gates unchanged. Install the independent Jobsworth candidate
`d8f94cf98ccac5edc7a561697307e4b5cced5335` before checking out the consumer
trees. This prevents a proposed tool or dependency change from selecting the
checker. Only the protected base supplies authority documents. Treat proposed
files as data so that a proposal cannot admit its own new inputs or run its own
checker.

The checking step emits one fixed outcome and withholds both tool streams. Any
non-zero result fails the job with the first failing status. Success
establishes inventory agreement and base syntax only. A caller can omit the
workflow, so enforcement and evidence access require separate controls.

## 8. Verification and migration

Use Hypothesis to test expiry boundaries, independent selector mismatches,
additive merge permutation, duplicate IDs, authority failure, and
non-authorization from unknown facts. Pin scanner conformance fixtures for
clean/vulnerable inputs, unsupported formats, Checkov inline skips, parser
failures, and schema-rejected GitHub workflows. Replay identical native
evidence, policy, and evaluation time to prove deterministic decisions. Test
the Cargo ancestry algorithm against an independent small-graph oracle.

Shadow-run against Podbot, Axinite, and Wildside before removing existing
gates. Compare inventories, findings, accepted occurrences, coverage, and
existing application-level removal conditions; equal exit codes are not
sufficient. Preserve unsupported Rust health, Galaxy, provider, and
action-dependency controls elsewhere.

## 9. Prior art and decisions

Trivy and Checkov supply scanning; Jobsworth supplies the small missing
local/central expiry and decision contract.
[ORT](https://oss-review-toolkit.org/ort/docs/configuration/resolutions)
provides shared resolutions and
[Dependency-Track](https://dependencytrack.org/) provides a service-based
alternative. Neither justifies adding a hosted service now. Native ignore-file
compilation is deferred because matching source, scope, and expiry exactly
would require proving equivalence.

## References

The design draws on these sources: Trivy language coverage,[^1] Trivy
filtering,[^2] the Checkov CLI reference,[^3] the Checkov GitHub Actions
rules,[^4] Wildside's audit exception contracts,[^5] Axinite's audit ignore
guard,[^6] Podbot's audit target,[^7] and the typos-config-builder design.[^8]

[^1]: <https://trivy.dev/docs/latest/guide/coverage/language/>
[^2]: <https://trivy.dev/docs/latest/configuration/filtering/>
[^3]: <https://www.checkov.io/2.Basics/CLI%20Command%20Reference.html>
[^4]: <https://github.com/bridgecrewio/checkov/blob/main/docs/5.Policy%20Index/github_actions.md>
[^5]: <https://github.com/leynos/wildside/blob/f682d1e47e4689ecb6a76fae05834c652b02baf6/tests/workflow_contracts/audit_exception_test.py>
[^6]: <https://github.com/leynos/axinite/blob/fff22f8a137bcd01cba2b5729ae698afe41c2461/scripts/verify_audit_ignore_paths.py>
[^7]: <https://github.com/leynos/podbot/blob/6e46a97fd0640bc7608674a31d5e05398da1afca/Makefile>
[^8]: <https://github.com/leynos/typos-config-builder/blob/ed29c47f3308a6197ebd5fe6be34e25442105963/docs/typos-config-builder-design.md>

## Implemented structural policy admission

Task 1.2.1 defines consumer and ledger validation through
`jobsworth policy check FILE...`. The command validates structure independently
of authority resolution and grant eligibility. Scope tables use `kind` equal to
`local`, `global`, `repository` or `group`. Repository scope requires a nonempty
`repositories` array and group scope requires a nonempty `groups` array. Local
scope requires `target_paths` and `profiles`. Central scopes may restrict those
dimensions too. Selectors within each array are alternatives. Unknown fields
and empty selector arrays fail. Central group membership is validated during
atomic authority resolution in task 3.1.1.

Package subject tables use `type = "package"`, `ecosystem`, `name`, `source`
and nonempty `versions`. File subjects use the fields in section 4. Namespace
and ID components contain ASCII letters, digits, dot, underscore or hyphen and
start with a letter or digit. Namespace-qualified IDs are unique across all
supplied ledgers. Every stored record requires full metadata, including for
draft and withdrawn states. Timestamps are quoted offset strings with
microsecond precision or less. Instants that cannot be represented in UTC fail
admission.

Structural admission constructs frozen configuration, ledger, grant and scope
models in `jobsworth.policy`. TOML tables and parser failures belong to
`jobsworth.toml_adapter`, which publishes typed documents only after complete
validation. Syntax helpers admit exact versions through Packaging or
semantic-version according to the documented ecosystem spelling. Unknown
ecosystems and wildcard versions fail. Parser recursion and oversized integer
failures produce static invalid-policy diagnostics without parser excerpts.

Task 1.2.1 domain constructors own authority mode/selector compatibility,
pinned full-object-ID constraints, required inventories and target-ID
uniqueness. Domain violations identify logical fields. Adapter-owned
`Diagnostic` records and `policy_diagnostics` translate those fields to stable
JSON pointers. Scope and grant records contain no document coordinates.
`policy_match` owns ecosystem name/version parsing. The domain imports only the
standard library, and lifecycle timestamp evaluation remains separate.

Python grant names must already have the normalized PyPA spelling. Cargo names
preserve case and Unicode alphanumeric code points without applying
crates.io-only publishing restrictions. npm, pnpm and Bun names preserve exact
legacy URI-safe and scoped spellings, including case. Go module path case is
preserved and lexical path/hostname restrictions are checked. Local-source
resolution and version-to-module binding belong to profile qualification.
Repository identities reject empty DNS labels and invalid label boundaries.
These checks validate selectors without claiming scanner or source coverage.

## Python inventory selection (task 2.2.1)

An independent admission function accepts supplied manifest and lock bytes, a
complete marker environment and explicit groups. The TOML adapter binds direct
requirements to unique source-qualified identities before selection. The pure
selector tracks visited package, group and extra combinations. This preserves
overlap and terminates on cycles. Only a complete traversal can publish an
inventory. Permission to accept a finding never derives from inventory
membership. Scanner reconciliation remains pending.

### Supplied JavaScript workspace data

The inventory boundary accepts explicitly supplied npm generation 3 or pnpm
generation 9 documents. Retain installed location separately from package
identity to distinguish nested copies. Ownership is checked against the
complete manifest map before traversal. Missing evidence remains a diagnostic
even when known packages are reachable. The adapters share category traversal
and immutable output only after format-specific binding. PyYAML 6.0.3 moves
from the development group into the runtime lock for bounded pnpm node parsing.
This library introduces no new policy authority or native report capability.

## Bun inventory boundary

The independent 4.1.3 library accepts a bounded subset of generation 1 Bun text
input with one root workspace. The bun_document adapter decodes UTF-8 JSON with
trailing commas in lock documents only. The bun_records adapter binds tuples to
records and checks version requests. The bun_graph module preserves distinct
full slot paths and computes two independent closures. The bun_profile module
reconciles manifest declarations before returning immutable slot observations
and sorted diagnostic codes. The npm and pnpm adapters share this package, but
Bun retains its own slot and peer semantics. Inventory membership alone cannot
authorize an exception.

The second Bun tuple string records a package URL when present. Its host does
not establish the registry that resolved the package. Keep the exact URL
private and carry the unknown-registry gap independently of the URL, patch
digest and class membership.

Root peer optionality comes from explicit manifest metadata. The lock may also
mark a missing required peer as optional. Without a package manifest, that
marker is ambiguous. Preserve missing optionality evidence independently from a
definite required-edge failure. Traverse every present optional edge.

### Local inventory milestone

The [optional discovery shadow](#optional-discovery-shadow) runs this
comparison against proposed files with separate base authority.

The local `jobsworth discover ROOT --config FILE` command reconciles accepted
paths with observed candidate names. Linux traversal is descriptor-relative and
bounded. The adapter reports coverage as unverified, including on an exact
inventory match. Actual input generation, workspace graph admission and
protected-base execution remain separate qualification obligations.

The discovery file adapter shares no-follow descriptor operations with the
bounded configuration reader through `discovery_io`. A query can replace the
operations for that invocation alone. The admission query distinguishes access
failures, non-regular files, oversized files, changed lengths, invalid
documents and ledgers supplied as configuration. Only the command boundary
collapses those reasons into one private failure.
