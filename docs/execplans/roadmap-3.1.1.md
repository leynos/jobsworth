<!-- markdownlint-disable MD012 -->
# Resolve and validate one central authority snapshot

Status APPROVED under the standing owner authorization.

Branch `roadmap-3.1.1`. Roadmap task 3.1.1.

## Purpose and big picture


A caller can resolve an authority ref once and obtain all its policy documents
from that immutable commit. A missing or invalid document yields no usable
snapshot. This makes branch movement during acquisition incapable of mixing
policy revisions. All examples use disposable Git repositories and synthetic
draft grants. No live central authority is changed.

## Conformance basis


The baseline is Jobsworth main 560fa5531d3811a729c886aab216474a6fc1c8cc. The
governing documents are docs/terms-of-reference.md, goals G2 and G3,
docs/jobsworth-design.md revision 0.3 sections 2, 4 and 5, and accepted ADR
0001. Task 3.1.1 requires task 1.2.1. Task 3.1.2 owns persistent verified
caching and live, pinned and local-only mode orchestration. Task 3.2.1 owns
scope matching. This task validates the facts those later tasks will consume.

## Context and orientation


The baseline is a scaffold with no policy runtime. Task 1.2.1 introduces strict
consumer and ledger codecs. Its exact public interfaces must be inspected with
CodeGraph after its implementation is available. The relevant external boundary
is Git object access. Git metadata and TOML are untrusted data. Runtime command
execution follows docs/scripting-standards.md using Cuprum's executable
catalogue and an explicitly controlled environment.

The lead owns integration and publication. This plan is prepared in the leased
scratch evidence task marathon-5037. The final plan belongs at
`docs/execplans/roadmap-3.1.1.md` in an isolated worktree based on task 1.2.1.
No comparable implementation plan exists on the baseline. Budgets will be
confirmed after the predecessor's interfaces are surveyed.

## Constraints


Resolve a ref once to a full commit object ID. Read the index and each ledger
by that object ID. Do not execute repository hooks, configuration-defined
commands, submodules or repository code. Deny path traversal, absolute paths,
empty paths, duplicate document paths and non-regular blob objects. Validate
all referenced ledgers, namespace relationships, qualified IDs and group
references before returning any snapshot. Preserve raw document bytes and
digests alongside the commit and authority identity.

No vulnerability scanning, policy grants, policy lifetime ratification, live
policy changes, persistent cache, release publication or consumer migration
belongs to this task. Do not introduce hypothetical provider abstractions.
Domain validation remains pure and the Git adapter implements a domain-owned
port. Adapters do not call other adapters.

## Tolerances (exception triggers)


Count changes against the immediate task 1.2.1 predecessor. ExecPlan files are
excluded. Approved ceilings are 900 net code lines in source and tests, 120 net
configuration lines in manifests and lockfiles, and 220 net documentation
lines. Assign each file to exactly one category. Lockfile lines count as
configuration. Record `git diff --numstat BASE` and category totals before each
commit. The scaffold survey supports these budgets. Stop and report if any
ceiling or accepted trust boundary is exceeded.

## Risks


The predecessor schema may omit central ledger variants. Reconcile this before
implementation instead of adding permissive parsing. Git replacement refs and
ambient configuration can defeat object provenance, so isolate command
configuration and disable replacement objects. A large object can exceed memory
before post-capture size checks, so output must be bounded during collection.
Cuprum output facilities must be verified before selecting the subprocess
strategy. No successful test may claim a bound its adapter cannot enforce.

## Milestones


M1 commits the final reviewed plan as a checkpoint and establishes failing
validation tests for the index and snapshot transaction. M2 implements pure
index validation and atomic snapshot construction against injected Git object
reads. M3 supplies the bounded Git adapter and real disposable repository
integration tests. M4 updates developer and user documentation, runs sequential
full repository gates through the exclusive scrutineer, and records the
candidate and acceptance receipts for publication by the lead.

Each milestone ends with focused tests passing except the deliberately recorded
red stage. Before each milestone completes, check design conformance, accepted
interfaces and evidence links. Recovery is to retain the committed predecessor
and discard only task-owned uncommitted changes after preserving any unique
evidence. Never alter another agent's work.

## Verification plan


Invariant A says every document in a returned snapshot comes from the same
resolved commit. The lemma is that after resolution every object lookup accepts
only that commit ID. CmdMox verifies invocation shape. A real repository test
moves the branch after the index read and proves the ledger remains from the
old commit. A deliberately head-relative lookup must make that test fail.

Invariant B says publication is all-or-nothing. The pure constructor returns
one immutable snapshot only after every ledger validates. Parameterized tests
inject a missing last ledger, malformed last ledger, cross-document duplicate
qualified ID, foreign namespace and unknown group. Each case must return a
structured error and expose no usable snapshot. A valid multi-ledger witness
prevents vacuous rejection of all inputs.

Invariant C says index paths identify regular repository blobs within the
configured authority directory. Tests cover traversal, repeated separators,
absolute paths, symlinks, Git submodules, empty names, duplicate canonical
paths and size violations. Real repositories supply valid nested blobs and
rejected symlinks. No filesystem checkout is needed to read policy bytes.

Invariant D says group declarations are deterministic exact repository sets.
Property tests permute declaration and member ordering, compare normalized
results and reject empty, duplicate or invalid declarations as specified by the
shared schema. Scope references must resolve against the validated index.

Git's object-addressed retrieval, TOML decoding and SHA-256 implementations are
external axioms. Tests exercise repository-owned orchestration against actual
Git without attempting to prove Git internals. Digest verification establishes
byte identity and provenance rather than authentication of policy approval. No
formal proof tool is justified for this I/O-focused task.

The proposed BDD feature is tests/features/authority_snapshot.feature.

```gherkin
Feature: Coherent central authority
  Scenario: Authority branch moves during retrieval
    Given a valid index and two draft ledgers at a commit
    When the authority branch moves after the index is retrieved
    Then every returned document comes from the original commit

  Scenario: Last ledger is invalid
    Given an index referencing a valid ledger and an invalid ledger
    When the central authority is acquired
    Then no usable snapshot is published
    And a diagnostic identifies the invalid document
```

Run focused pytest examples in the red stage before production code and again
after each change. Acceptance then runs make check-fmt, make lint, make
typecheck, make test and make audit sequentially, plus make markdownlint and
make nixie for documentation. Capture all outputs under /tmp and retain
receipts in leased scratch. A current passing hosted candidate is required
before merge. Independent verification replays branch movement and partial
fetch witnesses through the public API.

## Progress


- [x] 2026-12-29 Read governing design and roadmap task.
- [x] 2026-12-29 Prepare plan for community review in leased scratch.
- [ ] Inspect task 1.2.1 interfaces and finalize budgets and paths.
- [ ] Commit reviewed plan in isolated task worktree.
- [ ] Record red tests, implement and validate pure transaction.
- [ ] Qualify Git adapter and independent negative controls.
- [ ] Complete local gates and hand candidate receipts to the lead.

## Surprises & discoveries


The design's central index example lacks a document_type field. Use the strict
schema selected by task 1.2.1 and document any necessary implementation detail
without silently changing the accepted contract.

## Decision log


2026-12-29 The lead assigned plan preparation only until task 1.2.1 exists. The
lead authorized implementation in jobsworth-authority-5037. Persistent caching
remains in task 3.1.2. All fixtures are disposable and no live authority access
is necessary for acceptance.

## Outcomes & retrospective


Planning is prepared and an isolated worktree was supplied by the lead.
Acceptance remains unverified. The next action is expert review and
reconciliation against the predecessor's strict schema.

Revision note, 2026-12-29. Initial planning draft records the atomic
acquisition contract, verification witnesses and predecessor dependency.
Implementation paths and final budgets remain to be confirmed after task 1.2.1
is available.

Revision note, 2026-12-29. Expert review requires the exact section 5 index,
canonical relative paths, Git object-type checks and bounds before capture. Use
a maximum 1 MiB per object, 8 MiB aggregate and 128 ledgers. Canonical group
membership is sorted unique exact canonical repository identities. The red
command is `uv run pytest -q tests/test_authority.py`.
