# Compose local and central grants deterministically (3.2.2)

Status IN PROGRESS under standing owner execution authorization. Branch is
roadmap-3.2.2, based on the scope implementation roadmap-3.2.1.

## Purpose and context

Callers can combine independently validated policy grants, retaining every
qualified identifier and a deterministic reason when a named withdrawal or
central guardrail prevents use. An overlapping grant remains independently
visible. This pure composition stage does not establish occurrence eligibility.
The parent task is roadmap step 3.2, deterministic merge, under the central
policy composition goal. Scope implementation is still in progress. The new
schema exposes immutable Ledger and Grant types in jobsworth/policy.py.
Composition consumes these existing types, retaining each full Grant in its
result, and calls the scope matcher with the caller-supplied context. No
comparable completed composition plan exists. Initial predecessor checkpoint is
42041fc, with final replay required before milestone acceptance.

## Conformance basis

Use design revision 0.3 section 5, ToR G1-G3 and ADR 0001 at baseline 560fa553.
Task 3.2.2 depends on 3.2.1. Scanner-dependent acceptance remains pending in
earlier tasks and does not become complete through this change.

## Constraints

Keep domain logic free of I/O, clocks, TOML and scanner dependencies. Require
validated immutable inputs. Reject duplicate namespace-qualified IDs before
publishing any result. Sort output by qualified identity. A local withdrawal
affects its exact named central grant only. Preserve every overlap. An absent
central grant cannot imply a subject ban. Guardrails are explicit input values,
never adopted defaults. Do not create real consumer grants or adopt proposed
30/90-day limits. Preserve unknown scope evidence as non-authorizing. Keep code
files below 400 lines. No scanner execution belongs to this task.

## Tolerances (exception triggers)

Compare against the frozen 3.2.1 implementation. Allow 1,200 net code lines in
eight code files, 180 net documentation lines in four files, and zero
configuration lines. Classify source and tests as code, prose as documentation.
ExecPlans are excluded. Use git diff --numstat PREDECESSOR and account for each
category separately. Current survey finds no implemented composition API in the
known scaffold. The code allowance includes NumPy docstrings, negative
controls, independent oracles, CodeScene decomposition and lint fixes. Exact
caller and historical budget survey must be completed after predecessor
publication. Escalate before exceeding a limit.

## Risks

Scope and schema APIs are still moving. Freeze and integrate the predecessor
before final gates. Treat composition as one necessary stage, with final
lifecycle and exact occurrence evaluation elsewhere. Withdrawal references to
absent central grants remain visible as unmatched withdrawals and affect no
grant. Malformed names are invalid input. Repeated withdrawal names deduplicate
as a set. Every grant remains visible, including withdrawn and disabled local
records. The result labels availability for later evaluation and never labels
full eligibility.

## Milestones

M1 commits the reviewed plan after documentation gates and pushes a checkpoint.
M2 introduces failing unit, BDD and property tests before production code,
implements pure composition, updates guides and proves deterministic results.
Final gates run against the integrated immediate predecessor. Recovery uses a
corrective commit, retaining recovery evidence before any replay. No deployed
format or compatibility shim is needed.

## Verification plan

Invariant C1 requires the same qualified grants and dispositions for every
permutation of input ledgers and withdrawals. C2 requires a named withdrawal to
disable exactly its named central grant. C3 preserves independent overlapping
grants. C4 requires a disabled local-exception guardrail to prevent every local
grant from contributing. C5 requires atomic rejection on duplicate IDs. The
representation relation maps already validated records to immutable composition
entries without altering identity, ownership, expiry or selectors. The proof
sketch is membership by qualified identity followed by an independent per-entry
predicate and a total sort. No predicate inspects adjacent entries, so
reordering cannot change a disposition. Duplicate rejection precedes output.

Use named examples for overlaps, central deletion, disabled local grants,
unknown withdrawal references and duplicate IDs. Use Hypothesis permutations
and independently computed sets to test C1-C5. Exhibit at least two overlapping
central grants plus an unrelated local grant, then withdraw just one. Change
one qualified ID and observe the other disposition. Demonstrate a generated
nonempty admitted case and a rejected seeded mutation. Compare identity-keyed
disposition sets with an independently computed set oracle across grant and
withdrawal permutations. Same bare IDs in different namespaces must remain
distinct. An unknown namespace near-match cannot withdraw a grant in another
namespace. Explicit optional lifetime caps use fixed aware review and expiry
timestamps and exact timedelta comparisons. A cap applies to central grants or
local grants according to its named field. Equal duration meets the cap, and
one microsecond beyond fails it. None means no configured ceiling. The local
permission is an explicit boolean, with false disabling only local grants.
Wrong types and nonpositive caps fail input validation. Positive caps retain
arbitrary integer precision, matching admitted authority controls. These
mechanics do not ratify the proposed policy values. Do not invent a clock
abstraction. CPython immutable tuple and dataclass semantics are runtime
assumptions. No formal proof is claimed.

Proposed tests/features/policy_composition.feature contains the scenario.

```gherkin
Feature: Compose reviewed policy grants
  Scenario: Withdraw one overlapping grant
    Given two central grants for the same subject
    When local policy withdraws one qualified grant
    Then the other grant remains available for later evaluation
```

Run focused pytest before production changes to observe the expected missing
module or failing behaviour, then rerun after implementation. A scrutineer runs
make fmt, make check-fmt, make lint, make typecheck, make test, make audit,
make markdownlint and make nixie sequentially. Preserve logs in /tmp and
durable receipts in the leased marathon evidence directory. Run CodeScene
focused and candidate delta checks. Every claimed gate must pass for the final
candidate.

## Progress

- [x] 2026-12-29 selected task and parent requirements reconciled.
- [x] Expert reviews and provisional API reconciliation.
- [ ] Final predecessor integration.
- [x] M1 plan checkpoint gated and pushed as dfceff0.
- [ ] M2 red evidence, implementation, independent verification and publication.

## Surprises & discoveries

The scope checkpoint and implementation are not yet published. Plan API and
final acceptance are deliberately unresolved until their exact evidence exists.

## Decision log

The owner authorizes implementation and stacked publication without waiting for
formal predecessor review. Use synthetic immutable policy facts only. No design
or accepted ADR changes are proposed.

## Outcomes & retrospective

Planning is underway. No implementation outcome is claimed.

Revision note, 2026-12-29. Initial plan records the additive composition
contract and validation strategy while predecessor interfaces are pending.

Revision note, 2026-12-29. Both expert reviews clarified unmatched withdrawals,
namespace near-matches, all-or-nothing duplicate rejection, explicit optional
lifetime ceilings and local permission. Local-disabled grants and withdrawn
records remain visible. No policy lifetime values are adopted.

Revision note, 2026-12-29. Scope checkpoint 42041fc is the initial base. Schema
Grant and Ledger concepts provide existing immutable payloads, avoiding
duplicate grant models. compose_policy accepts tuples of central and local
Ledger values, ScopeContext, central group facts and explicit Guardrails.
CompositionEntry retains its full grant, qualified ID, origin, scope result and
all disabling reasons. It does not evaluate current time or lifecycle.

Revision note, 2026-12-29. The missing composition module established the red
stage. Fourteen focused tests pass against temporary predecessor package paths,
covering overlaps, exact withdrawals, disabled locals, duplicate identities and
explicit lifetime boundaries. This is provisional evidence, with final
integration and full gates still pending.

Revision note, 2026-12-29. Focused red evidence is a missing module. Initial 14
examples passed using provisional predecessor package paths. Composition
context now bundles scope context, groups and explicit guardrails to keep a
small public function. Added BDD and independent set/permutation properties. No
scanner integration acceptance or roadmap completion is claimed.

Revision note, 2026-12-29. Provisional focused tests pass 61 cases against the
actual in-progress schema and scope modules. CodeScene reports 10.00 on all
five Python files. A scratch-only mutant that ignored every withdrawal failed
the exact per-entry disposition witness for the intended reason. The repository
source was untouched by the mutation experiment. Logs are
/tmp/test-jobsworth-3.2.2-focus4.out and /tmp/mutation-jobsworth-3.2.2.out.
Scoped lint and final integration remain pending.

Revision note, 2026-12-29. Scoped full lint and format checks now pass.
Independent stable-source review found no semantic or non-vacuity defect.
Source and tests total 701 code lines across six files, with 24 documentation
lines across two files and zero configuration changes. Added four explicit
offset-equivalent lifetime boundary cases before final integration gates. The
schema/scopes implementation commits remain the actual integration
prerequisites. Formal review does not block this work.

Revision note, 2026-12-29. The final provisional test suite passes 65 cases,
including the offset-equivalent cap boundaries. Format, Markdown, spelling and
Mermaid gates pass. Durable copies of focused receipts are in the leased
marathon composition-receipts directory. No final candidate or completion claim
is made until typed-schema and scope integration followed by all gates.

Revision note, 2026-12-29. Replayed the plan onto published scope 80a9d54. The
sole plan conflict discarded the already-integrated formatting repair to the
predecessor plan and retained its full completed progress. Range-diff records
only that dropped formatting patch. A verified bundle and full patch plus
retained stash preserve the old checkpoint and unpublished work. Guide append
conflicts retain every upstream and composition section. Typed schema models
remain the actual final qualification dependency.

Revision note, 2026-12-29. Exact isolated composition collection has 34 tests;
the earlier provisional 61/65 counts included unintended modules and are
superseded for this task. All 34 composition cases pass with the real scope
module. The shared fixture and context builders now live in composition_support
to eliminate actual repetition. The redundant availability convenience property
was removed; callers use the retained reasons. No behaviour or cases were
dropped. The duplication gate still requires requalification after this change.

Revision note, 2026-12-29. Scoped qualification on scope 80a9d54 now passes
format checks, full lint including duplication, and all 34 isolated composition
tests. Shared immutable LOCAL_LEDGER removes repeated local grant setup; no
exceptions or thresholds changed. The withdrawal-ignore mutant is still
rejected after this refactor. Logs use integrated-6 and newbase suffixes. Only
final typed-schema integration and whole-candidate gates remain.

Revision note, 2026-12-29. Public snapshot-to-composition integration was
missing because authority validation discarded its guardrail result. The
existing authority index codec now returns the pure Guardrails value and
exposes snapshot_guardrails for original acquired index bytes. Composition
never decodes TOML. Imports point from the authority adapter into the domain;
the domain imports neither authority acquisition nor the index codec, so no
cycle is introduced. Focused cases cover literal denial, both exact limits,
missing/malformed controls and empty snapshot evidence. No second
interpretation of index TOML was added. One inherited code file changes,
reaching eight code files within the approved limit.

Revision note, 2026-12-29. The snapshot path exposed an invented upper limit in
composition, although authority accepts every positive integer cap. Removed
that limit. Lifetime comparison now compares integer duration components with
(limit_days, 0, 0), retaining exact microseconds without timedelta-constructor
overflow. A huge-cap witness and existing equality/one-microsecond cases cover
this representation relation. No gates or commit run on this unintegrated
revision under the lead's current instruction.

Revision note, 2026-12-29. The lead authorized focused replay of the public
snapshot path before full integration. All 40 isolated composition cases pass,
including original false/true permission, exact literal caps, malformed and
missing controls, empty snapshot evidence and a 10**80-day cap. Source hashes
were identical before and after the run. The existing central/local equality
and one-microsecond-over-cap cases pass with the integer comparison. Receipt is
/tmp/test-jobsworth-3.2.2-snapshot-controls.out. Whole-candidate gates and
commit remain deferred until actual prerequisite integration.

Revision note, 2026-12-29. Early real integration replayed the sole checkpoint
onto local scopes 9ce509a, producing 4d08a27. A verified bundle, binary patch
and exact retained stash object preserve the prior unpublished work. Range-diff
identifies an unchanged checkpoint replay. Weave merged the restored authority
index; inspection confirms only the intended shared Guardrails return value and
snapshot conversion remain in its diff, preserving current upstream parser and
schema changes. The actual typed Grant and Ledger models are present. Focused
tests now use the candidate environment without borrowing modules. Final
whole-candidate qualification waits for published scopes.

Revision note, 2026-12-29. Real typed integration passes focused Ruff, ty and
all 40 composition cases in the candidate environment without bootstrap paths.
Formatting passes. Removed one redundant boolean cast and wrapped two static
TOML witnesses without changing test predicates. Logs use
/tmp/*-jobsworth-3.2.2-realtyped-preflight-2.out. Qualified parent publication
remains the next integration boundary before full Make, coverage and CodeScene.
