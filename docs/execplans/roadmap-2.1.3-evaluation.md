# Evaluate supplied package occurrences (2.1.3)

Status: Partial library milestone only. Owner authorized execution.

## Purpose / big picture

Explain why each exact package grant does or does not apply to a normalized
occurrence. Preserve the evidence reference and every independent reason so
that an unavailable grant cannot hide a missing identity.

## Constraints

Keep Python 3.14 and ADR 0001. No I/O, implicit time, policy changes, scanner,
discovery, CLI, graph predicates, dependency changes or consumer runs. This
library takes already validated ledgers and normalized facts. The caller owns
raw report verification and independent coverage. No result here declares an
audit successful.

## Tolerances (exception triggers)

Escalate beyond 1,200 net code lines, 12 non-plan files, any change to a public
predecessor contract or new dependency. Stop on unclear trust semantics.

## Risks

A composition result alone loses the target it was evaluated against. Compose
inside the evaluator using the occurrence's own context. Carry local repository
identity from policy authority independently. Reject missing or blank evidence
even for global grants. Keep the explicit evaluation instant valid with zero
ledgers. Never infer a missing selector from a grant.

## Progress

- [x] 2026-12-29 22:38 UTC. Check predecessor and reusable domain functions.
- [x] 2026-12-29 22:40 UTC. Publish the reviewed checkpoint.
- [x] 2026-12-29 22:49 UTC. Implement and qualify the library.

## Surprises & discoveries

The referenced repository layout guide is absent. The developers' guide
documents composition and lifecycle boundaries.

## Decision log

Use one immutable package occurrence and a separate policy input. Preserve each
original composition entry alongside lifecycle and selector failures. This
gives 2.2.2 the owner, expiry and removal criteria without a second evaluation.

## Outcomes & retrospective

Local library qualification passed. Keep 2.1.3 open until upstream binding and
command integration exist.

## Conformance basis

Base cb6e745 on #74 includes 1.2.2 and 3.2 composition. Roadmap 2.1.3 also
requires 2.1.2, which remains missing. The parallel #70 exit aggregation is
independent. Follow design sections 3, 4 and 7, ADR 0001, and terms of
reference G1 to G4.

## Verification plan

Assume immutable validated ledgers, canonical supplied identities and trusted
scope and authority inputs. The result retains one assessment per qualified ID,
because composition rejects duplicates and sorts once and the evaluator maps
its entries without filtering. No matching entry means no acceptance. For each
entry require complete occurrence facts, complete report SHA-256 and JSON
pointer, matched scope, enabled composition, eligible lifecycle, package
subject, identical advisory, ecosystem, name and resolved source, and literal
version membership. Each failed predicate contributes a stable reason. Missing
facts stay visible even when the policy is empty. A missing scope fact cannot
authorize the affected grant. Other grants remain independently explainable.
Composition order and explicit time make replay deterministic.

Use pytest and pytest-bdd with synthetic ledgers, Hypothesis permutations and
one-field counterexamples. Exercise overlapping and withdrawn grants, inactive
states, exact expiry, empty policy, missing source, malformed pointers, changed
targets, local denial and unknown scope. Demonstrate a guard removal fails the
corresponding test. Check original input equality and stable ordering.

## Milestones and plateaus

First gate and publish the plan checkpoint. Then implement the pure package
library, tests and guide updates as one independently reviewable milestone.
Leave CLI, exit aggregation and native binding for integration.

## Concrete steps

From this worktree run make fmt, make check-fmt, make lint, make typecheck,
make test PYTEST_XDIST_WORKERS=6, make audit, make markdownlint and make nixie
sequentially. Use private memory-backed test inputs and logged gates. Check
line coverage, raw DF12 and CodeScene delta. Gate docs-only checkpoints with
formatting, Markdown and Mermaid. Record measured results before push.

## Recovery

Revert only this branch's milestone if needed. No persistent data or authority
state changes. Preserve failed receipts and rerun affected gates after fixes.

## Team review and executable acceptance

The Wyvern review confirmed the missing 2.1.2 boundary. This milestone uses
synthetic contract fixtures only. Task 2.1.3 requires the audit command,
retained native evidence and separate coverage and findings exits. Do not check
it off here.

Expose additive jobsworth.package_evaluation.evaluate_package taking one
PackageOccurrence, one PackagePolicy and one aware instant. Return a
PackageDecision with one GrantAssessment per original qualified entry. Preserve
the occurrence's canonical repository, target_path, profile, advisory,
ecosystem, name, version and source, plus report_digest and pointer. The digest
needs a sha256 prefix, colon and 64 lowercase hex characters. Use a nonempty
JSON pointer with valid escapes. Malformed references or absent identity
produce evidence gaps independent of grant reasons. Invalid ledger syntax and
noncanonical identity admission belong upstream. Bind trusted local repository,
groups and guardrails separately from the occurrence. Never claim these
synthetic facts came from an authenticated report.

Start with a missing-module import failure. After implementation run
`uv run --locked pytest tests/test_package_evaluation.py
tests/test_package_behaviour.py`
from the worktree root. Require zero failures and no skips. The proposed
tests/features/package_evaluation.feature scenario is "Only the surviving exact
grant accepts". Given two exact central grants, when local policy withdraws
one, then both remain visible and only the survivor matches. Assert count and
sorted IDs for zero, one and several ledgers, denied local entries and a
permutation of overlapping entries. Exercise complete and incomplete evidence
with both empty and active policy.

Run test_guard_matrix for a positive witness and single changes to source,
version, scope, expiry, digest and withdrawal. In disposable copies remove each
corresponding check separately. Require a failed acceptance assertion on the
changed case, verify module origin and record the failures under leased
evidence. Discard only the copies, verify unchanged primary hashes and never
count import errors as detected mutations. Require line coverage at least
96.04%. Use git diff --numstat cb6e745 after staging to count additions minus
deletions in Python and feature files. Allow 300 non-plan documentation lines
and zero configuration changes.

## Implementation receipts

The focused import first failed on the absent module. The positive and negative
matrix then passed. The behavioural scenario initially failed on a type-only
fixture annotation. Resolving the annotation at runtime restored the intended
scenario. The named fixture now shares its consumer parameter's name. A match
statement makes the temporal and withdrawal cases explicit.

The six isolated changes removed source and version comparisons, substituted
the trusted local repository for the occurrence repository, omitted lifecycle
and evidence-gap checks, and filtered the withdrawal reason, respectively. Each
selected case failed at the changed-witness acceptance assertion. Primary bytes
remained unchanged and each copied module origin was verified. The leased
evidence task marathon-5037 retains eval/mutate.py, matrix3.log and the
individual failures under eval. A separate three-case group probe admitted the
intended repository, rejected a different one and reported unknown scope when
group facts were absent.

The full suite passed 488 tests with six workers and private memory-backed test
inputs. Formatting, lint including DF12, type checking and audit passed. The
spelling check initially interpreted part of a short commit hash as a word.
Removing the abbreviated hash restored all documentation gates. The staged
CodeScene delta was clear. This change uses 488 net Python and feature lines,
26 non-plan documentation lines and eight files including this plan. No
dependency or configuration changed.

The predecessor's isolated SlipCover 1.1.0 command with six workers measured
4,745 of 4,935 lines (96.15%) against 96.04%. A pytest hook warning leaves
branch coverage unverified. Three scored Python files received 10.00. CodeScene
returned no score for the fixture data module. Task 2.1.3 remains open for
integration. The library adds no coverage or scanner claims.

## Mixed scope evidence repair

The review on 29 December 2026 identified a missing evidence gap when a known
mismatch dominated an unknown scope dimension. Scope matching still rejects
that grant. Decision completeness now reads each dimension's retained reason
independently. A missing repository or group produces scope_unknown even
alongside a target mismatch. A known unrelated group does not. An independent
matching grant can still authorize the supplied occurrence.

The new local-repository and missing-group regression cases failed before the
repair. The known unrelated group control passed. All 42 focused tests passed
after the repair. The assessment shape, scope status precedence and decision
API remain unchanged.

Full repair qualification passed all Make gates with 491 tests on six workers.
SlipCover measured 4,780 of 4,972 lines (96.14%). The pytest hook warning
persists and branch coverage remains unverified. Both changed Python files
scored 10.00 and the staged CodeScene delta was clear. This revision uses 541
net code and feature lines and 31 non-plan documentation lines across eight
files including this plan.

## Revision for PR 75 review

On 30 December 2026 the property review exposed a contradiction. Supplying two
spaces as the advisory produced both missing and mismatch reasons. The
regression failed before repair. Whitespace-only facts are now unknown.
Nonblank values still compare exactly, including surrounding whitespace.

The public occurrence stays unchanged for callers and replay. A package adapter
translates admitted timestamps into the existing lifecycle type and delivers
typed digest and pointer validity independently. It preserves the original
evidence and does not resolve pointers. This reuses the existing policy and
lifecycle models without introducing another parser or dependency. The selector
properties share the existing grant fixture. Independent oracles use token
splitting, character sets and exact membership. Offset replays compare the
entire decision. All 54 focused cases passed after repair.

The two-worker run hit the existing documentation refresh deadline. One worker
and private memory-backed test inputs passed all 504 tests with the same
deadline. SlipCover 1.1.0 separately passed 504 tests and reported 4,851 of
5,045 lines (96.15%) including tests. Branch coverage is unverified. The other
Make gates, including the release build, and CodeScene passed. Four isolated
mutations broke exactly the pointer, digest, blank selector and alternative
membership assertions. Leased evidence under `eval75r` includes the controls.
Three-way overlays of the evaluator and adapter passed 11 package outcome tests
against 5664cf9 and 63 explanation cases against 06915e7. These are targeted
downstream checks only. The revision totals 678 net code and feature lines, 41
guide lines and eight non-plan files. Hosted review remains open.

## Revision for the hosted coverage failure

Run 52666489075 tested 517 cases on the proposed merge, exceeding the earlier
504-case local scope. GitHub's merge commit b7a2e8e has parents 29829df3 and
c83de3f and tree 2e69da6. The four-worker reproduction on that exported tree
measured 5,232 of 5,449 lines (96.02 percent), below the 96.04 percent floor.

The new interaction starts with three independent gaps and four known selector
mismatches. It requires the complete ordered rejection trace and checks that
removing policy cannot erase gaps. Three isolated mutations suppressed
contradictions on incomplete evidence, truncated the gaps or hid gaps without
ledgers. Each failed the new case. Existing tests now check per-grant identity
and completeness directly. Naming individual assessments exposes dropped or
duplicated grants and avoids multiline failure-only messages.

All nine Make gates passed on the candidate, including 505 tests with one
worker. Staged CodeScene was clear. The matching synthetic merge replay changed
only the test module, retaining the same Python 3.14.7 environment and
SlipCover 1.1.0 command with four xdist workers. All 518 cases passed with
5,269 of 5,471 lines covered (96.31 percent). Both XML files report 412 of 436
branches, but the pytest branch hook warning prevents a branch coverage claim.
The replay used private temporary storage and unchanged thresholds. The leased
evidence directory `eval75r` retains both XML files and logs. The revision
totals 709 net code and feature lines and eight non-plan files. No production
behaviour changed. Hosted verification remains pending.

## Revision for blank scope evidence

Review 8208512552 identified contradictory scope diagnostics. Before the
repair, whitespace-only facts produced known mismatches despite missing
evidence. Adapt only the three occurrence scope values for composition. An
empty value has the same scope meaning as absence. Any nonblank value retains
every character so padding cannot create a match. Keep the original occurrence
and the existing scope reducer. Check each dimension and a known profile
mismatch alongside missing repository and target facts.

The focused run passed 56 tests. Bypassing any of the three conversions or
trimming the nonblank profile failed the new case independently. All nine Make
gates passed with 506 tests. The exported merge tree 612a99d against b571fdf
with both candidate Python files overlaid passed 522 cases. SlipCover measured
5,320 of 5,526 lines including tests (96.27 percent). The pytest hook warning
leaves branch coverage unverified.

Focused downstream overlays passed 119 cases against b92ab0a and 159 against
5fb0b96. The latter used the child environment after the parent environment
lacked the snapshot fixture. The leased evidence under `eval75r` includes the
rejection controls and coverage XML. This revision uses 740 net code and
feature lines and eight non-plan files. Hosted verification is pending.

## Revision for exact padded selectors

The testing review of 8bebe5b identified a surviving mutation. Trimming before
comparison survived all 56 previous evaluator tests. Each known selector must
retain leading and trailing spaces. Derive both witnesses from each accepted
fixture field and require exactly one mismatch and no evidence gap. Retain the
existing blank controls and check exact gap codes for absent, empty and
whitespace-only scope values. The ten padded cases failed against the isolated
mutation. All thirteen new cases passed on the unchanged evaluator. This adds
29 test lines for 769 net code and feature lines, with no new files.

All nine Make gates passed, including 519 tests. Staged CodeScene was clear.
The exported merge tree 47a825a against 672699c with the updated test module
passed 535 cases. SlipCover measured 5,348 of 5,556 lines (96.26 percent).
Branch coverage remains unverified because of the pytest hook warning. The
leased `eval75r` directory retains the padding logs and XML.

## Revision for exact padded scope

Hosted run 52673551602 checked out b9fdbc7, merging 99d17e6 into 672699c. Its
tree 4f3e410 matches the independent local merge of those commits. All 535
cases passed with 96.26 percent line coverage. Run 52673551626 and CodeScene
9117106 also passed. The common ancestor cb6e745 is the comparison base.

Review 8209433783 requested exact padding checks for each scope dimension. Use
the same leading and trailing spaces as the selector controls. Require the
original occurrence, a known mismatch in only the changed dimension, no
evidence gap and no acceptance. All six cases passed and all six failed when
the scope adapter trimmed known facts. No runtime code changed.

The duplication gate prompted one shared padding assertion. Independent scope
and selector trimming then failed exactly six and ten cases respectively. All
nine Make gates passed with 525 tests and staged CodeScene was clear. The
exported merge tree a248314 against 0a8d8e0 with the updated test module passed
678 cases with four workers. SlipCover measured 5,975 of 6,204 lines (96.31
percent). Branch coverage remains unverified because of the pytest hook
warning. Applying only the test patch to the trial merge with 8c2afd0 preserved
all 178 focused package and explanation cases. The revision totals 794 net code
and feature lines across eight non-plan files. The leased `eval75r` directory
holds the logs and coverage XML.

## Revision for typed admission

The earlier adapter isolated parsing but the decision still called it. Keep the
public three-argument function as the application boundary. Before evaluating
any grant, bind the supplied occurrence to its reference validity, compose on
that same target and translate each entry's own times. Keep all derived fields
out of the initializer. This avoids separate caller-supplied flags and
timestamp maps that could become detached from their evidence. The private
domain decision consumes only the frozen record and UTC instant. No new parser,
public type, policy or dependency is required.

Generate instants from one day before expiry through a year after it, with
fixed offsets strictly inside a day in either direction. The fixture has
already been reviewed throughout that range. Acceptance therefore agrees with
the sign of the time shift. Compare complete UTC and offset traces. Vary
repository identity and grant order while keeping one expired grant alongside
one active grant. Each must preserve its own lifecycle.

The implicit post-initialization hook hid the composition call from Skylos. An
explicit constructor makes the call visible without lint suppression. All 78
focused cases passed. Replacing UTC conversion with relabelling, borrowing the
first grant's lifetime and shifting evaluation one microsecond early each
failed an independent replay. Applying only the Python delta to trial merge
0dc0f4d against 0c0a3de passed 181 downstream cases.

All nine Make gates passed with 527 tests and staged CodeScene was clear. The
exported merge tree 42e7a70 against 1daeff6 with both changed Python files
overlaid passed 699 cases. SlipCover measured 6,162 of 6,394 lines (96.37
percent), including tests. Its pytest hook warning leaves branch coverage
unverified. Leased evidence under `eval75r` includes the XML and mutation logs.
The revision totals 879 net code and feature lines and nine non-plan files.
Hosted verification remains pending.

## Integrate the selection boundary

Merge d112ee2 from #101 into a1e963a, retaining both developer guide sections.
The selection section belongs beneath policy interaction verification. Keep the
supplied package evaluation section separately. Target #101 for review so the
diff contains only this evaluator. Preserve the normalized occurrence contract,
the explicit instant and the private admission boundary. This integration
establishes compatibility. A follow-up will bind composition to the occurrence
using one selection and will handle incomplete acquisition.

Both runs passed 734 tests. All nine Make gates and staged CodeScene passed.
SlipCover measured 6,529 of 6,777 tracked lines including tests, excluding the
unmeasured vendored script. Branch coverage remains unverified. The CPython
3.14.7 wheel from 99f7882 matched all 31 modules. SHA-256 was
`bd29953d9ee9a51371062b10f3494ad98757dc8584ac9179bdbde0f2b7f76005`. All 87
installed selection and package cases and dependency checks passed.

## Replacement base for the local audit slice

[Issue 117](https://github.com/leynos/jobsworth/issues/117) puts a working
local audit ahead of remote authority. This branch replays the exclusive
changes of #75 (`7224d5b` against #101 at `d112ee2`) directly on #72 at
`dcdbc81`. All source and test files came across byte for byte. They import
only composition, scope and lifecycle modules that #72 and `main` supply.
Selected authority snapshots return in slice S4. Earlier sections describe the
original branch and its evidence.
