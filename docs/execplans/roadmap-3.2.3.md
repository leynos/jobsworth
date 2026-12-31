# Verify policy authority and lifecycle interactions (3.2.3)

M13 passed local and hosted checks at `8989145` on cache parent `b57c9f1`. The
subsequent parent `055e0cf` changes only tests and documentation. The local Git
interaction milestone is qualified. Remote authority and consumer qualification
remain open.

## Purpose and context

A maintainer can distinguish current authority policy, an explicit historical
pin and explicit local-only policy through reproducible integration receipts.
Task 3.2.3 belongs to roadmap step 3.2 under the deterministic central-policy
composition idea. Its success criterion requires documented status and
provenance for branch movement, expiry, outage and revocation.

The published predecessor contains typed admission, immutable Git acquisition,
cache modes, scope matching, composition and lifecycle APIs. This task adds six
test modules, a BDD feature and guide sections. It adds no production module or
dependency. At the initial survey there was no comparable completed interaction
plan. Revision notes retain prototypes and qualification evidence for their
actual source scope. Source modules begin with `tests/test_policy_interaction`.
Failure boundaries are in `tests/test_policy_evidence_failures.py`, and seeded
faults are in `tests/test_policy_probe_mutations.py`.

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
must never read source or cache. No lifetime ceiling is introduced. Expiry uses
fixed synthetic timestamps. Evaluate all grants at a single injected aware
instant. No filesystem or clock access enters domain logic. Tests establish
policy-stage eligibility only.

## Tolerances (exception triggers)

Compared with the integrated cache predecessor, allow 2,250 net code lines in
14 files, 180 net documentation lines in four files and zero configuration
lines. Count additions minus deletions with git diff --numstat PREDECESSOR.
Source, executable fixtures and tests count as code. Guides count as prose.
ExecPlans are excluded. The code allowance covers real Git fixtures, oracle
checks, BDD, contextual assertions, docstrings, lint and CodeScene repairs.
Complete the actual API/caller survey before checkpoint publication. Escalate
before exceeding any independent limit.

## Risks

Current APIs are frozen by the named comparison base. Later parent changes
require an explicit replay and renewed evidence. Remote transport remains
unqualified, so the suite describes local authoritative Git explicitly.
Public-stage integration tests preserve commit, qualified grant ID, document
digest and evaluation time across representation boundaries.

An inherited filesystem property has a 200 ms Hypothesis deadline. Shared-disk
latency caused two full-suite failures. The lead authorized private tmpfs test
data and six workers, preserving the deadline and every assertion. Record this
runner environment alongside receipts. Coverage instrumentation has a pytest
hook warning, so line coverage is reported independently of branch metrics.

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
only to their named qualified grant. Composition permutation invariance belongs
to the separate composition suite.

The Git object model, stdlib UTC arithmetic and private local filesystem are
external interface axioms. Test them through actual Git commits and cache
files. Build revision A containing two overlapping synthetic active grants,
then B removing exactly one. Live selects B. Pin A retains A with revocation
unobserved, without claiming detection of B. Explicit local-only supplies no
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
- [x] M2 public-stage tests and deny-local negative control recorded.
- [x] M3 local gates, coverage and CodeScene receipts recorded.
- [x] 2026-12-29. Structured incomplete results on `e712f4b` passed 405
  tests in `260e6c8`.
- [x] 2026-12-29. Typed predecessor `3e4ca38` merged in `cb6e745` with 449
  tests passing.
- [x] 2026-12-30. M6 observer and digest controls in `29829df` passed 462
  tests, including the selected-document and grant disposition checks.
- [x] 2026-12-30. M7 replayed one offline pin across expiry in `b571fdf`.
  Tree `24b10117d7413736923e84b71bc7be5e259aa7d9` passed 465 tests.
- [x] 2026-12-30. M8 integrated the application wiring and Git membership
  split from `5aeba5e`. The local receipt below covers the merged tree.
- [x] 2026-12-30. M9 integrated cache directory ownership and the revised
  composition checks without changing the seven interaction files.
- [x] 2026-12-30. M10 replayed all interaction witnesses against the revised
  policy runtime and cache envelope controls.
- [x] 2026-12-30. M11 replayed all 31 interaction cases against the typed
  composition and cache integration in `c35b4cd`.
- [x] 2026-12-30. M12 added three generated properties and repaired the Git
  failure controls. All 34 cases passed on the installed parent wheel.
- [x] 2026-12-30. M13 integrated acquisition events. Both runs passed 811
  tests. Hosted validation passed. Comparing the tested tree `d620c2e` with
  `8989145` shows only the seven receipt lines appended to this plan.
- [ ] Qualify the interactions with bounded direct HTTPS retrieval.

## Surprises & discoveries

The current trust-mode implementation uses an existing local authoritative Git
store. Remote fetching is a separate qualification gap. Composition returns
per-grant dispositions and does not itself evaluate lifecycle.

## Decision log

Use a policy-stage integration suite. Do not invent report or scanner evidence.
Keep audit-dependent roadmap claims pending. Exercise actual local Git and
cache adapters so mock-only success cannot stand for this boundary.

## Outcomes & retrospective

M11 merged `c35b4cd` into `1daeff6`. Reproduce the initial tree with
`git merge-tree --write-tree 1daeff6 c35b4cd`. The result was
`423c5137d7ce423b4b3500ce883a793c35c6edb9`. All 31 focused tests passed on that
tree. All seven interaction files match the first parent and production modules
match the second parent byte for byte. Only this plan changes after the merge.
Reuse the existing acquisition and disposition witnesses to test the typed
boundary without duplicating the predecessor's validation tests.

M10 integrated `ac83495` by ordinary merge. The verified bundle in leased
`e2e-draft/cache-m10` preserves both parents. All seven interaction files match
`0a8d8e0` and every production module matches `ac83495`. Each guide retains its
complete incoming content followed by the unchanged local interaction section.
The task still adds 1,116 code lines across seven files and 31 guide lines.

All code and documentation Make gates and staged CodeScene passed. The
two-worker suite passed 621 tests, including 31 interaction cases. SlipCover
replayed all 621 tests and measured 5,665 of 5,887 lines (96.23 percent)
including tests. Both runs used private tmpfs for temporary files. Branch
coverage remains unverified.

[Assessment 8210228314](https://github.com/leynos/jobsworth/pull/74#issuecomment-8210228314)
found no confirmed local implementation gap on M9 but could not compare the
tested tree. Local comparison of `9ebc1807e9fa14053c0c430e8f0cab5a0e4c8ae6`
against `0a8d8e0` found only this plan changed. For M10, run
`git merge-tree --write-tree 0a8d8e0 ac83495` to recreate the tested tree from
published parents. Compare that tree to the merge commit with
`git diff --name-only`. Only this plan should differ.

M9 preserves every production module from `e0df119` and every interaction test
and feature from `672699c` byte for byte. The verified recovery bundle in leased
`e2e-draft/cache-m9` holds both parents. Resolve the developer guide conflict
by retaining the complete incoming guide, including directory ownership, then
appending the exact interaction section. The user guide merged automatically
with the same ordering. The task adds 1,116 code lines across seven files and
31 guide lines.

All Make gates for code and documentation passed, including 602 tests with two
workers. The staged CodeScene check exited successfully. The first SlipCover
replay on shared storage exceeded the 200 ms deadline for
`test_refresh_converges` (1,006.87 ms and then 0.85 ms on the same input).
Direct the temporary environment variables and pytest base directory to private
tmpfs. With this correction both the isolated property and all 602 tests passed
under SlipCover. It measured 5,528 of 5,747 lines (96.19 percent) including
tests. No deadline or assertion changed. Branch coverage remains unverified.

The M8 merge preserves all seven interaction test and feature files from
`b571fdf` and the production modules from `5aeba5e` byte for byte. The
interaction suite imports `acquire_authority` from `authority_wiring` and
exercises the mode service without its former command re-export. The verified
recovery bundle in leased `e2e-draft/cache-m8` holds both parents. The ordinary
merge matched the predicted tree. The final receipt changes only this plan.

The M7 run passed 465 tests and covered 4,901 of 5,098 lines (96.14 percent).
The M8 run passed 465 tests, including all 31 interaction cases. SlipCover
replayed the full suite and measured 4,913 of 5,111 lines (96.13 percent)
including tests. Branch coverage remains unverified. Formatting, lint, type
checking, audit, documentation checks and staged CodeScene passed. No test
deadline or assertion changed.

Roadmap task 3.2.3 remains unchecked. The local Git and cache witnesses do not
establish remote authority transport, scanner integration or consumer parity.

## Historical receipts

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
uncommitted in the task branch. This run establishes API interoperability only.
Full candidate gates and actual stack replay remain pending.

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

Revision note, 2026-12-29. The lead authorized moving only ephemeral test data
to private mode-0700 /dev/shm/jobsworth-e2e-5037-tests after the two
shared-disk deadline failures. There was 62 GiB free. Fifty basic file cycles
measured a 4.281 ms median on /tmp and 0.183 ms on tmpfs. With six workers and
the same 200 ms deadline, all 379 tests pass in 29.49 seconds. Build artefacts
remain under the repository build directory. The receipt is
/tmp/test-jobsworth-3.2.3-tmpfs.out. Prior failures are retained. Audit also
passes. No tests, deadlines, baselines or required checks were weakened.

Revision note, 2026-12-29. The final documents-only base correction 9ef2731 was
integrated using explicit stash object e2734985cab042b240eaf474c2cd30c1e242086b
and a verified recovery bundle. Range-diff confirms unchanged checkpoint
replay. SHA-256 comparison of every tested Python file, configuration and
feature bytes before and after replay confirms exact equality. Code gate
receipts therefore retain their scope. Final documentation and
candidate-specific CodeScene evidence follow.

Revision note, 2026-12-29. Initial coverage passes 379 tests but reports
3818/3991 covered lines, or 95.67 percent, below the unchanged 96.04 floor. The
XML exposed missing real Git failure boundaries. Added tests cover invalid
metadata encoding, process errors and timeouts, non-commit or non-blob object
substitution, invalid blob requests, captured size mismatch and a malformed new
ledger despite warm cache. Two real Git cases bind central group removal and an
exact one-day-plus-microsecond lifetime limit to the selected commit. Four
seeded faults prove probes reject stale live commits, cached success during
outage, lost central denial and inclusive expiry. Every positive scenario
remains. No coverage filter, baseline or test threshold changes.

Revision note, 2026-12-29. The final candidate passes all deterministic code
gates with 395 tests. The full lint receipt explicitly includes both new
failure and seeded-fault modules. Raw DF12 invocation and results were
inspected. Coverage passes 395 tests in 9.24 seconds and reports 3989/4151
covered lines. Both before and after XML files are preserved in leased
e2e-draft evidence. Final files use the unchanged 96.04 percent floor. No
coverage filter, baseline or instrumentation setting changed. CodeScene must
now inspect all five task test modules and the staged candidate delta.

To repeat the qualified runner configuration, create a fresh temporary test
directory. `mktemp -d` creates it with private mode 0700. Keep build output in
the repository's existing build directory. Preserve the test logs before
retiring the generated test data.

```shell
test_tmp="$(mktemp -d /dev/shm/jobsworth-tests.XXXXXX)"
TMPDIR="$test_tmp" make test PYTEST_XDIST_WORKERS=6
uv venv --python 3.14 .venv/coverage
UV_PROJECT_ENVIRONMENT=.venv/coverage uv sync --locked --group dev
uv pip install --python .venv/coverage/bin/python slipcover==1.1.0
TMPDIR="$test_tmp" .venv/coverage/bin/python -m slipcover --branch --xml \
  --out /tmp/jobsworth-policy-e2e-coverage.xml -m pytest -v -n 6
```

Revision note, 2026-12-29. Final documentation gates pass. CodeScene 1.0.67
reports 10.00 on all five test modules and no staged delta issues. Raw output
was inspected, including the informational notice that an update is available.
Receipts are /tmp/*-jobsworth-3.2.3-final-docs-3.out,
/tmp/cs-jobsworth-3.2.3-final-3.out and
/tmp/cs-delta-jobsworth-3.2.3-final-3.out. Accounting against 9ef2731 is 934
net code lines across six files, zero configuration lines and 31 net
documentation lines across two files. This plan is excluded. All independent
limits hold. Every code file remains below 400 lines. Final milestone
publication uses the exact prior remote head as its lease and carries no CI
skip marker.

The published comparison base still uses select_authority and exception-based
expected failures. A pending parent review repair renames the command and
introduces structured incomplete results. That later parent requires explicit
replay and renewed evidence. This plateau adds no compatibility layer or waiver
for that future candidate.

Revision note, 2026-12-29. The lead authorized replay onto the published cache
repair e712f4b. Before rebase, the clean published head was preserved under
refs/recovery/e2e-5037-before-structured and a verified recovery bundle in
leased e2e-draft/cache-result-replay. No stash was needed. Both upstream and
task guide sections survive the append conflicts. Tests now call
acquire_authority and inspect incomplete results for warm-cache live outage,
uncached object outage and malformed policy. Known commit and document ordinal
are asserted without treating an incomplete result as usable policy. Lower
level Git process errors still raise at their public boundary. The stale-live
seeded fault now requires the structured incomplete assertion to fail. Final
gates and coverage must qualify this actual integrated candidate before push.

Revision note, 2026-12-29. Actual structured-result integration qualifies
against e712f4b with all 30 focused cases and all 405 full-suite tests passing.
The full sequential Make gates pass. Logs use
/tmp/*-jobsworth-3.2.3-structured.out. Raw lint output confirms DF12 includes
all five task modules, with no violations. CodeScene reports 10.00 for each
module and no staged delta issues. Raw output was inspected. Coverage is
4162/4317 lines, or 96.41 percent, above the unchanged 96.04 floor. The XML is
/tmp/jobsworth-policy-e2e-coverage-structured.xml. The pytest branch-hook
warning persists, so branch coverage remains unverified. Private tmpfs test
data, six workers and the unchanged Hypothesis deadline remain explicit runner
conditions. Accounting against e712f4b is 955 net code lines in six files, zero
configuration lines and 31 net documentation lines in two files. Every code
file remains below 400 lines. This plan is excluded from that accounting.

The published repair replaces the historical exception-based command contract.
There is no compatibility alias. Failed authority acquisition retains its mode,
known commit and stable diagnostic while exposing no usable snapshot. Actual
active-grant deletion, pin replay, exact expiry, named withdrawals and the four
seeded faults all remain qualified. No production policy or scanner was used.
The roadmap checkbox remains pending for remote transport and audit integration
outside this assigned local policy plateau. Final publication uses an exact
lease on the previously published PR head. Hosted review remains with the lead.

Revision note, 2026-12-29. The lead authorized an ordinary merge of published
cache head 3e4ca38, which incorporates the typed authority predecessor. Live
SSH lookup and fetch confirmed that exact remote head before integration. The
clean child head was preserved under refs/recovery/e2e-5037-before-typed-merge
with a verified recovery bundle in leased e2e-draft/typed-parent-merge. No
stash, force or history rewrite is used. The merge is conflict-free and
preserves both guide sections and existing child tests without changes. Full
sequential gates, coverage and exact CodeScene delta must qualify this combined
tree. Test inputs use a fresh private tmpfs directory with six workers and the
unchanged Hypothesis deadline. Prior qualification remains scoped to its exact
historical candidate.

Revision note, 2026-12-29. The combined typed-predecessor candidate passes all
30 focused cases and all 449 full-suite tests. All sequential Make gates pass.
Raw DF12 invocation includes the typed modules and all five child modules. Line
coverage is 4480/4652 lines, or 96.30 percent, above the unchanged 96.04 floor.
Branch coverage remains unverified because of the recorded pytest hook warning.
Logs use /tmp/*-jobsworth-3.2.3-typed-merge.out, and coverage XML is
/tmp/jobsworth-policy-e2e-coverage-typed-merge.xml. All five child modules
retain CodeScene 10.00. Raw staged delta reports a fixed complexity issue in
GitCommands.run, improving 9.68 to 10.00, with no new issue. The update notice
is informational. These raw results were inspected rather than inferred from
exit status.

No child test needed changing. Against the immediate predecessor, accounting
remains 955 net code lines in six files, zero configuration lines and 31 net
prose lines in two files. The ExecPlan is excluded. No file exceeds the code
size limit. The fresh private tmpfs test inputs use six workers and the same
Hypothesis deadline. Prior parent and child receipts remain intact, scoped to
their respective candidates. Final plan formatting, Markdown and Mermaid gates
precede the ordinary merge commit and push. No PR metadata is changed.

Revision note, 2026-12-30. Integrate the published cache boundary repair
eb7d9554aec1ea515e3d5c7b262871a75807b35a by ordinary merge. The verified
recovery bundle in leased e2e-draft/cache-m3 preserves the previous child
cb6e7451bf81f221c3c962051f18688f820de011. Both guides now contain the exact
parent followed by the unchanged child additions. The six child test files
remain unchanged. Recheck all gates with two workers, private memory-backed
test inputs and the existing deadlines. Keep earlier receipts historical.

The integrated repair passes 457 tests, including the 30 policy cases, with two
workers. All sequential Make gates passed. Both Pylint runs scored 10.00,
including DF12. The staged CodeScene delta reported no issues. SlipCover
measured 4,624 of 4,802 lines (96.29 percent). The pytest hook warning leaves
branch coverage unverified. Logs use /tmp/*-jobsworth-74-m3.out. The child
delta remains 955 code and feature lines and 31 non-plan prose lines. No
configuration changed. Hosted review and remote transport remain outstanding.

Revision note, 2026-12-30. Merge the reviewed parent
4ab282675413101f6aaf9d6311c13e7a526b41a1 and retain the original child guide
additions after the parent text. A verified bundle in leased e2e-draft/cache-m4
preserves the previous child. Review 8203009793 identified that identical index
bytes concealed mixed revisions. Capture expected index and ledger bytes from
the disposable repository at A and B independently of the acquisition API. Both
movement cases initially failed because the index was unchanged. Changing B's
local permission alongside the grant deletion makes both cases pass. Both
documents must differ, and both actual snapshots must match their expected
document maps. The broader per-scenario port trace remains outstanding under
the current line allowance.

The integrated candidate passes all 461 tests with two workers and private
memory-backed test inputs. Extracting the expected-document reader cleared the
initial complexity warning. All five child modules score 10.00. The staged
delta and sequential Make gates pass, including DF12. SlipCover measured 4,700
of 4,883 lines (96.25 percent), with branch instrumentation unverified. The
child contains 977 net code and feature lines and 31 non-plan prose lines.
Leased e2e-draft/cache-m4 holds the red and green controls and gate receipts.

Revision note, 2026-12-30. The owner approved 1,125 net code lines in seven
files. Reuse the public acquisition and decision helpers and real fixture
ports. Add one shared assertion boundary to trace ordered source and cache
calls, prove request provenance and compare each document digest against the
repository at its selected commit. Avoid duplicating mock setup or expected
event tables in every scenario. Preserve existing grant, instant and failure
checks. Verify a successful resolution precedes lookup and an outage cannot
touch the cache. Distinguish an unavailable source from a failed object read.

Revision note, 2026-12-30. Checkpoint 9aa455a retains the exact A and B
document controls. Integrate the new cache composition defaults by ordinary
merge. The shared observer wraps the real ports and verifies the requested
mode, authority, ref, index, commit, revocation warning and document digests.
It asserts ordered access and exact publication counts on cold and warm paths.
Local-only retains its independent zero-call witness. The first run showed a
stale-result mutation still patching the former direct call. Moving the
injection to the shared observer restored the same expected rejection. All four
original mutation tests pass. A separate disposable probe injected an extra
lookup before resolution and reversed the observed first two calls without
changing counts. Each intervention failed its intended assertion.

The integrated candidate passes all 461 tests with two workers. All sequential
Make gates passed, including DF12. The staged CodeScene delta is clear.
SlipCover measured 4,774 of 4,966 lines (96.13 percent), with branch coverage
unverified. The child uses 1,078 net code lines in seven files, 31 guide lines
in two files and zero configuration lines. Leased e2e-draft/cache-m5 holds the
probes, XML and gate receipts.

Revision note, 2026-12-30. Review 8203654173 found that a returned digest could
agree with incorrect bytes. At every successful selection, compare each
document and digest with a separate Git read of the fixture at the selected
commit. The observer uses the existing fixture catalogue outside the traced
ports. No additional cache calls occur. Compare exact composition and lifecycle
reason tuples for both grants before branch movement and after pinned replay.

The named transitions retain immutable fixture bytes and the original pin. The
generated domain checks below cover lifetime arithmetic, qualified withdrawal
and exact expiry without a Git fixture.

The ordinary merge matched the predicted tree before the test edits. A verified
bundle and logs are in leased e2e-draft/cache-m6. A disposable probe first
patched a duplicate import and missed the observed call. Targeting the observer
imported by the fixture caught altered bytes with a matching altered digest.
Two independent changes to the first grant's lifecycle disposition failed the
original and pinned assertions respectively without changing IDs. The first
full run passed 462 tests but measured 95.95 percent line coverage. Explicit
intermediate values and shorter assertion diagnostics preserved each predicate
and removed multiline failure-only expressions.

Tree `38ec6e5427b2d671a6457d8c787f517b0f1c5b32` passed the sequential Make
gates with two workers, staged CodeScene and all 462 tests. SlipCover passed
462 cases and measured 4,861 of 5,056 lines (96.14 percent). Its pytest hook
warning leaves branch coverage unverified. The seven code and feature files use
1,098 lines. Two guides use 31 lines. This final receipt changes only the plan.
Hosted checks remain separate.

Revision note, 2026-12-30. Review 8203654173 showed that parametrized expiry
cases receive separate fixture instances. Keep both cases and their
inclusive-expiry mutation. Also replay one real cached pin at both instants in
the same test. Require a cache hit, unchanged committed evidence, both grant
dispositions and zero calls on the supplied offline source. An injected stale
evaluation and a fresh resolution attempt each failed the new assertion. Reuse
the existing traced acquisition and decisions helpers. Import the public
acquisition entry point at its application wiring boundary. The ordinary merge
preserves the complete parent developer guide followed by the exact interaction
section. The verified bundle and fault probes live in leased e2e-draft/cache-m7.

The wiring change made the request and selection imports type-only. After
moving them into the type-checking block, all Make gates and staged CodeScene
passed. Tree `24b10117d7413736923e84b71bc7be5e259aa7d9` passed 465 tests with
two workers and all 465 again under SlipCover. It measured 4,901 of 5,098 lines
(96.14 percent). The pytest hook warning leaves branch coverage unverified.
Both additional faults failed their intended assertions. The seven code and
feature files use 1,116 lines. Guide changes remain 31 lines. This receipt
changes only the plan. Hosted checks remain separate.

Revision note, 2026-12-30. M8 retained the cache descriptor ownership repair
from M7. The 31 downstream cases passed after the command moved to the
application boundary. The merge receipt appears under Outcomes.

## Review reconciliation, 2026-12-30

M11 replayed all 31 interaction cases against the typed composition and cache
integration. Both full test runs passed 646 tests. The qualified tree
`64c9bb442311870e335d8a0f2d3cfe9b9f7bbfd2` passed the sequential Make gates,
staged CodeScene delta and SlipCover. SlipCover measured 5,805 of 6,031 lines
(96.25 percent). Its pytest hook warning leaves branch coverage unverified. The
archived evidence bundle is in the leased marathon evidence area under
`marathon-5037/74-m11`. Hosted checks passed on the published head. No scanner,
remote authority, or consumer qualification is established by these local
interaction tests. Keep the roadmap item unchecked pending those dependent
tasks.

## Generated domain witnesses on 30 December 2026

Keep all named interactions. The existing lifecycle properties generate
eligible instants and check expiry equality. They do not generate withdrawal
pairs or lifetime caps. In `tests/test_policy_interaction_properties.py` the
following tests examine the boundaries independently of acquisition.

- `test_exact_withdrawal_pair` generates admitted namespace and ID components
  and tests all four combinations of unchanged and suffix-extended values.
  Tuple equality predicts the sole withdrawal.
- `test_lifetime_ceiling_in_microseconds` varies an explicit cap from one to
  two million days. From the review time plus that cap, only a positive offset
  may exceed the cap. Test offsets of minus one, zero and one microsecond plus
  a generated offset strictly inside one day in either direction.
- `test_expiry_transition_without_authority` varies the UTC expiry and tests
  the same three adjacent instants plus a generated instant within a second.
  Review precedes every evaluation. Only a negative offset remains eligible.
  The pure evaluator receives immutable times and an instant, with no source or
  cache argument. The existing offline pin witness checks actual reads.

Each property passed 100 generated examples at seed 42. Focused Ruff and ty
checks passed. Five isolated mutations each failed the corresponding property.
They ignored namespace, ignored ID, excluded equality at the lifetime ceiling,
discarded the microsecond component or allowed equality at expiry.

Under the standing owner direction, double the 1,125-line and seven-file
ceilings to 2,250 lines and 14 files. The existing tests used 1,116 lines. A
separate pure module avoids adding Git and cache setup to generated cases.
Reuse the composition fixture, validated ledgers, public evaluators and
Hypothesis. Signed offsets avoid a second duration implementation. Against
`c35b4cd` the new module adds 65 lines, bringing the totals to 1,181 code and
feature lines across eight files, 31 guide lines and no configuration changes.

### Integrate the revised Git command boundary

The M16 cache wheel exposed two failures in the 31 cases from `ab52251`. The
timeout diagnostic is now `git-timeout`. The metadata mock no longer intercepts
object capture. Inject the typed execution port instead and write two bytes
after declaring one. Require the exact size failure and check that an
unsupported object kind never reaches the destination. All 31 cases then passed
using the same installed wheel. The leased `cache-m16` directory retains both
runs.

Merge `d7518d0` into `ab52251`, retaining the parent's full guide and the
child's freshness section. The revised failure fixture saves one line. The
resulting change uses 1,180 code and feature lines across eight files, 31 guide
lines and no configuration changes.

M12 tree `2745ed96d2f8d3a642e330a268f3747eeb120b0e` passed the sequential Make
gates, release build and staged CodeScene. The six-worker suite and
single-worker SlipCover run each passed 801 tests. SlipCover measured 6,248 of
6,499 tracked lines. The rewrite warning leaves branch coverage unverified.
Only plan formatting differs from the initial staged tree `d3e2d9a`. The
runtime, manifest and lockfile match `d7518d0`. All 34 interaction and property
tests passed against its installed wheel, including the two repaired failure
controls. These results cover local Git and disposable test policy.

## M13. Integrate the acquisition observer

Merge parent `b57c9f1` into `82081a9`. Both branches appended guidance to the
same paragraph. Preserve the parent monitoring section followed by the child
freshness section. Keep the 34 interaction and property tests unchanged. They
passed against the installed parent wheel before integration. Compare the
runtime tree and rerun the six-worker suite and coverage checks. Direct HTTPS
retrieval remains outside this local Git witness. If integration fails, restore
the child by reverting the merge relative to its first parent.

Tree `d620c2e14a66b64030629ff185a3b106790dc5f9` built a wheel identical to the
M18 parent wheel. Both runs passed 811 tests and SlipCover measured 6,364 of
6,615 tracked lines with the existing rewrite warning. The first runner dropped
several Make target names. Only the six-worker test, coverage and staged
CodeScene results were usable. Formatting changed this plan alone. Explicit
invocations of the remaining gates then passed.
