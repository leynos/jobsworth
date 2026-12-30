# Implement pure lifecycle and UTC evaluation (1.2.2)

The reviewed candidate was `9803a8cc5c6099907716b12c69eaf9527b413de5` on
`main`, after #64 landed. It retains the lifecycle implementation from the
earlier integration based on `4b575e2d00d12b717b69f41fdc0d910f32e00f93`. The
integration tree qualified locally before the merge from main. Hosted checks
passed for the current candidate. The reviewer found no lifecycle defect.

The earlier independent review covered merge tree
`14544996f4625ce4e201c372fc1979761b8229f7`, with first parent
`b677e20521a0b343f60509d6d581e74f2b7ce43b` and typed-schema parent
`5ef975c65f9c09cbc5b9509ed471c6b10990ba00`. This plan is
`docs/execplans/roadmap-1.2.2.md`.

## Purpose and context

A caller supplies a structurally validated grant and one explicit aware
instant. The pure lifecycle evaluator returns its temporal eligibility and
stable reasons. A grant at its exact expiry instant is ineligible. This work
enables later exact occurrence evaluation without claiming that temporal
eligibility alone authorizes an occurrence.

The implemented pure domain module is `jobsworth/lifecycle.py`. It exposes
immutable `LifecycleTimes`, immutable `LifecycleResult` and
`evaluate_lifecycle`. Unit boundaries, Gregorian integer-oracle properties, and
BDD scenarios live in `tests/test_lifecycle.py`,
`tests/test_lifecycle_properties.py`, `tests/test_lifecycle_behaviour.py` and
`tests/features/policy_lifecycle.feature`. The current integration passed 382
tests. SlipCover measured 1,980 of 2,054 lines (96.40 percent). Branch coverage
remains unverified. The frozen predecessor provides the real typed schema
through `jobsworth.toml_adapter.decode_document` and `check_documents`, with
immutable models in `jobsworth.policy`. Grants retain validated timestamp
strings. The lifecycle operation takes explicit aware datetimes. Later audit
orchestration owns conversion and exact matching.

The scaffold at `560fa553` was the historical starting point. The initial
planning and replay notes below record that history. They do not describe the
current implementation state. No previous lifecycle ExecPlan budget history was
available when the initial limits were set. The implementation uses 468 net
code lines in five files, zero configuration lines and 22 net documentation
lines in three files, with the ExecPlan excluded.

## Conformance basis

The basis is roadmap task 1.2.2 in `docs/roadmap.md`, design section 4 in
`docs/jobsworth-design.md`, G1 and G3 in `docs/terms-of-reference.md`, and
accepted ADR 0001 in `docs/adrs/adr-0001-scanner-and-policy-boundary.md`. The
earlier local qualification used `4b575e2d00d12b717b69f41fdc0d910f32e00f93`.
The assessed main base is `1eee26a6c8a45578b5ce1c01a09b4be85c7b5816`. G3 and
design section 4 map to milestone M1 and tests of the exact exclusive expiry
boundary. G1 requires the caller to retain the original validated grant,
including its identity and owner, alongside the lifecycle result.
`LifecycleTimes` carries only state and timestamps. The evaluator checks
temporal eligibility. The caller must separately verify identity, ownership and
scope before authorizing an occurrence.

## Constraints

Only active grants satisfying `created_at <= reviewed_at <= now < expires_at`
can be temporally eligible. Draft, withdrawn, expired and unsupported states
are ineligible. All instants are aware and normalized to UTC without rounding.
The caller supplies now once. The domain performs no clock or filesystem I/O.
No scanner execution, occurrence matching, policy composition or actual grant
creation belongs to this task. No lifetime ceilings are adopted. Schema
validation remains in task 1.2.1. ADRs are unchanged.

## Tolerances (exception triggers)

Compared with the frozen predecessor, allow up to 600 net lines across six code
files, 140 net documentation lines across three documentation files, and zero
configuration changes. ExecPlan files are excluded. Code includes production
and tests. Documentation includes guides and roadmap prose. Count with
`git diff --numstat PREDECESSOR` and classify each whole file by purpose. The
estimate allows a pure function, finite boundary tests, generated properties
and behavioural acceptance. Re-survey affected callers and actual predecessor
types before execution. Any required API or budget change outside these bounds
goes to the lead for resolution before implementation.

## Risks

Schema types may change before predecessor publication. Freeze the SHA and
review those types before coding. Temporal eligibility could be mistaken for
complete authorization. Document the return contract explicitly and use a name
that describes lifecycle eligibility. Offset conversion at datetime extrema can
fail. Cover supported extrema and return a clear invalid-input outcome for
instants which cannot normalize. Leap seconds and submicrosecond precision
require the predecessor schema contract to define admission.

## Verification plan

Invariant I1 is deterministic output for identical grant and instant. I2 is
that eligibility implies active state and all four ordered inequalities. I3 is
equivalence under UTC offset representations of the same instant. I4 is
exclusive expiry with no rounding. Lemma L1 is direct conjunction elimination
from the implemented predicate to I2. Lemma L2 is preservation of ordering by
datetime UTC conversion for admitted representable instants. Python aware
datetime arithmetic and the validated schema are external axioms. They are
exercised at the public evaluator boundary.

Use named parametrized pytest cases for draft, withdrawn, expired, unknown
state, created after review, review after now, exact expiry and the microsecond
immediately before expiry. Include equal created/reviewed/now as an admissible
witness. Use Hypothesis to generate representable UTC instants and offsets and
compare against an independent integer UTC timeline oracle. Convert calendar
components and offsets into integer microseconds for the oracle without reusing
the production datetime comparison pathway. Generate separate eligible and
ineligible classes without rejection filters. Record witness counts for each
class and include distinct nonzero offsets representing identical instants.
Exercise each individual false conjunct. The predecessor exposes typed policy
models through `jobsworth.toml_adapter`. Its grants retain validated timestamp
strings. `LifecycleTimes` separately validates three aware, UTC-representable
datetime values and stored state. `LifecycleResult` retains stable reasons.
This input establishes the temporal representation invariant while the
predecessor owns full policy validation. Naive or UTC-overflowing instants
produce explicit invalid-input diagnostics at the caller boundary. Schema
parsing must reject leap seconds and precision finer than microseconds to avoid
normalization that silently rounds expiry. Use a seeded local mutation changing
`< expires_at` to `<= expires_at` and require the exact expiry test to fail for
its stated assertion. Discard the mutation after capturing evidence. Finite
tests and property tests give sampled evidence, with the conjunction proof
sketch explaining the complete predicate. A standalone Rust model adds no
material benefit here. Verus is therefore deferred for this task.

## Milestone M1

Freeze the predecessor and inspect its model and related tests with CodeGraph.
Complete this plan with exact module and test names before code changes. Commit
the reviewed plan checkpoint and push it under the repository workflow. Add and
run the smallest failing test before implementing the evaluator. Record the
expected red failure. Implement the pure evaluator using an immutable lifecycle
input, then rerun the focused test and wider boundary and property cases.
Update the developer and user guidance for lifecycle semantics.

The suggested BDD feature is `tests/features/policy_lifecycle.feature`. Its
specification is as follows, adapted to the predecessor's fixtures.

```gherkin
Feature: Evaluate grant lifecycle at one explicit instant
  Scenario: Exact expiry ends temporal eligibility
    Given a valid active grant whose review precedes its expiry
    When its lifecycle is evaluated exactly at expiry
    Then the grant is temporally ineligible with an expiry reason

  Scenario: Draft grants remain ineligible before expiry
    Given a valid draft grant whose review precedes its expiry
    When its lifecycle is evaluated between review and expiry
    Then the grant is temporally ineligible with a draft reason
```

A scrutineer exclusively runs sequential repository gates with tee logs. Run
`make fmt`, `make check-fmt`, `make lint`, `make typecheck`, `make test`,
`make audit`, `make markdownlint` and `make nixie` in order. Any forbidden
scanner gate is reported to the lead for handling. The lead owns publication
and hosted acceptance. A local pass alone does not complete delivery.
Acceptance requires focused red/green receipts, independent oracle and mutation
evidence, green permitted repository gates, and expert review for the frozen
candidate. The conformance check verifies I1-I4 and that no match or policy
limit semantics were added. Recovery reverts the task commit on its isolated
branch while preserving predecessor evidence. Remaining gaps are occurrence
matching and central composition, assigned to later roadmap tasks.

## Progress

- [x] 2026-12-29 Read task and design lifecycle requirements.
- [x] 2026-12-29 Prepare draft in the leased marathon evidence area.
- [x] 2026-12-29 Freeze repaired predecessor 149c2f2 and API mapping.
- [x] 2026-12-29 Obtain expert review and commit plan d96ff94.
- [x] 2026-12-29 Execute local M1 and record acceptance receipts.
- [x] 2026-12-30 Integrate schema 4b575e2 and verify both guides and all tests.

## Surprises & discoveries

The predecessor schema was under active development at the initial checkpoint.
Freezing each integration identified the exact API without duplicating its
model.

## Decision log

2026-12-29 Keep lifecycle eligibility pure and separate from complete grant
matching. This follows the dependency boundary between tasks 1.2.2 and 2.1.3.
The lead has assigned an explicit wait for worktree creation while the
predecessor boundary becomes available. This is a coordination boundary, not a
new owner approval gate.

## Outcomes & retrospective

The local lifecycle implementation is complete. It preserves the pure domain
boundary and exact expiry contract, with all failing conditions retained. The
assessment identified weaknesses in the first verification strategy rather than
an implementation defect. The repaired oracle now independently computes
calendar and offset arithmetic, and supported extrema have positive witnesses.
Hosted review and merge remain with the lead after the published repair.

Revision note, 2026-12-29. Expert review adds classified witness counts,
nonzero offset witnesses, explicit input admission and stable diagnostics. The
independent oracle now uses an integer timeline. Initial draft captures
lifecycle obligations and negative controls. Exact API and predecessor evidence
remain to be filled before implementation.

Revision note, 2026-12-29. Lead authorized isolated execution. Implement
`jobsworth/lifecycle.py` with immutable `LifecycleTimes`, `LifecycleResult` and
`evaluate_lifecycle`, exercised by `tests/test_lifecycle.py` and
`tests/test_lifecycle_properties.py`. Final integration awaits schema SHA.

Revision note, 2026-12-29. Plan checkpoint d96ff94 was pushed after check-fmt,
markdownlint and nixie passed. Red evidence is
`/tmp/jobsworth-lifecycle-red.log` (missing lifecycle module). Green evidence is
`/tmp/jobsworth-lifecycle-green-final.log`. The single comparator mutation was
rejected by the exact-expiry assertion in
`/tmp/jobsworth-lifecycle-mutation.log`, and production code was restored. The
first generated oracle run produced only ineligible examples, so an explicit
eligible offset witness and separately generated eligible class were retained
to establish non-vacuity. Final integration and full gates await the schema
implementation predecessor.

Revision note, 2026-12-29. Immutable lifecycle implementation now passes
independent focused Ruff and all 22 tests, including two BDD scenarios and
three properties. Focused `ty` passed before the final documentation-only
fixes. Logs are `/tmp/lint-jobsworth-roadmap-1.2.2-focus-3.out` and
`/tmp/test-jobsworth-roadmap-1.2.2-focus-3.out`. Expert implementation review
found no temporal defect and requested mixed-offset equivalence coverage, which
is now exercised. Only the plan checkpoint is committed. Full gates,
implementation commit and hosted acceptance await predecessor integration.

Revision note, 2026-12-29. Integrated predecessor 3d1e4e4. Recovery bundle,
patch and stash capture are in the leased marathon evidence area. Range-diff
shows plan checkpoint d96ff94 replayed unchanged as 294a476. Guide conflicts
were concurrent append-only sections, resolved by retaining both policy
admission and lifecycle sections. No production code conflicted. Full gates now
target the combined candidate.

Revision note, 2026-12-29. Integrated formatting and full lint passed in
`/tmp/check-fmt-jobsworth-1.2.2-integrated-5.out` and
`/tmp/lint-jobsworth-1.2.2-integrated-5.out`. The full lint exposed argument
limits, required assertion messages and duplicated BDD setup. These were
repaired by preserving case tuples and assertions, adding failure messages, and
sharing parsed state/reason steps. No scenario or assertion was removed. Final
publication is held for the predecessor's hosted-coverage repair under the
lead's instruction. Its next SHA must be recorded before remaining gates.

Revision note, 2026-12-29. Integrated the published test-only coverage repair
149c2f2. The second range-diff confirms unchanged checkpoint replay. Runtime
predecessor files are unchanged. Final acceptance now includes combined line
coverage against the hosted 96.04 percent floor as well as repository gates.

Revision note, 2026-12-29. Final candidate passes check-fmt, lint, typecheck,
all 110 tests and audit. Logs use `/tmp/*-jobsworth-1.2.2-final.out`. Guide
heading spacing from the append-conflict resolution was repaired after Markdown
lint identified the two missing blank lines. Roadmap task 1.2.2 now records
local acceptance alongside task 1.2.1. Final documentation gates, CodeScene
delta, line coverage and publication receipts remain pending.

Revision note, 2026-12-29. Local M1 is validated on predecessor 149c2f2. All
required local gates passed, with 110 passing tests. CodeScene 1.0.67 reports
no delta issues against the predecessor and the focused lifecycle module has
health 10.00. SlipCover 1.1.0 on CPython 3.14.7 reports line coverage of
1060/1093 (96.98 percent), above the hosted 96.04 percent floor. The lifecycle
module has 100 percent line coverage. SlipCover warns that its pytest 9.2
bytecode hook is incompatible, so branch metrics are unverified. The complete
run is `/tmp/coverage-jobsworth-1.2.2-final.out` and the XML is
`/tmp/jobsworth-lifecycle-coverage.xml`. Final source counts are 357 net code
lines across five files, zero configuration lines, and 22 net documentation
lines across three files, excluding this plan, within all category limits. The
local candidate satisfies the lifecycle scope and architecture contract.
Publication and hosted review remain the lead's lifecycle responsibility.

Revision note, 2026-12-29. Assessment 8176002187 found two valid omissions in
verification rather than a runtime defect. The fixed-epoch ordering property
did not meet the promised independent calendar-and-offset oracle, and
successful representable datetime extrema were untested. Replace that property
with Gregorian integer arithmetic over varied years, months, days, times and
fixed offsets, with no datetime normalization in the oracle. Known 2000, 2100
and 2400 century-boundary differences challenge its leap rules. Add successful
evaluation at UTC extrema and offset extrema that remain representable, plus
eligible one-microsecond intervals at each end. Existing overflow,
exact-expiry, state, ordering and mixed-offset tests remain. This test-only
repair has no production-code Red stage. The assessment's identified missing
witnesses establish the prior gap. New oracle and extrema receipts, full gates
and updated source counts are pending.

Revision note, 2026-12-29. Assessment repair passes the complete sequential
local gates with 119 tests. Independent review found no mathematical or
input-domain flaw in the Gregorian oracle. The explicit eligible leap-day
witness crosses a month boundary with UTC, +02:00, +03:00 and -05:00 inputs.
Hypothesis reports 100 accepted calendar cases, including three eligible and 97
ineligible cases, with six internal invalid draws and no test failures. The
constructive eligible and mixed-offset properties each passed 100 cases with
zero invalid draws. Counts are in
`/tmp/property-stats-jobsworth-1.2.2-counts.out`. Clean-environment
`cs delta --staged` identifies roadmap-1.2.2 at 349d895 and reports no issues
for this repair. An earlier delta receipt naming another branch was discarded.
SlipCover reports 1109/1146 covered lines (96.77 percent), above the 96.04
percent floor. Branch metrics remain unverified due to the previously
documented pytest hook warning. Repair coverage XML is
`/tmp/jobsworth-lifecycle-coverage-repair.xml`. Final source budget accounting
is 441 net code lines in five files, zero configuration lines and 22 net
documentation lines in three files, with this plan excluded. All limits hold.

Revision note, 2026-12-29. Rebased the exact child series from the recorded
149c2f2 boundary onto typed-schema predecessor 4748fd7. The verified recovery
bundle and old series, patch and range-diff are in the leased marathon sidecar.
Only concurrent guide append contexts conflicted. Retained all new schema
documentation and lifecycle sections with correct heading spacing. The plan and
verification repair replay unchanged. Lifecycle production and test files are
byte-identical to dc4fba1. The real schema boundary is now
`jobsworth.toml_adapter.decode_document` and `check_documents`, returning
immutable policy models. `Grant` keeps validated timestamp strings. The
lifecycle value continues to take explicit datetime inputs, so no adapter or
replacement schema model was introduced during restacking. This supersedes the
draft-era dictionary-parser orientation. Full qualification is renewed for this
new base before the explicit-lease push.

Revision note, 2026-12-29. The single 4748fd7 qualification passed all gates,
167 tests, clear CodeScene delta and 96.90 percent line coverage. Publication
was held for the parent's hosted offline-wheel cache repair. Replayed the same
child series onto that repair e43c241 with unchanged patches. A shared
stash-reference race briefly applied another task's stash in this isolated
worktree. Archived those accidental copies, restored only those paths to HEAD,
then applied the lifecycle stash by its immutable object ID. Other worktrees
and shared stashes were preserved. All future stash recovery uses object IDs.
Lifecycle production and test files remain byte-identical to dc4fba1. Full
qualification on e43c241 precedes immediate lease publication.

Revision note, 2026-12-29. Candidate 74a3e71 on e43c241 passed all sequential
local gates with 167 tests. CodeScene reports no delta issues against e43c241.
SlipCover line coverage is 1496/1544 (96.89 percent), above the 96.04 percent
floor. Branch instrumentation retains the documented pytest incompatibility
limitation. Logs are `/tmp/*-jobsworth-1.2.2-e43.out`; coverage XML is
`/tmp/jobsworth-lifecycle-coverage-e43.xml`. No lifecycle source or test
changed during qualification. Immediate explicit-lease publication follows the
final plan-receipt documentation checks. Source and documentation budget
accounting remains unchanged from the prior repair.

Revision note, 2026-12-29. Assessment 8186099302 correctly identified stale
current status and initial context. Those sections now describe completed local
M1 work, its frozen typed-schema base and the remaining hosted work.
Independent read-only expert review used finalized context pack `pk_qrjwizqr`,
revision 7, on exact base e43c241 and head 561f5c3, with plan blob
`14dda05394d5c7d8cbdcef2c4c9da9751fd17a20`. The reviewer independently verified
implementation blob `98f8daff74a56301a8a300f32c0074537eb302d2`, oracle blob
`27296f28cd9e4187de9ff2950db500d27d27dfcd` and boundary-test blob
`3223749cd675d42850fed29256819331fff61431`. No runtime or mathematical defect
was found. The initial whole-local-M1 verdict was not clear solely because this
plan's status and context were stale. This documentation repair addresses those
findings; independent confirmation is recorded separately below.

All nine local e43 logs were read and their SHA-256 digests verified against
the retained receipt manifest `frozen-561-local-logs.json` in the leased
marathon evidence area. Its SHA-256 is
`90075ede3fc715c37d74115ec995c0a3a20476afe9b07afb34d34d40079181c0`. The
coverage XML digest is
`152fe17c7b282cdca57d26f2d4f4f99fdbde7fb1f23a3c830a66c6eece8dc7d1`. Logs
establish local gate success, 167 tests and 1496/1544 covered lines. Local
actionlint disables ShellCheck integration; hosted CI provides that check.
Branch instrumentation remains unverified. These receipts establish local
evidence only. They do not claim a machine-checked proof or hosted merge
acceptance. The context-pack server cannot resolve sibling-worktree source
refs. The pack therefore exports exact Git blobs and resolves the design ref,
and the reviewer verified the exported blob IDs against the frozen Git tree.
Publication of this staged documentation repair is held for the lead's schema
decision. No runtime or test files changed.

Independent confirmation, 2026-12-29. The separate read-only Wyvern expert
reviewer returned **clear for local M1 acceptance** for base
`e43c24159dd918882cb89b57fa463d73ea37bfd7`, frozen source head
`561f5c3c6b129fcb9a26c7de7e437b542830c6b8` and revised working-plan blob
`c26ae44aade14ffb4f997c28f18cff7910192c7f`, using finalized context pack
`pk_qrjwizqr` revision 7. The expert independently verified the source blobs,
all nine log hashes and the XML hash, found the lifecycle and its verification
sound, and found no remaining local M1 gap. The reviewed documentation closes
the stale status/context findings. This appended confirmation records that
verdict without changing the reviewed contract or code. Hosted acceptance and
merge readiness remain outside this receipt and pending with the lead.

Revision note, 2026-12-29. Assessment 8186418089 identified a valid remaining
plan omission. The mixed calendar class included ineligible examples but did
not provide the separately constructed ineligible generator promised above.
Added five generated classes isolating draft, withdrawn, reversed creation /
review ordering, future review and exact expiry. Each directly constructs valid
aware inputs using integer offsets and positive gaps, without `filter` or
`assume`. Every class checks its sole reason, ineligibility and repeated-input
determinism. Existing eligible, calendar, mixed-offset, boundary and BDD tests
remain. Corrected the verification section's draft-era dictionary-parser
wording to the current typed predecessor API. Full qualification, witness
counts and a fresh frozen expert receipt precede publication.

The obligation audit maps I1 to repeated-input assertions in every constructive
ineligible class and the pure four-condition evaluator. I2 and L1 use the
independent Gregorian oracle, named false-conjunct truth table and constructive
eligible/ineligible classes. I3 and L2 use mixed-offset full-result equality,
the cross-month leap-day witness and both valid and overflowing extrema. I4
uses exact-expiry, one-microsecond-before and isolated-expiry witnesses plus
the previously rejected comparator mutation, whose production predicate is
unchanged. Invalid state and naive timestamps have rejection tests. The BDD
text above now matches the executable feature exactly. Every mandatory living
section and every M1 scope exclusion has been reconciled. No scanner, complete
occurrence matching, central policy or lifetime ceilings were introduced.

Revision note, 2026-12-29. Final qualification passes all seven Make gates, 172
tests and clear CodeScene staged analysis. Each constructive ineligible class
(draft, withdrawn, reversed creation/review, future review, expiry) produced
100 passing examples with zero invalid draws, totalling 500 direct ineligible
witnesses. The constructive eligible and mixed-offset classes each passed 100
examples with zero invalid draws. The mixed calendar class passed 100 examples,
observed both outcomes, and retains explicit eligible witnesses. Counts are in
`/tmp/property-stats-jobsworth-1.2.2-ineligible.out`. Line coverage is
1516/1566 (96.81 percent), above the 96.04 percent floor. Branch
instrumentation retains its documented limitation. All new receipts are
retained with SHA-256 digests in `ineligible-local-logs.json` in the leased
marathon evidence area. That manifest's SHA-256 is
`d8fabfd21694ae002917e3069d42b534d26cafa25ca4fa0feb49ae8ff5c1ddc1`.

Fresh independent expert review returned **clear for full local M1 acceptance**
on base `e43c24159dd918882cb89b57fa463d73ea37bfd7`, parent head
`1202f4079479d80b08cd481b6ad7e8ba6a24a34e`, proposed immutable tree
`887feca1489b94973b2b96b69956fe9151049d1e` and reviewed plan blob
`0e98bff10dd758cf049971f63f6e961fa1d9f164`, through context pack `pk_z2o46c4u`
revision 4. The expert verified the exact staged tree and source blobs, all
gate and witness-count receipts, every I1-I4 and L1-L2 obligation, individual
falsifiers, oracle, extrema and overflow witnesses, deterministic replay, BDD
synchronization and scope exclusions. No local M1 omission remains. This
receipt applies to the new property-test blob
`645cb4dc708cd95eb884c0fccf848cb8081df7b3`; runtime code remains unchanged.
Final receipt and count updates change plan metadata only. Hosted acceptance
remains separate. Final accounting is 468 net code lines across five files,
zero configuration lines and 22 net documentation lines across three files,
with the plan excluded. All category limits hold.

Revision note, 2026-12-29. Integrated parent schema 62c74b2 by a normal merge
into the existing child, preserving all prior ancestry for descendants. Only
the two guides conflicted. Retained all parent guide paragraphs and both full
child lifecycle sections, with schema paragraphs before lifecycle headings. New
parent descriptions supersede their older inherited policy descriptions. No
stash operation was used and no unrelated stash-applied files remain. Recovery
bundle of f8ae9b1 was verified before merging. Lifecycle runtime and tests are
unchanged. Renewed qualification uses six pytest workers and tmpfs temporary
test data, including DF12 linting and default-scope line coverage. Fresh frozen
review and all local receipts precede the merge commit and ordinary gated push.

Revision note, 2026-12-29. Normal-merge qualification retained exact staged
tree b48ad4b before and after the full run. All seven Make gates passed,
including DF12 linting. Tests passed 194 cases with six workers and temporary
data in tmpfs. Default-scope coverage also used six workers and reports
1663/1728 covered lines (96.24 percent), above the 96.04 percent floor.
CodeScene staged analysis reports no issues. The branch-instrumentation and
local ShellCheck limitations remain explicit. Ten raw log/XML receipts and a
SHA-256 manifest are retained under `lifecycle-receipts/merge-62c` in the
leased marathon evidence area. Manifest SHA-256 is
`c77422a834efc092db712396d7fd0dc8e2b2a9f5539f0a763e5006a2355a57ef`.

Fresh independent expert review through context pack `pk_ajanleiy`, revision 4,
returned **clear for full local M1 acceptance** on exact merge tree
`b48ad4b2c0b8663e27a91d7dcaa2923f5071a637` and reviewed plan blob
`8c67225d687451bbc12c4d633176e7572434c6e8`. The expert verified the frozen
source and typed-policy integration, full guide preservation, unchanged tree
through qualification, all gate receipts and coverage. Prior constructive
ineligible evidence remains applicable because the lifecycle and its tests are
unchanged: each of the five strata has 100 passing examples and zero invalid
draws. No local M1 gap remains. Hosted acceptance remains separate. These final
plan-receipt updates change no source or tests. The merge commit retains both
parents and all descendant ancestry, and will be published by an ordinary
fast-forward push after narrow documentation gates pass.

Revision note, 2026-12-29. A live check initially found 601e175 as the latest
parent. Its user-guide conflict was resolved and preserved in the leased
sidecar, then the uncommitted preview was aborted with the lead's approval
while the schema owner completed a small Go-name repair. A new live check
confirmed published 5ef975c as the latest parent. It is now integrated once by
ordinary merge into b677e20, preserving ancestry. All parent guide paragraphs
and both full child lifecycle sections are retained. The existing verified
b677e20 recovery bundle remains valid. No stash operation was used. Lifecycle
source and tests are unchanged. Fresh frozen review and full six-worker tmpfs
qualification precede the ordinary gated merge push.

Revision note, 2026-12-29. Latest-parent normal-merge qualification retained
exact staged tree 14544996 before and after the full run. All seven Make gates
passed, including raw DF12 linting. Tests passed 204 cases with six workers and
tmpfs test data. Default-scope coverage also used six workers and reports
1695/1760 covered lines (96.31 percent), above the 96.04 percent floor.
CodeScene staged analysis reports no issues. The branch-instrumentation and
local ShellCheck limitations remain explicit. Ten raw log/XML receipts and a
SHA-256 manifest are retained under `lifecycle-receipts/merge-5ef` in the
leased marathon evidence area. Manifest SHA-256 is
`407aea42f8a39e295d8fc5920e44a55fea657e1ea6f33caf0ace2abf8d11a5ed`.

Fresh independent expert review through context pack `pk_uvgi6twn`, revision 4,
returned **clear for full local M1 acceptance** on exact merge tree
`14544996f4625ce4e201c372fc1979761b8229f7`, reviewed plan blob
`2ad32b44282143e4edd3a0acd3d0ec3a1f862229`, first parent b677e20 and schema
parent 5ef975c. Exact source blobs were checked against the unchanged source
exports in `pk_ajanleiy`, revision 4. The expert verified all lifecycle
obligations, typed-policy integration, full guide preservation, unchanged tree
through qualification, all gate receipts and coverage. Prior constructive
ineligible evidence remains applicable because the lifecycle and its tests are
unchanged: each of the five strata has 100 passing examples and zero invalid
draws. No local M1 gap remains. Hosted acceptance remains separate. These final
plan-receipt updates change no source or tests. The merge commit retains both
parents and all descendant ancestry. Accounting remains 468 net code lines
across five files, zero configuration lines and 22 net documentation lines
across three files, with the ExecPlan excluded.

Revision note, 2026-12-30. The ordinary merge of schema parent b68673c into
5471312 retained all nine lifecycle paths. Only the users' guide conflicted. It
preserves the exact parent followed by the unchanged lifecycle section. The
recovery bundle passed verification. Tree
`5b0630e44c3ab028542a7fbd8bb42cb61b96a3ca` passed the eight Make gates,
including DF12 and 246 tests with two workers and private memory-backed test
inputs. The separate SlipCover run passed the same 246 tests and measured 1,767
of 1,838 lines (96.14 percent). Branch coverage remains unverified. The exact
parent CodeScene delta was clear. The leased evidence directory
`lifecycle-receipts/merge-b68673c` contains the logs, XML and checksum
manifest. This receipt changes only the plan. Hosted checks remain separate.

## Schema integration at 38e2a73

The ordinary merge applied only the schema plan and two policy test files. All
nine lifecycle paths initially matched the first parent byte for byte. Both
parent recovery references were bundled and verified. Git merge-tree predicted
tree `2121050c9db0cf681c480cd714ef7bcd555eb662`. The staged tree matched it
before and after the eight sequential Make gates. This receipt subsequently
changes only the lifecycle plan.

The test run passed 278 cases with two workers and private memory-backed test
inputs. Both Pylint passes scored 10.00. Staged CodeScene was clear. The
separate SlipCover 1.1.0 run passed all 278 cases, measuring 1,840 of 1,906
lines (96.54 percent) across 21 measured files. Only the virtual environment
was excluded with `--omit '.venv/*'`. Branch instrumentation remains
unverified. The leased evidence directory `lifecycle-receipts/merge-ab5ce93`
retains the bundle, tree prediction, index entries, logs, XML and checksum
manifest. Accounting remains 468 code lines, zero configuration lines and 22
guide lines.

## Verification of the preceding integration

Independent review of `38e2a73e657c58722290e5ffa23d7c22bec9adde` returned a
conditional pass pending clarification of G1 and the distinction between the
predicted and committed trees. The review covered tree
`a0ff9bb9dc0b8d90db10ac29e8709cbccefb97bd` and plan blob
`8e55ecc292755f4d4c716bb121a0d23840333b7d`. Replaying the merge of its two
parents reproduced the predicted tree `2121050c`. Only the plan changed between
that prediction and the committed tree. The prediction therefore identifies the
tested implementation before the receipt update.

All 20 entries in the original checksum manifest and the recovery bundle
verified. Both test logs record 278 passing cases. SlipCover measured 1,840 of
1,906 lines. Branch coverage remains unverified. The
[hosted run](https://github.com/leynos/jobsworth/actions/runs/52663112528) and
the
[assessment](https://github.com/leynos/jobsworth/pull/65#issuecomment-8207525878)
cover that earlier head. Historical receipts remain unchanged.

## Schema integration on 409123a

The ordinary merge reproduced the predicted tree
`237a9e41ea36f8e958aa0d6f0ad0f746bcefccdb`. Clarifying G1 and recording the
previous review changed only this plan. The eight sequential Make gates passed
on the resulting implementation. Formatting the plan produced tree
`31518eb69846dac345243ce26aa0b28eaddfb015`. The current receipt again changes
only this plan. All five lifecycle source and test paths still match 38e2a73
byte for byte.

One worker with private memory-backed test inputs passed 278 cases. A separate
SlipCover run passed the same 278 tests and measured 1,843 of 1,909 lines
(96.54 percent). Branch coverage remains unverified. The staged CodeScene check
was clear. The leased evidence directory `lifecycle-receipts/refresh-38e`
records the recovery bundle, predicted and qualified trees, gate logs and
coverage XML. Record the independent verdict against the exact final tree and
plan blob there before publication. This avoids changing the plan after review.

## Schema integration on 31e3cd3

The ordinary merge of 31e3cd3 into fad4c04 reproduced the predicted tree
`841315d8a66824e498d8d47db5f3ef5db293732e`. All five lifecycle source and test
paths matched the first parent byte for byte. The full recovery bundle passed
verification. All eight sequential Make gates passed, including DF12 and 290
tests with one worker and private memory-backed test inputs. SlipCover
independently passed 290 tests and measured 1,865 of 1,932 lines (96.53
percent). Branch coverage remains unverified. The CodeScene delta against the
exact schema parent was clear. This receipt changes only the plan. The leased
evidence directory `lifecycle-receipts/refresh-fad` retains the verification
records and final independent review. Hosted acceptance remains separate.

## Documentation review of 64d0d8b

The
[assessment](https://github.com/leynos/jobsworth/pull/65#issuecomment-8209690776)
identified stale integration details and guide wording. The status at d3444d9
matched that integration receipt. The guide distinguishes structural validation
from the implemented lifecycle evaluator.

All 24 entries of the `refresh-fad` checksum manifest verified. The raw test
and SlipCover logs each record 290 passes. Coverage XML records 1,865 of 1,932
lines. The independent review identifies tree
`160b56a13ff459c4320e945b2282e18c3a35d83b` and plan blob
`d7200845f6c6889c62e13aa2b4b8059ad29a6df3`. Both match 64d0d8b. Replaying the
merge reproduced the predicted tree with only this plan differing from the
committed tree. The
[hosted test run](https://github.com/leynos/jobsworth/actions/runs/52675105263/job/163015420428)
covers that same commit. This documentation repair reuses the unchanged
implementation evidence. Generated examples provide sampled evidence.

## Schema integration on 4b575e2

The ordinary merge presented the predicted developer guide conflict. Keep the
schema parent's field validator and codec text and append the unchanged
lifecycle section. The user guide merged cleanly, preserving adoption advice
and the distinction between structural validation and lifecycle evaluation. A
verified recovery bundle retains both parents. The leased evidence directory is
`lifecycle-receipts/merge-4b575e2`.

All five lifecycle source and test paths match the first parent byte for byte.
Tree `74b6630655e796969e2421ce806aa89f4e4a809a` passed the eight sequential
Make gates and staged CodeScene. The one-worker suite and serial instrumented
replay each passed 382 tests. SlipCover reported 1,980 of 2,054 lines (96.40
percent). Its pytest branch hook remained unavailable. Only this plan changed
after that run. The comparison with 4b575e2 retains 468 code and feature lines,
22 net guide and roadmap lines and zero configuration changes.

## Review reconciliation, 2026-12-30

The assessment of head `9803a8cc5c6099907716b12c69eaf9527b413de5` confirmed
that this tree changes only the inherited 1.2.1 plan after the earlier
lifecycle qualification. It records that distinction above. The reviewer
verified 382 hosted tests on the current head. Local expert-review and gate
receipts for the tested tree `74b6630655e796969e2421ce806aa89f4e4a809a` were
unavailable to the hosted reviewer, who could not confirm them independently.
Branch coverage also remains unverified because the hosted SlipCover hook did
not activate. The generated properties are sampled evidence. Temporal
eligibility still requires a caller to check identity, owner and scope before
authorization.

The lead independently rechecked both manifests in the leased
`lifecycle-receipts/merge-4b575e2` directory. The final manifest has SHA-256
`66b22f335bddc2be1e279d2f163a811c7070cdd50359f8c99af42a5742acafb3`. Both local
runs passed 382 tests. The independent review approved tree
`8aed66186f940416c09d387883e5962e1d86bc3c`. Only this plan differs from the
tested tree. Only the inherited 1.2.1 plan changed between that review and the
integration at 9803a8c.
