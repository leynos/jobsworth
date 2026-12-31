# Compose local and central grants deterministically (3.2.2)

Status COMPLETE for the local pure-policy plateau. Hosted review and remaining
roadmap integration are managed by the lead. Branch is roadmap-3.2.2, based on
main at `67179a1` after the scope implementation landed.

## Purpose and context

Callers can combine independently validated policy grants, retaining every
qualified identifier and a deterministic reason when a named withdrawal or
central guardrail prevents use. An overlapping grant remains independently
visible. This pure composition stage does not establish occurrence eligibility.
The parent task is roadmap step 3.2, deterministic merge, under the central
policy composition goal. Qualified scope implementation f0d4354 supplies the
matcher, and the repaired schema supplies the typed records. The schema exposes
immutable Ledger and Grant types in jobsworth/policy.py. Composition consumes
these existing types, retaining each full Grant in its result, and calls the
scope matcher with the caller-supplied context. No comparable completed
composition plan exists. Initial predecessor checkpoint was 42041fc. The
earlier implementation integrated published scopes
06435041553feb36a2d0336fdd94ec18fbc6d969 through a normal merge.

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

Compare against the frozen 3.2.1 implementation. Allow 2,400 net code lines in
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
- [x] Final predecessor integration on published f0d4354.
- [x] M1 plan checkpoint gated and pushed as dfceff0.
- [x] M2 red evidence, implementation and independent qualification.

## Surprises & discoveries

The first provisional test counts included unintended modules. Exact isolated
collection corrected the count to 34, then 40 after snapshot integration. The
snapshot did not expose validated guardrails, so the public adapter now uses
the shared codec. Arbitrary positive caps required an integer duration
comparison instead of a timedelta constructor with a platform maximum. An
obsolete Make file list briefly referenced removed test modules during staging;
those failed commands were retained and fresh qualification passed.

## Decision log

The owner authorizes implementation and stacked publication without waiting for
formal predecessor review. Use synthetic immutable policy facts only. No design
or accepted ADR changes are proposed.

## Outcomes & retrospective

The pure composition plateau is implemented and qualified on the published
scope predecessor. Every original grant remains visible with exact identity and
independent reasons. Snapshot-derived guardrails use the same authority codec
as acquisition. The roadmap remains unchecked because occurrence and scanner
integration remain upstream requirements. No policy lifetime values, consumer
grants or security exceptions were adopted.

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

Revision note, 2026-12-29. Final integration now uses published, qualified
scopes f0d43549b967fa273f01a44abc8da2218d6f5b6a. Exact stash restoration
preserves unpublished source, and range-diff identifies the checkpoint replay
as unchanged at c3be481. No merge conflicts occurred. The final candidate will
run every repository code gate sequentially, then faithful line-coverage and
CodeScene qualification before an implementation commit and lease push. The
parent roadmap dependency on occurrence integration remains disclosed; this
pure-policy plateau does not complete scanner-dependent acceptance.

Revision note, 2026-12-29. First full qualification passes all Make gates and
301 tests. Faithful SlipCover line coverage is 96.19 percent against 96.04;
branch coverage remains unverified due its pytest hook warning. CodeScene
reports aggregate complexity in authority_index. The index adapter duplicated
type and positivity rules already enforced by the pure Guardrails value. It now
delegates those rules to the domain constructor and translates its static
errors back to the existing authority diagnostics. Authority still requires
both lifetime fields; explicit None values cannot select domain optional
defaults. This removes repeated enforcement without changing TOML schema, error
codes, limits or checks. Requalify the revised candidate.

Revision note, 2026-12-29. The measured aggregate index complexity remained
above its threshold. The lead approved a cohesive adapter boundary. Original
index decoding and guardrail field admission are public codec functions;
snapshot-to-domain conversion lives in policy_authority. Acquisition uses the
same public decoder. No compatibility aliases or second schema interpretation
were added. Unit and boundary cases are consolidated in one module, and BDD and
identity properties in another, preserving every case while freeing file budget
for the adapter and updated acquisition caller. Both combined modules remain
below 400 lines. This keeps eight code files and the existing line cap.

Revision note, 2026-12-29. Final qualification is complete. All named Make code
and documentation gates pass with 301 tests. CodeScene reports 10.00 on all
seven changed Python files and no staged delta issues. The exact-disposition
witness rejects a seeded withdrawal-ignore mutation in the candidate
environment. SlipCover 1.1.0 XML records 2727/2838 covered lines, or 96.09
percent, above the unchanged 96.04 floor. Its pytest hook warning leaves branch
metrics unverified. The existing project coverage environment was synchronized
to the lockfile; no test scope, skip or baseline changed. Source uses 865 net
code lines in eight code files, 39 documentation lines in two guide files, and
no configuration changes, with this plan excluded. All category limits hold.
Logs use /tmp/*-jobsworth-3.2.2-qualified5.out and the coverage XML is
/tmp/jobsworth-composition-coverage-qualified5.xml. Durable receipts are
retained in the renewed marathon composition-receipts sidecar. The gated
milestone is ready for its implementation commit and lease-protected SSH
publication.

Revision note, 2026-12-29. Required history replay onto qualified scopes
e8627a0 preserved every composition source and test byte. Recovery bundle
ad7ce68 is verified. The sole conflict retained both complete user-guide append
sections; range-diff identifies that context change and no executable change.
Changed-base Make gates and 301 tests pass, but faithful line coverage is
2728/2842 (95.99 percent), below 96.04. This is a failure, and no existing
tests were removed. Missing boundary witnesses were explicit unknown authority
caps and impossible calendar review instants admitted by lexical syntax. Added
negative controls for both central/local None caps, with a positive control
witness, and invalid calendar dates through the shared timestamp admission
boundary. No production source, coverage settings, test scope or baseline
changed. Requalify before publication with the explicit lease bound to ad7ce68.

Revision note, 2026-12-29. The four added admission cases pass, and XML shows
all three intended missing production lines covered. All Make gates and 305
tests pass, but coverage is 2754/2868 (96.03 percent), still below 96.04. The
new remaining misses are wrapped assertion-message lines rather than untested
helpers; composition_support is fully exercised. Named the expected Guardrails
value separately and kept short single-line assertion messages. The exact
expected values, field-location predicate and all test cases remain unchanged.
This avoids instrumentation artefacts from assertion rewriting; no filtering,
baseline adjustment, denominator padding or skipped tests is used. Requalify
this test-only presentation repair.

Revision note, 2026-12-29. Changed-base repair now passes every Make gate and
305 tests. SlipCover XML records 2755/2866 covered lines (96.13 percent), above
96.04. All existing tests remain. The three newly witnessed production paths
are exercised; remaining wrapped-message artefacts in the two new assertions
were removed without changing values, predicates or scope. Test helpers are
fully exercised. Branch metrics retain the known pytest hook limitation.
CodeScene reports 10.00 on the changed test modules and no prior source delta
issue. Runtime source is identical to ad7ce68 in the composition-owned files;
only the inherited bounded Git collection changed. Code uses 898/1200 net lines
in eight files, guides remain 39/180 lines, and configuration is unchanged. The
final restack receipt commit follows narrow documentation checks and is
published with the explicit lease bound to ad7ce68. Logs use
/tmp/*-jobsworth-3.2.2-restack830c3.out and the coverage XML is
/tmp/jobsworth-composition-coverage-restack830c3.xml.

Revision note, 2026-12-29. Typed authority integration uses a normal merge to
preserve all published ancestry. The provisional authority-only merge was not
committed; its intended adapter and fixture edits were saved before abort. The
final merge parent is qualified scopes 0643504, which already contains normal
authority merge e0bcbf8. Conflicts adopt the upstream authority wiring, index
codec and transaction unchanged. Both user-guide additions are retained. The
child snapshot adapter now projects required flattened AuthorityIndex fields
into the existing pure Guardrails value. The obsolete raw dictionary codec API
is removed, with no aliases or duplicate interpretation. The composition
fixture drops the removed Grant location field. Positive control witnesses
acquire complete index and ledger bytes through the real public transaction
using the existing MemoryAuthority fixture; malformed controls and unknown-cap
cases mutate required original bytes and must still fail before projection. All
case intentions remain, including absent caps and huge integer ceilings. Later
immutable-byte replay decodes separately; once-only decoding is an
acquisition-transaction invariant. Full qualification will use six workers and
an executable tmpfs test root before the normal merge is committed.

Revision note, 2026-12-29. Normal-merge integration is qualified against scopes
06435041553feb36a2d0336fdd94ec18fbc6d969. All Make gates pass and 349 tests
pass with six workers and an executable tmpfs test root. The initial DF12
preference for a match statement in a new negative control was repaired before
qualification. SlipCover records 3078/3201 lines (96.16 percent), above the
unchanged 96.04 floor. Branch measurements remain unverified because of the
known pytest hook warning. CodeScene reports 10.00 on all eight selected files
and no delta issues against the exact scopes parent. No source or gate settings
were weakened. Net task code is 911/1200 lines in six files; guide changes are
39/180 lines and configuration remains unchanged. The final normal merge
preserves first parent 5c663b5 and second parent 0643504. Durable receipts are
in the leased composition-receipts sidecar; logs use
/tmp/*-jobsworth-3.2.2-typed-normal3.out and the XML is
/tmp/jobsworth-composition-coverage-typed-normal3.xml. Roadmap completion
remains unchecked pending the separately assigned occurrence and scanner
integration.

## PR 72 review repair

The review identified unverified propagation of group facts and known scope
exclusions. Test central and local targets together and distinguish explicit
group membership, non-membership and an absent group. Construct the group
variants by replacing the immutable context. A fifth fixture parameter would
break the repository's four-parameter limit.

All four malformed identity components originally leaked document errors. Share
the existing identifier grammar and raise a domain error without a document
path. The earlier admitted Grant contract retains timestamp strings for replay.
Replacing these fields with datetimes would break predecessor and dependent
public APIs. Instead a narrow admission adapter supplies a typed interval to
the guardrail comparison. Existing exact boundary tests continue to exercise
offsets and microsecond precision. All 46 focused tests passed after repair.

The review repair integrates published scopes at
254396a32397093294ed281e077532cf92e71a88 by ordinary merge. The clean merge
tree matched the preview before replay of the repair. Four isolated mutations
failed the intended assertions for scope exclusion, group membership, group
propagation and malformed withdrawal identifiers.

CodeScene flagged the first repair at mean complexity 4.11. A single
qualified-name match now composes the existing identifier grammar twice. This
removed the split, count constant and component loop. The final staged delta
reported no findings. Against 254396a, code and features total 987 net lines in
eight files, guides 45 in two and configuration zero.

The final local candidate passed formatting, lint, type checking, 472 tests,
audit, Markdown, Mermaid and release build. SlipCover measured 3611 of 3748
lines with the existing assertion rewrite warning. Zero recorded branches
cannot establish branch coverage. Logs use /tmp/j72r2-*.out. An isolated
overlay of the repaired modules on the merged scopes and cache trees passed 85
cache and mode tests at downstream 3d0b1b7. This checks compatibility without
modifying the downstream branch. Hosted results remain separate.

## PR 72 assessment 8208929812

The independent oracle now checks exact reasons for three central grants and
six local grants across two local namespaces. Reverse ledger, grant and
withdrawal ordering while varying permission. A separate witness changes only a
withdrawal namespace and retains an unrelated local package. Interchange six
and eight day caps around the same seven day grants. These limits are synthetic
and establish no production policy.

The two composition test modules passed 50 tests before and 52 after.
Coverage.py 7.18.1 in an isolated uv environment with branch measurement
enabled recorded 39 of 42 branches and 107 of 110 statements across
policy_composition, policy_authority and composition_admission. All three
misses are imports under TYPE_CHECKING. No exclusions or dependencies were
added. The updated task uses 1038 net code lines in eight files.

Integrate the scope test update b80156ee by verified ordinary merge. CodeScene
measured complexity ten in the first oracle. Enumerate the six local identities
independently with dict.fromkeys to remove two loops and avoid sharing the
fixture generation algorithm.

## PR 72 assessment 8209495475

Extend the namespace witness in place to cover two central grants with
identical subjects and distinct IDs alongside a local grant for an unrelated
package. Vary only the withdrawal namespace. Compare the full ordered triples
of qualified ID, original grant and reasons. Both survivors must retain their
subjects and have empty reasons in both runs. Preserve the existing related
local and duplicate withdrawal controls. Prove the witness fails without the
second central grant before completing the fixture.

The original two modules passed 52 tests. With the original single central
grant, the new assertion failed at the missing second central entry. Adding the
overlapping grant restored all 52 tests. Reusing the existing fixture and
namespace loop added four net lines. This task uses 1,042 net code lines in
eight files against `b80156ee`.

Tree `3ce3b06a72d0bf4a057b9ce70422693ed31567fe` passed staged CodeScene, all
nine Make gates and 482 tests. SlipCover replayed 482 tests and measured 3,668
of 3,808 lines (96.32%) including tests. It reported no branch data. The
separate focused Coverage.py run measured 107 of 110 statements and 39 of 42
branches across the same three composition modules. This receipt changes only
the plan. Hosted checks remain separate.

## Integrate scope parent 0c886c1

Preserve `986524a6cf31e93dbe517c4dcb5779512b3fc5b9` in a verified recovery
bundle and merge `0c886c17c84d23989049b0c970b971b5691de3c2` without rewriting
history. The staged merge matched trial
`ac569832569660e1a370c003a2de631230fcad6e`. Replaying the composition patch from
`b80156ee` with one line of context in an independent Git index produced the
identical tree.

The automatic merge in `policy_values.py` retained the parent's identifier
validation notes and the composition branch's shared `IDENTIFIER_PATTERN`. All
three composition modules, the support module, both test modules and the
feature retained their exact bytes. Only this plan changes after qualification.

Formatting, lint, type checking, audit, Markdown, Mermaid, staged CodeScene and
release build passed. All 495 tests passed, including 52 composition tests.
Local SlipCover replay passed 495 tests and measured 3,720 of 3,861 project
lines across `jobsworth`, `tests` and `scripts`. The unfiltered XML also
included 464 virtual environment files. A pytest branch hook warning prevents a
branch coverage claim for this replay.

The candidate wheel SHA-256 was
`2bfe70f5024bab871072d7edaf92d32b10249afcc750f3d133d9056070a611ef`. A fresh
CPython 3.14.7 installation with locked runtime dependencies passed dependency
checks and CLI help. All 19 installed modules matched the archive and source
bytes. Hosted checks on the merge and review remain separate.

## Revision. Prepare typed intervals before composition

The architecture review of `30c1bb5` exposed a dependency from guardrail
comparison to a timestamp adapter. Preserving replay strings was appropriate.
Calling the adapter inside the comparison left admission incomplete.

Keep the public `compose_policy` signature and the existing Grant and ledger
shapes. The façade first collects unique qualified identities and then prepares
every grant using the same timestamp codec as document admission. Reject
invalid direct grants as a composition error, including when no cap applies.
Preserve document error pointers for wire inputs. The internal `PreparedGrant`
binds origin, original evidence and typed duration. Scope and lifetime
evaluation now use the prepared inventory. No policy limits change.

The representation invariant is that each qualified key retains exactly its
original grant and origin. Subtracting validated UTC instants preserves the
elapsed duration across offsets. Comparing integral days, seconds and
microseconds avoids rounding and avoids constructing an overflowing duration
from an arbitrary cap. A focused test keeps the original grant fixed and varies
only the typed duration by one microsecond at the cap while the timestamp
parser is unavailable. A second test rejects an impossible direct review date.
The first test failed before the new interface existed. All 54 composition
tests then passed.

Independent review confirmed the original grant and public signature remain
intact. Clarify that the façade is the admission adapter. Return the UTC
instant already calculated by `policy_values.timestamp` instead of adding a
forwarding alias or a second timestamp grammar. The TOML adapter continues to
validate and retain the original strings. The previous interval adapter is
removed. Compared with `0c886c1`, this uses 1,144 net code and feature lines in
eight files, 52 guide lines and zero configuration changes.

Tree `c8360b1b45cf42bbd13243c4dba3d2f60941583d` passed formatting, lint, type
checking, 497 tests, audit, Markdown, Mermaid, staged CodeScene and release
build. SlipCover replayed 497 tests and measured 3,757 of 3,899 lines in
`jobsworth`, `tests` and `scripts`. The unfiltered XML also included 464
virtual environment files. The pytest hook warning leaves branches unverified.
A fresh CPython 3.14.7 installation with locked dependencies passed CLI help
and dependency checks. All 19 installed modules matched source and candidate
wheel bytes. The wheel SHA-256 was
`f9d8ad2c095fd76f053b8c1defe9d67da0ffdd8cf98a1d41a4ba6cb6e1b298d2`.

Separate downstream archive overlays removed the old adapter and supplied the
three revised runtime modules. The cache and mode selection passed 101 tests on
`4d4ea3701be0b979ff1db3fb3eca959026acf8b2`. The cache, interaction and evidence
selection passed 126 tests on `1daeff6811e4aa0fdaa8e1074125485f8cac3bf5`. These
overlapping selections establish local compatibility. Hosted review remains
separate. Only this plan changes after qualification.

## Revision. Demonstrate the public composition interface

The user documentation review on `ed35cde` requested an example and precise
failure semantics. Reuse an acquired snapshot and a validated local ledger. The
example decodes the remaining snapshot documents after the index, uses
`snapshot_guardrails` and the snapshot groups, and calls `compose_policy`.

Run the example against the installed candidate wheel from the preceding
revision with test dependencies available for fixture construction. The
existing in-memory transaction and local grant produced `local:FIX` with empty
reasons when allowed and `local_disabled` when denied. A malformed withdrawal
and an invalid direct review timestamp each raised `CompositionError`. Removing
the central ceiling raised `AuthorityError` with `invalid-index`. No release
boundary is implied by this example.
[Earlier review](https://github.com/leynos/jobsworth/pull/64#issuecomment-8202440883)
withdrew the inferred release pair. No previous release exists.

### Architecture review follow-up, 30 December 2026

The review of 4f9b26e found the developer guide sufficient but requested a
design-level description of the implemented composition boundary. Section 5 now
records where interval admission ends, why the original grant survives
preparation, and how an overlapping grant proceeds after a withdrawal. The
guide remains the single source for the calling convention. This change adds no
runtime behaviour, dependency or policy limit. Recheck formatting, Markdown,
spelling and diagrams before publication.

## Review reconciliation, 2026-12-30

The design now records the snapshot conversion boundary alongside composition.
`snapshot_guardrails` projects permission and both lifetime caps from an
acquired snapshot. It uses `authority_index.decode_index` on the original
authority bytes. Acquisition and immutable-byte replay share that codec.
Callers must select the central ledgers, groups and guardrails from that same
snapshot. Composition cannot enforce this association itself. This adds no
organization policy values. The reviewer confirmed the design description and
found no implementation defect. Hosted CI reported 497 tests. The
installed-wheel, mutation and downstream-overlay receipts listed earlier were
not independently available during that assessment. Branch coverage remains
unverified. Keep the roadmap item unchecked until its dependent scanner and
occurrence work is qualified.

### Lifetime property review, 30 December 2026

The earlier permutation oracle covered identity and withdrawal, while the
ceiling checks used fixed examples. The generated lifetime test now sets a
positive duration in integer microseconds before encoding each endpoint with
opposite offsets. The elapsed time must survive this representation change. For
each origin a configured limit is exceeded exactly when the original integer
exceeds the limit multiplied by 86,400,000,000. An absent ceiling contributes
no rejection. Swapping the limits exercises both origins with the same grant
interval. The test reuses the ledgers and context from the existing fixture
module and calls the public composition function.

With Hypothesis seed 128 the focused property passed. Replacing the private
duration comparison in an isolated Python process with inclusive rejection
failed at exactly one day. Dropping microseconds failed one microsecond later.
Both mutations were process-local and left production code untouched. The
change adds 42 test lines, taking code and features to 1,186 net lines in eight
files against 0c886c1. No budget increase is needed.

The local gates passed on formatted tree
`f659040416a239f43f2e6428e6829c7f793f9bba`. Both runs passed 498 tests.
SlipCover measured 3,784 of 3,928 tracked lines including tests, excluding the
unmeasured vendored `scripts/uv_gate.py`. Branch coverage remains unverified.
Staged CodeScene reported no issues. These checks exercise caller-supplied
limits and establish no policy defaults.

## Integrate predecessor a8ae480

Preserve both the immutable index checks and the composition contract in the
design. The preceding isolated replay passed all 118 scope and composition
cases. Compare the merged runtime and tests to tree 951675ca before qualifying
the full merge.

The merged runtime and tests matched the isolated scope preview exactly. All
ten Make gates including build-release and staged CodeScene passed. The
six-worker run and SlipCover replay each passed 649 cases. SlipCover measured
4,151 of 4,317 tracked lines including tests and excluding scripts/uv_gate.py.
Branch coverage remains unverified. All 19 installed modules matched on CPython
3.14.7 and 267 installed cases passed. The wheel SHA-256 was
`9a408722d9f20f3b17654ef1a5e9b75a5050503a7c0037c7b32727c92ff73d47`.

## Integrate the landed scope matcher

The authority and scope squashes changed the merge base. The landed scope tree
at `67179a1` equals `f172c68`. The original common ancestor was `a8ae480`. The
clean merge of the original heads produced tree
`16f45028ef492fc24833e65c1cc6360b2b12dcd0`. The original and restacked patches
matched apart from guide blob identifiers and line offsets. Both stable patch
identifiers were `d44f669813f96c0a38c1263c7fa05ff8b56a44c0`.

The first combined test run passed 677 tests and failed three. The new guide
loader rejects unmarked fences, including the composition program. Two
additional tests reproduced that failure and passed after marking the example.
Exercise the actual program with both local permission settings.

The prior candidate used 1,186 of 1,200 code lines. Under the owner's standing
instruction double the allowance to 2,400. Retain the eight code files and
reuse the marker reader, local grant and acquired snapshot. The standard
library runs the published program unchanged. This avoids a second Markdown
parser, a second fixture and a copied version of the example. Retain the
existing guide checks and test their original failure paths.

The initial guide runner failed under SlipCover. Load the temporary example
with the standard import machinery and supply both inputs in its namespace.
This also fixes the unused attribute reported by Vulture for the first
module-based version.

Tree `9f28ff68c881f6819f612bd7ae67e3046b11aa28` passed formatting, lint, type
checking, audit, Markdown, spelling, Mermaid and release build checks.
CodeScene found no issues. Both test runs passed 682 cases. SlipCover emitted a
pytest rewrite warning and recorded 4,298 of 4,465 tracked lines in its report,
excluding the unreported vendored gate. The CPython 3.14.7 wheel matched all 19
modules. All 164 installed composition, scope and lifecycle tests passed,
including both guide examples with different permissions. The wheel SHA-256 was
`9a408722d9f20f3b17654ef1a5e9b75a5050503a7c0037c7b32727c92ff73d47`.

## Central grants in the published example

The assessment of `2d0b440` noted that the guide test supplied two empty
central ledgers. It proved that the program decodes them, without showing that
a central grant survives. The published program now also runs against a
snapshot whose second ledger holds the shared grant fixture. The result must
keep that grant beside the local one, excluded by its group and its 31-day
lifetime under the snapshot's own controls. Omitting the central ledgers from
the composed input fails the new test. The program and production code are
unchanged.
