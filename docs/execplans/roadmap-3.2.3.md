# Verify policy authority and lifecycle interactions (3.2.3)

Status IN PROGRESS for local qualification under standing authorization. Branch
roadmap-3.2.3 currently builds on published cache fb8c4c3. The final base will
include its documents-only correction 9ef2731 before publication.

## Purpose and context

A maintainer can distinguish current authority policy, an explicit historical
pin and explicit local-only policy through reproducible integration receipts.
Task 3.2.3 belongs to roadmap step 3.2 under the deterministic central-policy
composition idea. Its success criterion requires documented status and
provenance for branch movement, expiry, outage and revocation. The current
predecessors are being implemented in separate worktrees. Final module paths,
constructors and commands will be frozen when those commits are published. No
runtime code exists in this task yet. No comparable completed interaction plan
is available. The survey expects a reusable disposable Git fixture, integration
scenarios and developer/user guidance.

## Conformance basis

Use ToR G1-G4, design revision 0.3 sections 4-5 and accepted ADR 0001 at main
560fa553. Task 3.2.3 depends on 3.1.2 and 3.2.2. Earlier scanning and audit
integration remain incomplete and this test suite cannot discharge them.

## Constraints

Use disposable local authoritative Git repositories and synthetic grants only.
Preserve complete original policy bytes and exact commits. Never modify real
central policy or create consumer grants. Do not execute scanners. Live mode
must resolve authority on each selection and fail on an outage despite a warm
cache. Pinned mode explicitly reports unchecked revocation. Local-only mode
must never read source or cache. No lifetime ceiling is introduced; expiry uses
fixed synthetic timestamps. Evaluate all grants at a single injected aware
instant. No filesystem or clock access enters domain logic. Tests establish
policy-stage eligibility only.

## Tolerances (exception triggers)

Compared with the frozen 3.2.2 implementation, allow 1,000 net code lines in
seven files, 180 net documentation lines in four files and zero configuration
lines. Count additions minus deletions with git diff --numstat PREDECESSOR.
Source, executable fixtures and tests count as code. Guides count as prose.
ExecPlans are excluded. The code allowance covers real Git fixtures, oracle
checks, BDD, contextual assertions, docstrings, lint and CodeScene repairs.
Complete the actual API/caller survey before checkpoint publication. Escalate
before exceeding any independent limit.

## Risks

The cache and composition APIs are moving. Final integration must freeze and
inspect them through CodeGraph. Remote transport remains unqualified, so the
suite describes local authoritative Git explicitly. Representation adapters
could obscure identity or skip temporal checks. Public-stage integration tests
must preserve commit, qualified grant ID, document digest and evaluation time.
Coverage instrumentation has a documented pytest hook warning. Record line
coverage separately without claiming branch proof.

## Milestones

M1 commits the challenged plan after documentation gates and pushes a
checkpoint. M2 adds failing interaction tests before production changes, then
uses predecessor APIs to satisfy the public policy-stage scenarios. Prefer
integration tests over new orchestration where the existing API suffices.
Record any small bridge's responsibility and reuse policy in developer docs. M3
freezes the predecessor, replays this task alone, runs the full sequential
gates and publishes a milestone with exact acceptance receipts. Roll back by a
corrective commit. Preserve recovery bundles before any replay.

## Verification plan

Invariant I1 binds every selected ledger to one commit. I2 requires a live
outage to yield no policy result even with warm cache. I3 makes historical
revocation risk visible under a pin. I4 requires exact expiry to invalidate
temporal eligibility independently of cache age. I5 makes withdrawals apply
only to their named qualified grant. Composition order cannot change results.

The Git object model, stdlib UTC arithmetic and private local filesystem are
external interface axioms. Test them through actual Git commits and cache
files. Build revision A containing two overlapping synthetic active grants,
then B removing exactly one. Live selects B; pin A retains A with revocation
unobserved, without claiming detection of B; explicit local-only supplies no
central snapshot and continues evaluating explicit local grants. A branch
movement after resolving A but before reading its documents must retain A
throughout. The next live selection observes B. Warm the cache then separately
inject a ref-resolution outage and an object read outage on a new uncached
commit. Both live requests fail without falling back. Assert resolution was
attempted before cache access. Pin A replays its cached snapshot. A local-only
request must make zero source or cache calls while an explicit local grant
remains available to composition. Evaluate one microsecond before and exactly
at expiry with the same report-free policy inputs. Withdraw one exact
namespace-qualified central grant locally and prove the overlapping survivor
remains visible. Mutate only the namespace or ID to prove other grants remain
unaffected. Central deletion at B and local withdrawal are distinct scenarios.
Every scenario asserts mode, requested authority and index, selected commit or
explicit absence, document digests, cache/source access observations,
evaluation instant, revocation warning and individual qualified-grant
dispositions. These assertions describe observed policy-stage facts, beyond an
aggregate pass status.

Tests can fail for a stale-live fallback, a hidden pin warning, an inclusive
expiry comparator or a withdrawal that deletes all overlapping grants. Seed one
representative fault or inject a contradictory source and record failure for
the intended assertion. Named witnesses establish that valid policy and
eligible grants actually reach each tested stage. Use fixed times and real Git
revisions to avoid nondeterministic outputs. No unbounded proof is claimed.

Proposed tests/features/policy_interactions.feature contains these scenarios.

```gherkin
Feature: Explain policy freshness and expiry
  Scenario: Warm cache cannot hide a live outage
    Given a valid authority snapshot cached from a disposable repository
    When that authoritative repository is unavailable in live mode
    Then policy selection fails without a local-only fallback
    And explicit local-only evaluation retains its supplied local policy
  Scenario: A pin makes historical revocation risk explicit
    Given a cached grant removed by a later authority commit
    When policy selection uses the original explicit commit
    Then the original grant and unchecked revocation remain visible
  Scenario: Expiry remains exact with cached policy
    Given an active synthetic grant in a verified snapshot
    When evaluation reaches its exact expiry instant
    Then temporal eligibility fails independently of authority selection
```

Run focused pytest red tests and capture the expected missing behaviour or
contradictory assertion before implementation. Then rerun focused tests and
make fmt, make check-fmt, make lint, make typecheck, make test, make audit,
make markdownlint and make nixie sequentially through a scrutineer. Capture
logs under /tmp. All required gates must exit zero. Run CodeScene on changed
sources and the exact candidate delta. Reuse valid exact predecessor receipts.

## Progress

- [x] 2026-12-29 task scope and predecessor APIs surveyed at planning level.
- [x] Expert challenges incorporated.
- [x] M1 checkpoint 8f4d438 pushed and remote verified.
- [ ] M2 focused red/green and negative controls recorded.
- [ ] M3 integrated gates, receipts and milestone publication.

## Surprises & discoveries

The current trust-mode implementation uses an existing local authoritative Git
store. Remote fetching is a separate qualification gap. Composition returns
per-grant dispositions and does not itself evaluate lifecycle.

## Decision log

Use a policy-stage integration suite. Do not invent report or scanner evidence.
Keep audit-dependent roadmap claims pending. Exercise actual local Git and
cache adapters so mock-only success cannot stand for this boundary.

## Outcomes & retrospective

Planning is underway. No implementation evidence or completion claim exists.

Revision note, 2026-12-29. Initial draft sets the integration boundary and
non-vacuous freshness, expiry and revocation witnesses. Exact APIs and frozen
predecessor remain to be reconciled before implementation.

Revision note, 2026-12-29. Both expert challenges clarify local-only local
policy retention, resolve-A/read-A branch movement, separate outage stages,
exact withdrawal identities and enumerated provenance. Pins expose unobserved
revocation risk and do not claim remote knowledge. No lifetime ceiling is
adopted. The remaining work is unchanged.

Revision note, 2026-12-29. Created the isolated task worktree at the
composition checkpoint. Existing trust-mode API is AuthorityRequest and
select_authority returning mode, snapshot and revocation_unchecked. Snapshot
contains immutable commit and documents with original bytes and digests.
Composition API is compose_policy over typed Ledger inputs. The typed decoder
route remains moving in task 1.2.1, so final survey and integrated acceptance
remain pending. No new dependency or configuration is anticipated.

Revision note, 2026-12-29. The lead authorized the one-word predecessor
spelling correction needed by the shared gate. Drop that correction on replay
when the predecessor already contains it. No functional scope changes.

Revision note, 2026-12-29. All four checkpoint documentation gates pass. Logs
use /tmp/*-jobsworth-roadmap-3.2.3-plan-3.out. The checkpoint has no runtime
changes. Public typed decoding is decode_document in toml_adapter, returning
Configuration or Ledger after admission.

Revision note, 2026-12-29. The focused red run fails with missing
jobsworth.authority_modes on the checkpoint-only predecessor, captured in
/tmp/test-jobsworth-3.2.3-red.out. Draft tests now exercise actual Git commits,
cache replay, decoded ledgers, composition and lifecycle APIs. Explicit
local-only retains local policy with zero central port calls. Before any green
claim, integrate the published predecessor and rerun these tests.

Revision note, 2026-12-29. Lifecycle handoff supplies faithful hosted coverage
replay using a fresh project environment with SlipCover 1.1.0, CPython 3.14 and
the locked development dependencies. Run its branch/XML pytest invocation
without extra include or exclude patterns. Compare the XML line rate against
the unchanged 96.04 percent floor. Preserve the known pytest branch-hook
warning and leave branch coverage unverified. Run this only on the fully
integrated candidate through the exclusive scrutineer.

Revision note, 2026-12-29. Focused lint passes for all three new Python test
modules, and focused CodeScene 1.0.67 reports 10.00 on each. An initial
support-file path typo in the CodeScene command was retried with the actual
path. Logs are /tmp/cs-jobsworth-3.2.3-focused.out and the focused lint logs.
The full integrated suite remains pending. Public decoder and authority import
locations are moving, so provisional path replay is diagnostic only.

Revision note, 2026-12-29. A disposable detached worktree at PR 67 head 80a9d54
overlays owner-authorized read-only module copies with recorded SHA-256
digests. The authority owner authorized its isolated import migration to
toml_adapter. All 12 focused tests pass after fixture corrections for moved Git
catalogue imports, empty local-only selectors, explicit synthetic index limits,
runtime BDD annotations and expanded digest placeholders. This is provisional
interface evidence, not a published stack qualification. Log is
/tmp/test-jobsworth-3.2.3-isolated-4.out. A source-derived deny-local negative
control is being added with the composition owner's public guardrails adapter.

Revision note, 2026-12-29. A thirteenth integration case proves actual index
permission reaches composition. With the old unconditional permission, the
selected deny-local control failed its expected local_disabled assertion in
/tmp/test-jobsworth-3.2.3-local-guardrail-negative.out. The composition owner
added snapshot_guardrails to the central index adapter. Consuming that public
conversion makes all 13 focused tests pass in the isolated overlay, logged at
/tmp/test-jobsworth-3.2.3-isolated-5.out. Central overlapping grants remain
available while the local grant is disabled. Local-only mode derives explicit
local permission from its mode and makes zero central port calls. No authority
or lifetime defaults are adopted. Final qualification still requires the actual
published stack with this bridge integrated.

Revision note, 2026-12-29. Final owner-certified overlay passes all 13 focused
tests in 9.91 seconds with source-derived guardrails. Focused formatting and
lint also pass. The canonical test log is
/tmp/test-jobsworth-3.2.3-isolated-final.out. Exact source/configuration
copies, digests and logs are retained in leased evidence
e2e-draft/final-overlay. After verifying no process had its working directory
there, the disposable worktree was removed under the lead's explicit cleanup
authority. Original worker files were never changed. Own corrected tests remain
uncommitted in the task branch. This run establishes API interoperability only;
full candidate gates and actual stack replay remain pending.

Revision note, 2026-12-29. Provisional replay now uses the real composition
implementation ad7ce68 and the cache branch's rebased checkpoint 31329ca.
Before replay, all own dirty work was preserved as explicit stash object
d17db444ab6e55bca4756d15c438bf5d53e4b4db and a verified recovery bundle. Only
that exact stash was applied. Range-diff shows the plan replay retained its
content while dropping the predecessor spelling correction already upstream.
Concurrent append conflicts in both guides retain both complete sections. Five
cache modules are temporary read-only copies recorded by digest in
e2e-draft/cache-provisional.json. Remove these temporary untracked copies
before integrating the eventual published cache implementation. The task
imports snapshot_guardrails from its public policy_authority adapter.

Revision note, 2026-12-29. Locked environment synchronization and all 13
focused interaction tests pass on the rebased real composition stack with the
five digest-recorded cache modules. No import bootstrap or simulated schema is
used. The focused run took 5.95 seconds and is recorded at
/tmp/test-jobsworth-3.2.3-rebased-cache-provisional.out. This remains
provisional until the cache implementation is committed and replayed as actual
ancestry.

Revision note, 2026-12-29. Actual integration now targets the published cache
implementation fb8c4c36a50eec040980dc01d4e38c4a2f296af5, above composition
5c663b5. All five provisional runtime copies were verified against their
recorded digests and removed before replay. Own changes were saved in explicit
stash object 325f570b3982dc58f69a1ba364b1cc9909c25ac2 with a verified recovery
bundle. Only that object was applied. Range-diff confirms unchanged plan
replay. Guide append conflicts preserve both upstream and task sections.
Literal Stash base table rows already present upstream were removed as
mechanical conflict residue. Full gates now apply to the real candidate.

Revision note, 2026-12-29. Full lint exposed Vulture on an assigned mock
attribute and the duplication detector on an import block and repeated scenario
setup. The standard Mock constructor now configures the failing blob read.
Qualified Cuprum imports distinguish the fixture boundary. Shared
active_fixture and retained_pin helpers remove repeated setup and immutable pin
assertions while retaining every scenario-specific assertion. No lint threshold
or suppression changed. Full gates repeat on the corrected source.
