# Match exact policy scopes (3.2.1)

Status LOCALLY QUALIFIED for the pure scope matcher. Branch `roadmap-3.2.1`
integrates the authority squash on main at `22ef474`. The previous head
`155e1a8` passed hosted implementation checks. Occurrence integration remains
outstanding.

## Purpose and context

Callers can determine whether global, repository or centrally defined group
scope includes an exact repository, target root and profile. Scope matching is
necessary for later acceptance. Missing context produces an unknown result.
This plateau supplies pure scope logic while task 2.1.3 integration remains
pending. The roadmap checkbox stays unchecked.

The matcher consumes immutable domain values admitted by the structural
validator. It never decodes TOML.

## Conformance basis

Design revision 0.3 sections 4 and 5, ToR G2 and G4, ADR 0001, and roadmap
3.2.1 govern this work. The integrated authority supplies the group facts.
Scope selectors use exact strings and OR within each dimension, with AND
between repository, target and profile dimensions.

## Constraints

No I/O, scanners, occurrence decisions, lifetime ceilings or real grants.
Unknown group or context facts cannot match. A known mismatch dominates an
unknown dimension because conjunction cannot succeed. All reasons remain
visible. Preserve concurrent work and keep each code file below 400 lines.

## Tolerances (exception triggers)

Compare against the integrated predecessor using git diff --numstat. Allow 600
net code lines in six files, zero configuration lines and 100 net prose lines
in four documentation files. The prefix follow-up records the increase from two
files. ExecPlans are excluded. Code includes tests. No comparable completed
scope plan exists. The survey expects one pure module, unit and property tests,
and a behavioural feature with steps. Limits include lint documentation.
Escalate before exceeding a limit or altering ADRs.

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

The finite Python checker `test_scope_context_product` exercises I1 and I3 for
all four scope kinds and the exact, different and absent values of each context
dimension. `test_referenced_membership_product` checks the group axiom by
varying defined membership, defined exclusion and absent definitions for two
groups, with an unrelated group containing the repository. This exhausts these
partitions. Upstream canonicalization and unique group names remain
assumptions. The existing ordering property and the 27 conjunction cases remain
independent checks.

The file tests/features/policy_scope.feature has the following scenario.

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

- [x] 2026-12-30 Verified the scope patch after the authority squash. Tree
  `20b748176f7f71cd8d5c45c3562641946b491ed1` passed 625 tests twice.

- [x] 2026-12-30 Integrated `dadbcf9` into `a8ae480`. The parent added
  `tests/features/guide.feature`, `tests/guide_examples.py` and
  `tests/test_guide_examples.py` and changed `tests/test_authority.py`,
  `tests/test_docs_refresh.py` and `tests/test_policy_entrypoint.py`. No scope
  module or scope test changed.
- [x] 2026-12-30 Qualified `d64948e` with 609 tests twice, 3,635 of 3,767
  tracked lines, the release build and staged CodeScene. Branch coverage
  remains unverified. Hosted lint-test, act-validation and CodeScene passed.
  CodeRabbit and Sourcery skipped. Assessment 8218941557 confirmed the scope
  implementation and requested this status correction.
- [x] 2026-12-30 Integrated the additional authority controls through `7d9df75`.
  Only the authority and policy entry point test files changed under tests.

- [x] 2026-12-29 surveyed requirements and isolated branch.
- [x] M1 reviewed plan checkpoint.
- [x] M2 pure implementation and local qualification.
- [x] 2026-12-29 Integrated e0bcbf8 in 0643504. Six workers passed 305 tests,
  with 96.41 percent line coverage and unverified branch metrics. Final
  Markdown lint and Nixie logs confirmed both checks passed.
- [x] 2026-12-30 Integrated 69fbc88 after saving both heads in a verified
  recovery bundle. The ordinary merge matched predicted tree fcc11a2b.
- [x] 2026-12-30 Verified the two finite products, both negative controls,
  all nine Make gates, CodeScene and installed-wheel replay.
- [x] Integrate af643e2 and verify the installed wheel in revision 6.
- [x] 2026-12-30 Verified the hosted integration checks and reviewed assessment
  8219247049 for `ff440ce`. The two follow-up items are recorded below.
- [ ] Verify the new pre-merge checks and formal review on the repaired head.
- [ ] Task 2.1.3 occurrence integration remains separate.

## Surprises & discoveries

Task 2.1.3 integration is outside this scope-only qualification.

## Decision log

The owner authorized independent implementation before predecessor reviews. Use
a tri-state result to distinguish missing facts from excluded scope.

## Outcomes & retrospective

The pure matcher previously integrated authority 69fbc88 with 422 passing tests
and 96.67 percent project line coverage. The original 197 tests on 06898db and
the later 305 tests on e0bcbf8 are historical. The roadmap stays unchecked
pending task 2.1.3 occurrence integration.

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
compatibility changes were needed. The merge preserved both published parent
histories. Final documentation gates passed before the SSH push.

## Revision 3, exhaustive scope evidence

The context product covers 108 combinations. A separate 36-case product varies
two group definitions and four ordered selector choices while keeping the
repository in an unreferenced group. The tests detected both in-memory mutants,
one accepting unreferenced membership and the other treating a partially
defined group list as complete. The original property tests and truth table
remain unchanged. The production change is documentation only.

All nine Make gates and staged CodeScene passed. The one-worker test run and
both SlipCover replays passed 422 tests. Version 1.1.0 measured 3,105 of 3,212
project lines after excluding the virtual environment. The local branch-mode
replay included environment files and measured 44,856 of 87,294 lines (51.38
percent). Its tracked subset agreed exactly with the project run. The branch
hook warning prevents a branch coverage claim.

The locked CPython 3.14.7 installation matched all 16 source and wheel modules
and passed dependency and help checks. Wheel SHA-256 is
`3c8c3b69c9bbd8f3e11ea56bf255cbacc393eeea2c64eb2b877de685cb47f543`. Against
69fbc88 this change uses 508 net code and feature lines across five files, 21
prose lines across two guides and zero configuration lines.

## Revision 4 — acquired membership and ordering

Assessment 8208590698 identified an untested hand-off. As the implementer of
the authority transaction and the scope matcher, I reconciled their shared
contract. The transaction supplies immutable group names paired with tuples of
canonical repositories. The matcher consumes that value directly.

- [x] Generate both orders for each of two targets, two profiles and two
  members. Pass the acquired snapshot's groups to the matcher. The independent
  oracle contains exactly eight eligible triples in each of eight orderings. A
  third value outside each selector set exercises nineteen exclusions per
  ordering. All eight focused cases passed before pytest iterator cleanup.
- [x] Reuse the authority tests' in-memory acquisition and index fixture and
  the existing policy admission helper. Document trusted local binding and the
  interfaces in the developer guide. No production changes are needed.
- [x] Verify local and hosted checks on b80156e. Revision 5 addresses review.

The memory source exercises index decoding and transaction validation. It
provides no additional evidence about Git transport. Task 3.2.1 remains
unchecked pending occurrence integration.

## Revision 5 — direct member ordering

Revision 4 passed 430 local tests and all local gates. Hosted checks passed for
`b80156ee6a3c958e676cab1dcd78fdd99a8fc5fb`.

- [Lint and tests](https://github.com/leynos/jobsworth/actions/runs/52671443088)
- [Validation](https://github.com/leynos/jobsworth/actions/runs/52671442938)
- [CodeScene](https://codescene.io/projects/89744/delta/results/9116931)

Assessment 8209029260 correctly distinguished the canonical order produced by
acquisition from the tuple order accepted by the matcher.

- [x] Reuse all eight permutations and 27 triples per permutation. Compare
  both acquired groups and the original member tuples to the same independent
  `ScopeResult`. The expected status follows the eligible set. Each excluded
  input contributes its exact reason in repository, target and profile order.
- [x] All eight focused tests passed. Two temporary in-memory replacements
  changed only unsorted inputs. One dropped the second member and one reversed
  diagnostics without changing status. Both passed canonical inputs and failed
  the new direct assertion on reversed inputs.
- [x] Format checks, lint, type checking, 430 tests and audit passed.
- [x] Finish documentation checks, CodeScene and hosted review. Integration
  remains outside this matcher milestone.

### Revision 5 qualification

The 430 tests, Markdown, Mermaid and staged CodeScene checks passed locally.
Assessment 8209476714 found no remaining pure matcher gap at
`2617d7c27fd33b45933eaf3789b439a87198f774` against `69fbc88`. Hosted checks
passed for that head.

- [Lint and tests](https://github.com/leynos/jobsworth/actions/runs/52674237496)
- [Validation](https://github.com/leynos/jobsworth/actions/runs/52674237071)
- [CodeScene](https://codescene.io/projects/89744/delta/results/9117153)

## Revision 6 — integrate the qualified authority parent

Save `2617d7c` in a verified recovery bundle. Merge
`af643e2e964194d0a1239267feb97bce7651e0ef` without rewriting history. The
staged tree matched trial `da17038e9ce89dc5dfc195fcb6ffd3a4b00cab30`. Only this
plan changes after qualification. The package and test trees are
`bb2ea5a2a56f377b4beff54a68561c5ff0171f10` and
`8273314d2e375b0cf6d0aa5614c85be070317899` respectively.

- [x] Compare the changes relative to each parent. Both stable patch IDs were
  `4b420d719988a7119aca649ce96a7e12e89ec2ee` before updating this plan.
- [x] Format checks, lint, type checking, 443 tests, audit, Markdown, Mermaid,
  staged CodeScene and release build passed. Local SlipCover replay passed 443
  tests. It covered 3,176 of 3,284 lines in `jobsworth`, `tests` and `scripts`.
  The unfiltered XML also included 464 virtual environment files. The pytest
  branch hook warning prevents a branch coverage claim.
- [x] Install the candidate wheel with SHA-256
  `b3110046de3cbbe74b32c2bb8ec2e232163aea001e933db3c657d794876e7893` and locked
  runtime dependencies in fresh CPython 3.14.7. Dependency checks and CLI help
  passed. All 16 modules matched wheel and source bytes.
- [ ] Verify hosted checks and review on the published merge. Task 3.2.1
  remains unchecked pending task 2.1.3 occurrence integration.

## Integrate authority admission and Git query changes

Merge #66 at aa5e903 into 0c886c1. The developer guide conflict joined two
independent sections. Preserve both the Git command contract and the scope
evaluation contract. Compare the five scope files with the previous head and
run the complete suite against the updated authority types.

The five scope files were unchanged. All ten Make gates including build-release
and staged CodeScene passed. Both runs passed 594 tests. SlipCover measured
3,543 of 3,673 tracked lines including tests, excluding scripts/uv_gate.py.
Branch coverage remains unverified. All 16 installed modules matched on CPython
3.14.7 and 212 installed cases passed. The wheel SHA-256 was
`d53a3f96340515589a6119514bc5faab3b3c198e460844c8d499d6bbb471c10a`. Applying
the jobsworth and tests diff from 0c886c1 to e55ed74 in a separate index
yielded tree 951675ca. Its 118 scope and composition cases passed.

## Parent integration on 30 December 2026

Merge authority revision `dadbcf9` into `a8ae480`. Preserve the parent guide in
full before appending the existing scope section. The scope implementation and
its tests remain unchanged. The new guide checks run alongside them.

Tree `d0e2339ca4db1c32a6727f17a16e070defb03af0` integrates the nested Make
environment fix from `7d9df75`. All local gates, release build and staged
CodeScene passed. Both runs passed 611 tests. SlipCover measured 3,643 of 3,774
tracked lines with the existing rewrite warning. The earlier preview on
`7e5275b` also passed locally but failed the parent workflow check on GitHub.
Only the corrected parent is used here.

## Exact prefix witnesses and library guidance

For `ff440ce` on `7d9df75`, hosted lint-test, act-validation and CodeScene
passed. CodeRabbit and Sourcery skipped their checks. The
[assessment](https://github.com/leynos/jobsworth/pull/67#issuecomment-8219247049)
found no implementation gap within the pure matcher. The saved pre-merge
report still requested stronger exactness controls and library guidance.

A selector containing a complete identifier cannot authorize a sibling or
descendant sharing its prefix. Keep the independent equality oracle. Across
four scope kinds and two selected roots it now compares five repository values,
five target values and three profiles, giving 600 combinations. The four
explicit witnesses require the exact rejection reason. All 71 focused tests
passed. In separate archives a repository prefix mutation failed four cases and
a target prefix mutation failed six. Each mutation failed the two corresponding
witnesses and the independent product. Focused Ruff and ty checks passed.
Branch coverage remains unverified.

Under the standing owner direction, double the documentation file ceiling from
two to four while retaining the 100-line prose limit. The third file is the
users' guide. Link to the existing developer contract instead of repeating
field definitions or introducing an example harness. This additive pre-release
library entry point changes no existing invocation or stored data. No next
release migration note is required. Reuse the validated fixture and product
oracle without adding dependencies or a new generator. Against `7d9df75` the
change uses 580 code and feature lines across five files, 56 prose lines across
three files and no configuration changes.

Tree `e75af3ecc4aec5b7421c5098134aa7257f31eff0` passed the sequential local
gates, release build and staged CodeScene. Both runs passed 619 tests.
SlipCover measured 3,655 of 3,786 tracked lines with the existing rewrite
warning. These results cover the exact matcher and its guide.

## Integrate the authority squash

The original merge base with the final authority branch was `7d9df75`. The
landed tree at `22ef474` matches `6cbf0ff` exactly. Resolve the apparent
duplicate additions by using the clean merge of `155e1a8` with that original
parent. Before adding this receipt, the binary patch against main matched the
original scope patch byte for byte. The sequential gates, release build and
staged CodeScene passed. SlipCover measured 3,670 of 3,800 tracked lines with
the existing rewrite warning. The wheel SHA-256 was
`d53a3f96340515589a6119514bc5faab3b3c198e460844c8d499d6bbb471c10a`. The
original child remains the first parent for recovery.
