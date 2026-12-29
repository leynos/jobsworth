# Implement pure lifecycle and UTC evaluation (1.2.2)

Status is IN PROGRESS after integration onto schema implementation. Both policy
and verification reviewers challenged this draft and their findings were
incorporated. Predecessor implementation is
`3d1e4e4b3819c0b778aa44046c66cbac00c4085c`. Branch is intended to be
`roadmap-1.2.2`, based on `roadmap-1.2.1`. The tracked plan will be
`docs/execplans/roadmap-1.2.2.md`.

## Purpose and context

A caller supplies a structurally validated grant and one explicit aware
instant. The pure lifecycle evaluator returns its temporal eligibility and
stable reasons. A grant at its exact expiry instant is ineligible. This work
enables later exact occurrence evaluation without claiming that temporal
eligibility alone authorizes an occurrence.

The repository at `560fa553` is a scaffold. Task 1.2.1 is introducing the
strict schema and CLI in a parallel owned worktree. Its final domain types and
tests must be inspected through CodeGraph before this draft selects module
paths or an exact API. There is no comparable completed lifecycle ExecPlan
history available in the supplied context. The expected change is one pure
domain module, focused tests and guide updates. No worktree or production
changes have been made for this task.

## Conformance basis

The basis is roadmap task 1.2.2 in `docs/roadmap.md`, design section 4 in
`docs/jobsworth-design.md`, G1 and G3 in `docs/terms-of-reference.md`, and
accepted ADR 0001 in `docs/adrs/adr-0001-scanner-and-policy-boundary.md`. The
exact predecessor SHA and its schema revision must be recorded before
execution. G3 and design section 4 map to milestone M1 and tests of the exact
exclusive expiry boundary. G1 maps to preservation of identity and ownership
through the evaluator input rather than any invented grant.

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
Exercise each individual false conjunct. The predecessor parser currently
validates dictionaries without a shared grant type. Introduce a frozen
lifecycle input value containing state and three aware instants, validating UTC
representability on construction. This input establishes the temporal
representation invariant while the predecessor owns full policy validation.
Finalize the module path, structured result and deterministic reason ordering
after its schema is frozen. Naive or UTC-overflowing instants produce explicit
invalid-input diagnostics at the caller boundary. Schema parsing must reject
leap seconds and precision finer than microseconds to avoid normalization that
silently rounds expiry. Use a seeded local mutation changing `< expires_at` to
`<= expires_at` and require the exact expiry test to fail for its stated
assertion. Discard the mutation after capturing evidence. Finite tests and
property tests give sampled evidence, with the conjunction proof sketch
explaining the complete predicate. A standalone Rust model adds no material
benefit here. Verus is therefore deferred for this task.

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
    When its lifecycle is evaluated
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

## Surprises & discoveries

The predecessor schema is under active development. Exact API selection must
wait for that implementation to avoid duplicating its model.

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
