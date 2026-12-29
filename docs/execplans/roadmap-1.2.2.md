# Implement pure lifecycle and UTC evaluation (1.2.2)

Status is APPROVED for execution under owner standing authority. Both policy
and verification reviewers challenged this draft and their findings were
incorporated. Predecessor checkpoint is `6670b8e`. Branch is intended to be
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
    Given a valid draft grant evaluated between review and expiry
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
- [ ] Freeze predecessor and complete exact API and command mapping.
- [x] 2026-12-29 Obtain expert review and commit plan d96ff94.
- [ ] Execute M1 and publish acceptance receipts.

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

Draft only. No runtime, tests, configuration or tracked documentation changed.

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
found no temporal defect and requested mixed-offset equivalence coverage,
which is now exercised. Only the plan checkpoint is committed. Full gates,
implementation commit and hosted acceptance await predecessor integration.
