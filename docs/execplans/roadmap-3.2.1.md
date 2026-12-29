# Match exact policy scopes (3.2.1)

Status IN PROGRESS under owner execution authorization. Branch `roadmap-3.2.1`
will stack directly on task 3.1.1.

## Purpose and context

Callers can determine whether global, repository or centrally defined group
scope includes an exact repository, target root and profile. Scope matching is
necessary for later acceptance. Missing context produces an unknown result.
This plateau supplies pure scope logic while task 2.1.3 integration remains
pending. The roadmap checkbox stays unchecked.

The scaffold has no matching implementation. CodeGraph scope search identifies
schema helpers in another worktree, which validate structural fields. This
module consumes immutable domain values and never decodes TOML.

## Conformance basis

Design revision 0.3 sections 4 and 5, ToR G2 and G4, ADR 0001, and roadmap
3.2.1 govern this work. Predecessor interfaces will be reconciled before final
integration. Scope selectors use exact strings and OR within each dimension,
with AND between repository, target and profile dimensions.

## Constraints

No I/O, scanners, occurrence decisions, lifetime ceilings or real grants.
Unknown group or context facts cannot match. A known mismatch dominates an
unknown dimension because conjunction cannot succeed. All reasons remain
visible. Preserve concurrent work and keep each code file below 400 lines.

## Tolerances (exception triggers)

Compare against the integrated predecessor using git diff --numstat. Allow 600
net code lines in six files, zero configuration lines and 100 net prose lines
in two documentation files. ExecPlans are excluded. Code includes tests. No
comparable completed scope plan exists. The survey expects one pure module,
unit and property tests, and a behavioural feature with steps. Limits include
lint documentation. Escalate before exceeding a limit or altering ADRs.

## Risks

Authority interfaces are evolving. Keep group facts immutable and reconcile the
snapshot conversion with the authority owner. Exact strings depend on upstream
canonical identity validation, which remains an explicit precondition.

## Milestones

M1 commits the reviewed plan after Markdown gates and pushes a checkpoint. M2
records a missing-module red test, implements pure matching and tests, updates
developer guidance, integrates the predecessor, and passes all gates. Recovery
uses corrective commits and preserved replay evidence before rebase.

## Verification plan

Invariant I1 says each matched dimension is established by known exact facts.
I2 says reordering selectors or group members cannot change the result. I3 says
missing evidence cannot alone produce matched. The implementation uses
three-valued conjunction. A false dimension makes the conjunction false, all
true makes it true, otherwise it is unknown. This truth table is the proof
sketch and is checked exhaustively. Canonical strings and coherent group facts
from validated authority are axioms. Named tests cover every scope and missing
fact. Generated selector permutations compare against an independent set
membership oracle with positive and negative witnesses. Changing a selected
repository, root or profile must turn a positive result into mismatch.

Proposed tests/features/policy_scope.feature has the following scenario.

```gherkin
Feature: Match policy scope
  Scenario: An unrelated repository is excluded
    Given a repository scoped grant
    When an unrelated repository is evaluated
    Then its scope does not match
```

The exclusive scrutineer runs make fmt, make check-fmt, make lint, make
typecheck, make test, make audit, make markdownlint and make nixie
sequentially, capturing logs under /tmp. CodeScene focused and delta must be
clear. Focused red evidence must fail because the module is missing, then pass
after implementation. No machine checked proof is claimed.

## Progress

- [x] 2026-12-29 surveyed requirements and isolated branch.
- [ ] M1 reviewed plan checkpoint.
- [ ] M2 implementation and full qualification.

## Surprises & discoveries

Task 2.1.3 is unavailable. The plateau explicitly retains that integration gap.

## Decision log

The owner authorized independent implementation before predecessor reviews. Use
a tri-state result to distinguish missing facts from excluded scope.

## Outcomes & retrospective

Pending implementation and predecessor integration.

Revision note, 2026-12-29. Both reviewers requested explicit missing-context
and truth-table semantics. Every evaluation requires known canonical
repository, target and profile context, including global scope. Omitted
optional selectors impose no further constraint. Empty explicit selectors are
invalid upstream. Missing central group definitions are unknown, while
malformed definitions are invalid upstream. Reasons follow repository, target,
profile order. Tests exhaust all 27 conjunction triples, plus positive
witnesses for each scope and mismatch mixed with missing facts. The red test
failed with ModuleNotFoundError as expected. Plan-only gates passed.

Revision note, 2026-12-29. Plan checkpoint 42041fc is pushed and tracking
matches. The first test failed with ModuleNotFoundError, then passed with the
pure matcher. The schema owner supplied frozen jobsworth.policy.Scope, which
this module will reuse after integration. Temporary test namespace values will
be replaced before qualification. Composition consumes ScopeResult with status
and reasons. Group OR semantics allow a known positive membership to establish
the repository dimension even if another selected group is absent.

Revision note, 2026-12-29. Forty-one focused tests pass, including the complete
27-row conjunction table and the behavioural unrelated-repository scenario.
Scoped lint passes and all three Python files have CodeScene health 10.00.
Added explicit all-unknown global context and known-group-alternative witnesses
for the review boundary. Predecessor integration, immutable Scope fixtures,
full gates, replay and publication remain pending. The roadmap stays unchecked.


Revision note, 2026-12-29. The lead changed the immediate predecessor to
3.1.1 while cache work is on hold. Preserve the plan checkpoint and replay
only this branch's changes on the compatible authority implementation.
Qualification waits for the integrated schema Scope contract. Existing
focused receipts remain scoped to the prepared draft.
