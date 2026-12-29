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
- [x] M1 reviewed plan checkpoint.
- [x] M2 pure implementation and local qualification.
- [ ] Task 2.1.3 occurrence integration and hosted review.

## Surprises & discoveries

Task 2.1.3 is unavailable. The plateau explicitly retains that integration gap.

## Decision log

The owner authorized independent implementation before predecessor reviews. Use
a tri-state result to distinguish missing facts from excluded scope.

## Outcomes & retrospective

The pure scope plateau is implemented on authority 06898db. Full local gates
pass with 197 tests. Task 2.1.3 occurrence integration remains pending, so the
roadmap stays unchecked.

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

Revision note, 2026-12-29. The lead changed the immediate predecessor to 3.1.1
while cache work is on hold. Preserve the plan checkpoint and replay only this
branch's changes on the compatible authority implementation. Qualification
waits for the integrated schema Scope contract. Existing focused receipts
remain scoped to the prepared draft.

Revision note, 2026-12-29. Integrated published authority 06898db. Recovery
bundle verified and checkpoint replay range-diff is identical. The concurrent
developer-guide append conflict retained both complete sections. This published
predecessor has no concrete Scope value yet. A read-only structural Protocol
accepts validated selectors, and frozen test values are reconstructed from
complete ledgers admitted by the actual predecessor codec. The repaired schema
Scope will satisfy this interface without another concrete domain model. Full
qualification now targets this integrated candidate.

Revision note, 2026-12-29. Integrated typing and 196 repository tests passed.
Full lint exposed fixture fields invisible to Vulture. A real-codec bridge
contract now asserts preservation of target/profile selectors and rejects
one-selector mutations. The final candidate requires the complete sequential
suite again. Earlier later-gate receipts are retained only for their actual
candidate because a runner command continued after lint failure.

Revision note, 2026-12-29. Final source qualification passed 197 tests and all
Make gates. CodeScene found a complex fixture-construction function. Its
selector shape now uses an explicit allowed-field set and common filtering,
removing repeated scope-kind branches. Requalification covers the changed
helper. A prior unstaged delta receipt named the wrong comparison, so it is
excluded; acceptance requires the staged candidate from this worktree.

Revision note, 2026-12-29. Integrated7 passes every named Make gate with 197
tests. CodeScene focused scores all four changed Python files 10.00 and staged
delta reports no issues. Logs use /tmp/*jobsworth-scopes-integrated-7.out.
Source counts are 446 Python lines and five feature lines in five code files,
zero configuration lines and ten guide lines, excluding this plan, within 600
code and 100 prose limits. Temporal and occurrence matching remain caller
responsibilities. The partial task boundary is deliberate and disclosed.

Revision note, 2026-12-29. Faithful project-environment SlipCover measured
1751/1832 lines (95.58 percent), below the 96.04 floor. The branch hook reports
its known pytest incompatibility, so branch metrics are unverified. Missing
local authority and invalid codec-bridge tests now exercise actual gaps.
Verbose multiline assertions were shortened while preserving every predicate
and failure message, reducing instrumentation artefacts in test source. No
coverage settings or inherited modules changed. Requalify before commit.

Revision note, 2026-12-29. The repaired candidate passes 199 tests and every
named Make gate. CodeScene focused remains 10.00 on all four Python files and
the staged delta is clear. Coverage XML reports 1762/1827 covered lines (96.44
percent), above the unchanged 96.04 floor. The earlier 95.58 receipt is
retained as the negative measurement. Branch metrics remain unverified because
SlipCover reports the pytest hook warning. Logs and XML use
/tmp/jobsworth-scopes-coverage-integrated-9. Final code uses 451 lines in five
files, zero configuration lines and ten guide lines. The pure plateau is ready
for publication above 06898db; full task integration remains pending 2.1.3.

Revision note, 2026-12-29. Provisionally replayed on local authority f549735
which includes the repaired typed schema. Recovery bundle is verified and
range-diff preserves both scope commits, apart from retaining the predecessor
Cuprum guide paragraph beside the scope paragraph. Tests now consume the actual
Scope returned by toml_adapter.decode_document. No pending authority adapter
changes were copied. Full qualification and publication wait for the real
parent commit. Focused checks are provisional only.

Revision note, 2026-12-29. Replayed onto published authority dcc847f. Both
scope commits retain identical range-diff identity. Recovery bundle and patch
are preserved, and pending typed fixture edits were restored using the exact
stash object recorded in scopes-real-replay/stash-oid. No other worktree stash
was consumed. The real candidate now enters full gates and coverage.

Revision note, 2026-12-29. Real typed scope qualification on dcc847f passes all
seven deterministic gates with 261 tests. DF12 plugin execution is recorded in
/tmp/lint-jobsworth-scopes-dcc847f-3.out. Actual decoded Ledger.scope values
satisfy the read-only protocol. CodeScene focused scores all four files 10.00
and staged delta is clear. Coverage XML reports 2294/2378 lines, or 96.47
percent, above the unchanged 96.04 floor. Branch metrics retain the known
pytest hook limitation. Typed bridge failure injection tests reject invalid
policy and wrong decoder output. Code uses 446 lines across five files, zero
configuration changes, and ten guide lines. Full 2.1.3 integration is pending
and the roadmap stays unchecked. Final plan formatting is requalified before
publishing the explicit-lease replay.

Revision note, 2026-12-29. Replayed only dcc847f..f0d4354 onto authority
830c1dd after its streaming fix changed history. The verified recovery bundle
retains f0d4354 and all three replayed commits have identical range-diff
identity. Changed-base qualification runs before the explicit-lease push.

Revision note, 2026-12-29. Changed-base qualification on authority 830c1dd
passes all seven deterministic gates with 261 tests. DF12 plugin output is in
/tmp/lint-jobsworth-scopes-830c1dd.out. Focused CodeScene remains 10.00 on all
four files. SlipCover reports 2295/2382 lines (96.35 percent), above the 96.04
floor, with its documented branch instrumentation limitation. Scope source is
unchanged through the replay. The real source-range delta and final plan
formatting are checked before the explicit-lease push.

Revision note, 2026-12-29. Confirmed authority SSH tracking and remote head
e0bcbf8, then merged it normally into the scope branch without conflicts. The
verified recovery bundle preserves e8627a0. Scope matching uses only the
read-only selector fields and has no location metadata dependency. Typed ledger
fixtures consume the current decoder. Qualification uses six pytest workers and
tmpfs test data, preserving branch ancestry for downstream composition.

Revision note, 2026-12-29. Normal-merge qualification passes all seven
deterministic gates with 305 tests using six workers and tmpfs test data. Raw
DF12 plugin execution is recorded in the e0bcbf8 lint log. Exact-base CodeScene
JSON reports seven modified files, four eligible files and four checked files,
with no issues. Coverage reports 2605/2702 lines (96.41 percent), above the
unchanged 96.04 floor; branch metrics remain unverified due to the pytest hook
warning. Logs and XML use /tmp/*jobsworth-scopes-e0bcbf8*. No scope production
compatibility changes were needed. The merge will preserve both published
parent histories and use an ordinary SSH push after final docs gates.
