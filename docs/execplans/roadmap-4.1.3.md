# Admit a bounded Bun text inventory (4.1.3)

Status: Integrated with the JavaScript profiles. Integrated baseline qualified
locally.

## Purpose / big picture

Given one root package.json and Bun text lock, explain runtime and development
reachability without executing the consumer. Preserve exact package slots,
versions and source evidence. Report unknown evidence separately.

## Constraints

Follow ADR 0001, design sections 2 to 4, and G4 to G6. Base d1cc2b0
([task 4.1.2](https://github.com/leynos/jobsworth/pull/80)). Scanner
comparison remains outstanding. No scanner, CLI, installation, remote
expansion, consumer edits, ignore translation or grants. No runtime dependency
changes. Do not mark the roadmap complete.

## Tolerances (exception triggers)

Allow 1,900 net code lines and 32 non-plan files under the standing owner
direction. Revision 20 records the development dependency and file limit
change. Escalate any further dependency change.

## Risks

Bun JSON permits trailing commas. Reject duplicate keys, malformed tuples,
unsupported generations, binary locks and ambiguous workspace ownership. Check
root declarations, overrides and patch declarations against the lock. A blank
registry or missing patch bytes cannot establish resolved source.

## Progress

- [x] 2026-12-29. Inspect pinned inputs and dependencies.
- [x] Challenge and publish plan checkpoint.
- [x] Implement and qualify inventory locally.

## Surprises & discoveries

Simulacat Core a3acf2dcafd956bc4406ba266b27f4c977e9e56b declares Bun 1.3.11,
generation 1, overrides and a typedoc patch. The supplied pair lacks patch
bytes. The repository layout guide is absent.

## Decision log

Keep a pure bytes adapter and immutable inventory in jobsworth. Report gaps
without dropping known packages. Support a single root and fail explicitly on
additional workspaces. Keep omitted patch identity unresolved.

## Outcomes & retrospective

The inventory retains both consumer gaps. Consumer controls are unchanged.

## Verification plan

Assume immutable supplied bytes. For each root class, traverse dependency edges
to a fixed point using the nearest matching slot. Each visited slot is
processed once per class, so cycles terminate. Union retains shared classes.
Every absent required edge yields a gap. Test this against a small independent
reachability oracle. Preserve unclassified slots. Reordering keys must not
change classification. Probe changed declarations, overrides, generation,
binary input, source and tuple shape. Compare direct roots and inventory counts
on the pinned pair, recording both input digests.

## Milestones and plateaus

Publish this plan, then one inventory milestone with tests and guides.

## Concrete steps

Write failing pytest and pytest-bdd cases under tests. Implement in
jobsworth/bun_profile.py and focused sibling modules. Update the design and
developer and user guides. Run make fmt, make check-fmt, make lint, make
typecheck, make test, make audit, make markdownlint and make nixie
sequentially. Inspect raw DF12, CodeScene and line coverage receipts.

## Validation and acceptance

Demand exact admitted identities and failure reasons, independent shared and
development-only witnesses, deterministic replay and non-empty real inventory.
Do not infer scanner coverage or grant eligibility.

## Idempotence and recovery

Repeat offline from identical bytes. Revert the milestone to restore the
predecessor. No external consumer state changes.

## Revision note

Initial independent profile plan for roadmap 4.1.3.

## Context and orientation

The design table separates text locks from unsupported binary locks. Early
inspection found 676 four-field registry tuples, each with a blank registry and
SHA-512 integrity. Preserve their metadata without inventing identities.

## Conformance basis

The documentation contents index, design sections 2 to 4, accepted ADR 0001,
and roadmap 4.1.3 constrain this feature. CodeGraph found no Bun inventory
implementation in the session index. No new architectural provider is needed.

## Plan of work

First prove the pinned manifest and lock pair can be read offline. Next
establish rejection tests and independent graph witnesses before filling in the
decoder, classifier and public profile. Finish with documented limitations and
the actual replay counts.

## Artefacts and notes

SHA-256 of package.json and bun.lock respectively at the pinned revision:

```text
7ca3fb6dd9f25b0cb44dc1d4ad41cd969d85a8c0769a0b1afe81ed42f82b49c2
18c6504fb05b5f18186d3af24893ae7a0c95ff3ca235877ce5f028e0bcf1024b
```

## Interfaces and dependencies

Expose a pure inventory function with the lock name, both byte strings and
optional patch bytes by exact relative path. The result holds sorted immutable
slots, patch digests and diagnostics. No ambient registry, file system or time
is consulted. Test missing and changed patch bytes independently. Trust the
standard JSON decoder and existing semantic-version dependency. Finite graph
oracles and property tests exercise this Python-only boundary without adding a
Rust build step.

## Revision note 2

Review requires exact root slots and nearest declared ancestor slots by full
path, never a global name search. Reject duplicate keys, multiple workspace
records or manifest workspaces, binary input, invalid tuples, mismatched
declarations and unsupported generations with distinct diagnostics and no
slots. Preserve slots on missing edges, patch, source or override evidence.
Bound each document to 8 MiB, depth 48, 200,000 values and 10,000 slots. Limit
the supplied patch set to 8 MiB. Check effective override versions and patch
slot uniqueness. Require non-empty direct runtime and development classes on
the pilot. Exercise three-node graphs with separate dev-only and shared
witnesses. Remove the development traversal as a negative control. Run uv run
--locked pytest tests/test_bun_profile.py and expect all cases to pass after
the red baseline. The proposed tests/features/bun.feature scenario checks a
runtime and development root sharing a dependency.

## Revision note 3

The plan checkpoint d5c8d84 passed all documentation gates. The initial test
failed to import the absent module. A later negative case caught incorrect
treatment of an omitted optional peer. All 20 focused tests then passed.

The actual manifest name simulacat-core differs from the lock root
@simulacrum/github-api-simulator. Their dependency, development, patch and
override declarations otherwise agree. Preserve the observed inventory with
root-name and unknown-registry gaps. Of 676 slots, 113 are runtime-only, 524
development-only and 39 shared. The 23 absent peer edges are explicitly
optional. Supplying patches/typedoc@0.28.20.patch at the same revision binds
the exact digest below. Omission adds a patch gap. Changing bytes changes the
recorded digest.

```text
0ea89c8f6b9291b1492e508788ad748ca13fd42bc1eb740d562ae790b4ecea29
```

## Revision note 4

The independent pilot oracle selected the longest existing slot prefix and
iterated set union to a fixed point. Its exact paths from eight runtime and 19
development declarations agreed with both traversals. Replacing just the
manifest name in memory removed only the root-name gap. Removing the
development traversal in a disposable copy failed the shared scenario on b.
Single-class and empty-root tests distinguish intentional omission from vacuous
success. This profile covers all locked platform variants and makes no claim
about the installed platform.

The full local sequence passed 477 tests with six workers and private
memory-backed test inputs, including 28 profile tests. Both Pylint passes
scored 10.00. The staged CodeScene delta is clear after extracting child
resolution and simplifying the independent Boolean closure. SlipCover 1.1.0
recorded 4,892 of 5,089 lines (96.13 percent), above the 96.04 percent floor.
Its pytest hook warning leaves branch coverage unverified. Qualification covers
816 net code and feature lines across five files. Raw logs and replay scripts
are in the leased marathon-5037/bun-profile evidence area. Hosted checks, task
4.1.2 integration and scanner comparison remain outstanding.

## Revision note 5

Review 8202689349 on #77 exposed four inventory defects. Nine regression cases
failed before the repair. Reconcile flat manifest resolutions against lock
overrides and reject simultaneous declarations. Reconcile explicit root
optional peer metadata before traversal. Reuse hostname validation to keep
invalid registry hosts unknown. Preserve sorted owner and dependency pairs for
every missing edge. Resolve slots once so shared walks cannot duplicate or
erase edge diagnostics. All 37 focused cases pass. Requalify the complete
candidate with two workers and repeat the independent consumer oracle.

## Revision note 6

The first full repair missed the line coverage floor with 5,010 of 5,219 lines.
Add tests for scoped parent lookup, invalid peer requests and whitespace before
a final comma. The final candidate passes all 40 focused tests and 489 full
tests with two workers. All Make gates passed. Both Pylint passes scored 10.00.
The staged CodeScene delta is clear. SlipCover 1.1.0 covered 5,043 of 5,248
lines (96.09 percent). Branch coverage remains unverified because of the pytest
hook warning.

Independent single mutations removed resolution mapping, optional peer
handling, hostname validation and missing-edge ownership. Each failed its
specific regression. The pinned pilot replay and independent oracle produced
the same classifications, digest and evidence gaps as before the repair. The
full change against cb6e745 uses 1,098 code and feature lines and nine non-plan
files. Hosted review and profile integration remain pending.

## Revision note 7

Review 8203111352 identified package URL and registry conflation. The Testing
check in 8202586450 also requested admission guard witnesses. Six new cases
failed before repair, including the origin and tarball controls. Keep exact URL
text out of the default record representation and expose it as package_url.
Leave registry empty regardless of URL syntax. Independent registry evidence
remains outside this inventory. Reject overlong slot paths with the same limit
diagnostic as other excessive inputs.

Bun 1.4.4 locally accepted three static fixtures with empty, HTTPS origin and
tarball URL fields. The commands bun pm hash-string and bun pm ls --all
reported identical package name and version evidence. Network tracing showed no
connect calls. This observation neither identifies a registry nor qualifies Bun
1.3.11. No package installation or consumer execution occurred.

## Revision note 8

All six Testing groups now have concrete witnesses. The added cases cover
unscoped and scoped identity mismatches, malformed names, patch traversal and
ambiguity, package URL preservation and private representation, peer metadata
and exact versus excessive resource limits. Exercise 10,000 slots, 512 path
characters, 100,000 edges, 200,000 values and 8 MiB each of input and patch
data. Each limit also has an over-by-one case.

The 16 isolated mutations each failed at least one targeted assertion. They
remove identity or name checks, patch path or uniqueness checks, source URL
preservation, privacy or registry separation, six size checks and three peer
metadata checks. The pinned inventory and independent pilot oracle replayed
without changing the prior 676 paths or evidence gaps.

One run measured 5,128 of 5,343 lines below the required floor. Consolidate
repeated rejection assertions and verify absence of partial slots and edge
diagnostics. The resulting 1,233 code and feature lines across six files pass
the full sequence with two workers. All 509 tests pass, including 60 profile
tests. Both Pylint passes scored 10.00. The staged CodeScene check is clear.
SlipCover recorded 5,134 of 5,339 lines (96.16 percent). Its pytest hook
warning leaves branch coverage unverified. Hosted review and 4.1.2 integration
remain outstanding.

## Revision note 9

Assessment 8203460886 and the refreshed Testing check on 0113351 require
distinguishing optional dependencies from uncertain package peers. Five
regressions failed before repair. The root manifest takes precedence over lock
markers. Explicit false means required. Absence of an optional-only dependency
is permitted. Preserve present dependencies independently of optionality.
Report unresolved lock-only peer markers as uncertain with owner-specific
evidence. Reversed package order and undeclared patch inputs exercise replay
and admission independently.

This supersedes revision 3's interpretation of the pilot. The 23 absent
lock-marked peer edges cannot be proved optional from these inputs. The
independent path oracle now verifies every uncertain owner and name. The other
two gaps and all 676 class assignments are unchanged.

## Revision note 10

The final two-worker sequence passed all Make gates with 516 tests, including
67 focused Bun cases. Eleven isolated mutations failed their specific tests.
They removed root or package optional dependency handling, changed omission or
precedence, skipped a present optional peer, suppressed uncertainty, overrode
explicit false, rejected unresolved required root peers, accepted undeclared
patches or retained insertion order. Shared test declarations and the existing
entry builder removed duplicate setup. Both Pylint passes scored 10.00 and the
staged CodeScene delta is clear. SlipCover 1.1.0 recorded 5,205 of 5,412 lines
(96.18 percent). Its pytest hook warning leaves branch coverage unverified. The
change uses 1,334 code and feature lines across six files. Hosted checks and
4.1.2 integration remain outstanding.

## Revision note 11

Assessment 8207487801 on f5ddcf2 identified an empty-map comparison and two
zero-resolution paths. All three failed before repair. Compare missing groups
as empty maps, validate declarations before considering the filtered root sets,
and allow the existing graph walk to emit missing edges on empty slot maps.
Reuse its diagnostic collection even when optional omissions leave only
unclassified slots. The positive controls retain a required missing root and an
unrelated slot with its own missing edge. Malformed declarations still fail.
Generated JSON documents exercise key permutations, quoted punctuation, nested
scoped lookup and invalid slot spellings. The user guide includes the public
byte adapter.

## Revision note 12

The two-worker Make sequence passed all eight gates, including 521 tests.
Staged CodeScene was clear. Six isolated changes failed the intended tests,
including removal of the invalid slot insertion. The pinned Simulacat replay
retained 113 runtime-only, 524 development-only and 39 shared slots, plus 23
unresolved peers with uncertain optionality. This revision uses 1,467 net code
and feature lines across seven files and ten non-plan files in all.

An initial instrumented run exceeded the inherited document refresh deadline.
Worker-based instrumentation yielded empty XML and was discarded. Two serial
attempts also exceeded the 200 ms deadline under contention. One example took
267 ms and then 76 ms on replay. The isolated property passed with its saved
examples. The final serial SlipCover 1.1.0 replay placed document refresh first
with private temporary storage and unchanged deadlines. Sorted collection
identifiers matched the default order's multiset of 521 tests. All 521 passed,
covering 5,294 of 5,504 lines (96.18 percent), excluding only the virtual
environment. Branch coverage remains unverified. Receipts are under
`bun-profile/empty` in the leased evidence directory. Hosted review and full
ecosystem integration remain outstanding.

## Revision note 13

Review of 66693eb identified five unguarded admission cases. Reuse the existing
lock and tuple parameter tables, graph fixture and patch test. Independent
copies removed each of six checks in turn. Unknown lock keys, unknown workspace
fields, undeclared optional peers, non-string root names and empty root names
each produced exactly one regression. A sixth mutation accepted zero-byte
patches. That fixture already lacks registry identity, so its exact expected
gaps are `patch` and `unknown-registry`. No patch digest is available. The
malformed declaration cases publish no slots.

The pinned Simulacat replay again matched the independent closure across all
676 slots. There were 113 runtime-only, 524 development-only and 39 shared
slots, plus 23 uncertain peers. The root-name mismatch and unknown registry
remain visible. The supplied patch digest changed when its bytes changed. This
is inventory evidence only.

All 77 focused cases passed. The one-worker test suite passed 526 cases. The
local lint gate failed on duplication. Staged CodeScene was clear. The separate
SlipCover run passed 526 tests and measured 5,307 of 5,517 lines (96.19
percent). Branch coverage remains unverified. The change uses 1,483 net code
and feature lines across seven files and ten non-plan files in all. The leased
`bun-recheck` receipts include the isolated mutations and the pilot replay.

## Revision note 14

The initial summary overstated the local result. The raw local lint log for
383ebfd and
[hosted run 52670821171](https://github.com/leynos/jobsworth/actions/runs/52670821171)
both reported the same repeated operation and assertions. The hosted checkout
was 2e2b0e0, merging head 383ebfd into b571fdf. A local merge-tree calculation
reproduced its tree 99daefb1. Both trees contained the same test blob 88e4bc7.

The lock, tuple and malformed-name tests now share one document rejection
helper. It also checks that no missing-edge or uncertain-peer observations
escape rejection. The 77 focused cases passed and each of the six isolated
guard removals still failed its intended case. No suppression was added.

The repair passed all eight sequential Make gates. The lint log explicitly
records the Nose 0.20.0 duplication pass. Staged CodeScene was clear. Both the
one-worker test run and the separate coverage run passed 526 cases. SlipCover
measured 5,304 of 5,514 lines (96.19 percent). Branch coverage remains
unverified. The revised total is 1,482 net code and feature lines.

## Revision note 15

At 823bd0d the hosted lint and test run 52672793389, workflow validation
52672793293 and CodeScene check 9117046 passed. These checks cover that head
only.

The matching transitive override case failed before this repair. A literal
comparison incorrectly reported an override gap for 1.0.0 under ^1.0.0. Reusing
the direct request matcher for every affected slot avoids a second range
implementation. The opposite range ^2.0.0 still reports the gap.

Move tuple validation and semantic version matching to bun_records. Keep
bun_profile as the byte adapter so existing callers retain the same entry
point, gap codes and immutable observations. It passes only records and two
sets of root names into bun_graph. Parsing failures stay in the adapters. A
second set of domain error codes would duplicate this translation without
adding information to the traversal. Module documentation now names each entry
point and its collaborators.

Exercise the published Python fence with both an optional and a required absent
package. The shared test loader enforces one immediately marked Python example
in this section. The pinned Simulacat replay again reproduced all 676 slots and
23 uncertain peers. The
[Wildside shadow](https://github.com/leynos/jobsworth/pull/91) reports
configVersion 0. No new generation is admitted. Branch coverage remains
unverified.

Use explicit edge optionality and an absent registry in graph records. The
adapter projects these to the original public slot fields. This also removes
recursive dataclass copying. The existing typed InvalidBunError separates
admission failures before the public wrapper maps them into the documented
inventory result. The filename check remains in that wrapper. The graph
requires no decoder port because its inputs are already decoded.

The shared Package fields remove repeated identity and private URL handling
from the graph record and public slot. One table covers exact pins and ranges.
The Nose duplication gate passed without exceptions. The graph-only probe
traversed a cycle and all three edge states without importing either adapter or
the semantic version library. All six isolated guard removals still failed the
intended checks. The independent replay matched the earlier counts and patch
digests byte for byte. The 86 Bun cases and the 535-case one-worker run passed,
along with lint, type checking and the dependency audit. The change uses 1,680
code and feature lines and 12 non-plan files against cb6e745.

## Revision note 16

The 535-case serial SlipCover run on 242035a missed a collection failure in the
worker process. With SlipCover 1.1.0, branch instrumentation and pytest xdist,
importing the frozen runpy module triggered an AttributeError for
get_resource_reader. The same six guide cases reproduced the failure on this
branch independently of the integration in pull request 82.

Load the exact extracted script with the standard library source loader in a
fresh module for each invocation. Both the integration and behavioural examples
still execute and assert the printed diagnostics. All six cases passed under
the same coverage command with one automatic worker. No instrumentation,
discovery or coverage exclusion changed. SlipCover warns that the pytest branch
hook cannot be activated. Branch coverage remains unverified.

## Revision note 17

On 30 December 2026 merge the task 4.1.2 parent into 90bb34d. Keep each adapter
and its own guide sections. The shared package now includes Python, npm, pnpm
and Bun. Reuse the locked dependencies from the parent. Bun still requires a
single root and retains its own optional peer diagnostics.

Verify all three archived Simulacat Core input digests before replay. Compare
sorted JSON serializations of both complete inventory records against 90bb34d.
All 676 slots matched with and without the supplied patch. The SHA-256 digests
began with 89556e170b0a and a0e29643b58c respectively. Only the missing patch
diagnostic changed between the cases. Root name, uncertain peer and registry
gaps remain. No consumer code ran and no exception changed.

The first integrated lint run detected duplicate key handling in the two
JavaScript decoders. Promote the existing pair hook in js_wire and translate
its error to the Bun diagnostic. This removes the second implementation without
a suppression or a new dependency. Retain the distinct byte limits, trailing
comma rules and graph semantics.

## Revision note 18

The integrated tree at 47000ca, unchanged by the CI trigger 08262fa, passed
formatting, format checks, lint, type checking, tests, audit, spelling,
Markdown lint and Nixie. CodeScene found no issues. Both the standard and
SlipCover runs passed 685 cases. SlipCover reported 7,012 of 7,292 lines
including tests. Branch coverage remains unverified.

Preserve the six nested duplicate cases and six distinct key controls in
`tests/test_js_document_keys.py`. One matrix supplies the same dependency map
to the three public readers, changing only the second key and version. Both
equal and conflicting versions must reject a repeated name. Distinct names must
retain both values. All twelve focused cases passed. The earlier gate counts
describe the integrated baseline before these new tests.

Removing only the pair count check in an isolated archive failed all six
repeated key cases and passed all six distinct key controls. Restoring the
shared reader passed all twelve cases.

With the permanent matrix, all nine Make gates passed. The ordinary and
instrumented runs each passed 697 tests. SlipCover 1.1.0 recorded 7,038 of
7,321 lines including tests. Branch coverage remains unverified. The change
uses 1,732 net code and feature lines and 14 non-plan files against d1cc2b0.

## Revision note 19

Retain the decoder matrix, including the pnpm YAML lock reader. Exercise JSON
package manifests independently through inventory, admit_npm and admit_pnpm.
Reuse the existing lock builders and include a valid sibling dependency in each
control. Prepend an equal or conflicting declaration so that a decoder silently
keeping the last value would still see a valid manifest. Require the exact
profile diagnostic and no partial rows or slots. Both the original twelve
controls and the six new paired cases passed in the focused run.

Removing the duplicate key guard in an isolated archive failed all six public
entry cases. Restoring it passed all six. On formatted tree
`784b13f262ac84648f26b4fc67f8c394ba330e09`, all nine Make gates and CodeScene
passed. Both ordinary and instrumented runs passed 703 tests. SlipCover
measured 7,080 of 7,367 lines across 79 tracked files including tests. Branch
coverage remains unverified. The change uses 1,790 net code and feature lines
and 14 non-plan files against d1cc2b0.

## Revision note 20

The owner requested focused Syrupy contracts. The independent Bun parent lacks
the version used in pull request 78. Reuse its development requirement and lock
Syrupy 8.0.2. The manifest, lock and snapshot bring the change to 17 non-plan
files, exceeding 16. Apply the standing direction to double the file allowance
to 32. Keep the 1,900 line ceiling. Reuse the shared package scenario, semantic
assertions and pytest fixture. No new test module, helper, serializer or
runtime dependency is needed. The projection uses slot paths and records both
classes, edges and gap evidence. Omit URLs, versions, registries, integrity
strings and patch digests.

Install wheel
`79e37c1f498dbed2422cce25f57dab8b43e3f55bb6c5614d1ade2f35d346c011` with the
locked development group in a fresh offline CPython 3.14.7 environment. All 36
installed modules matched. The wheel metadata excludes Syrupy. All 101 selected
tests passed outside the source tree, including the new snapshot. Seven
separate duplicate probes confirmed empty results and exact diagnostics across
manifests, locks and the pnpm workspace file. No release endpoints or migration
claims follow from these checks.

The formatted candidate at `d14e99e88cc33c6a89d8efec200ace82d40a1cd1` passed
all nine Make gates and CodeScene. Both runs passed 703 tests and one snapshot.
SlipCover measured 7,091 of 7,378 tracked lines including tests and excluding
the vendored scripts/uv_gate.py. Branch coverage remains unverified. Replaying
all 101 installed cases on the formatted candidate passed. Omitting edges from
the projection alone failed the snapshot in isolation. Restoring the projection
passed. The full change uses 1,856 net lines including code, features, snapshot
and configuration.

## Revision note 21

All 41 original reconciliation tests passed in three separate archives after
removing one guard at a time. Exercise patch declarations present on only one
side, a present peer marked optional only by the lock and a manifest that
declares workspaces against the otherwise valid root. Reuse the lock builder
for patch fixtures and the atomic rejection assertion for malformed identity
and peer metadata. Check that uncertain peers cannot escape rejection either.

On the revised tests, removing patch equality failed both one-sided cases.
Removing the upper bound on optional peers failed the present peer case.
Removing the manifest workspace check failed the root declaration case. Each
remaining reconciliation case passed under the corresponding mutation. The
unmodified adapter passed all 90 Bun tests and the snapshot. No limit increase
or runtime change was needed.

The type checker rejected string-valued options flowing into the patch byte
argument. Making that argument positional-only and supplying the declared patch
bytes removed the ambiguity. The revised 90 cases and snapshot passed against
the installed wheel. The three guard removals produced two, one and one
failures respectively across that suite. All nine Make gates and staged
CodeScene passed. Both runs passed 705 tests and the snapshot. SlipCover
measured 7,091 of 7,378 tracked lines including tests, excluding the unmeasured
vendored script. Branch coverage remains unverified.

## Integrate shared JavaScript value and ownership modules

Merge #80 at de3016f into 73842da. Preserve the shared unique_pairs entry
point, the updated workspace boundaries and the Bun replay instructions. The
integrated adapter passed all 90 Bun tests and its snapshot. The Bun runtime
modules are unchanged. Recheck both the shared decoder and the installed wheel
before publishing the merge.

All ten Make gates including build-release and staged CodeScene passed. Both
runs passed 742 cases and one snapshot. SlipCover measured 7,310 of 7,609
tracked lines including tests, excluding scripts/uv_gate.py. Branch coverage
remains unverified. The first installed replay omitted the guide and six
example tests failed. Including the same archived documentation made all 219
installed JavaScript and Bun cases and one snapshot pass. All 39 modules
matched. The CPython 3.14.7 wheel SHA-256 was
`c23c7c0c0bdcd6050ad907efadb8d83cb4cfed3d90a2cd7b2ca29bc5e851ed03`.

After verifying all three Simulacat input hashes the installed wheel again
reported 676 slots in each case. Sorted JSON from dataclasses.asdict using
default separators produced SHA-256
`89556e170b0a18ab10a1b33c98e9e2e04c3fabf989c06965a0fed130bb170375` with patch
bytes and `a0e29643b58c8166382141c77fe272a03c1956e20ee7b7b80460113c0501ea59`
without them. Only the patch gap changed. Root name, uncertain peer and unknown
registry gaps still prevent complete coverage.

## Parent integration on 30 December 2026

Merge JavaScript admission revision `a6a2e20` into `8195de0`. Preserve the
shared decoder's parameter and return documentation and the Bun note about
duplicate keys. The only decoder difference from the parent is that note. Weave
checked 21 files against the merge stages.

The integration at `032dbfa` passed the sequential Make gates, release build
and staged CodeScene check. Both runs passed 743 tests and one snapshot.
SlipCover measured 7,313 of 7,612 tracked lines with the existing rewrite
warning. Branch coverage remains unverified. Hosted lint-test, act-validation
and CodeScene passed. CodeRabbit and Sourcery skipped their review checks.

## Patch identity follow-up

[Assessment 8218946980](https://github.com/leynos/jobsworth/pull/77#issuecomment-8218946980)
requested three independent checks. The two original patch test modules each
use all 400 lines. Keep their empty and ambiguous cases unchanged. Reuse the
Bun properties module's integrity fixture and the public inventory adapter. The
only varying input is the locked version of package `a`. With a matching
version its slot must carry the SHA-256 digest of the entire patch. With
version 2.0.0 the declaration for 1.0.0 must leave a patch gap and no digest.
Neither sibling may carry a digest in either case.

The first fixture omitted the required root name and reached manifest rejection
instead of patch binding. After supplying the name, 92 Bun tests and one
snapshot passed. Three isolated mutations each failed one new case. Matching
only the name failed the version change. Substituting SHA-512 and copying the
digest to siblings each failed the matching case. The tests add 34 lines,
bringing the total against `a6a2e20` to 1,891 net code, fixture and
configuration lines in 17 non-plan files. No runtime change was needed.

Tree `335bfee1024b093027f8347365df90e80d07969e` passed the local gates, release
build and staged CodeScene. Both runs passed 745 tests. SlipCover measured
7,340 of 7,640 tracked lines with the existing rewrite warning. All 39
installed module digests matched. The first replay omitted the users' guide,
failing six example cases. Adding the guide from the same tree gave 92 passing
Bun cases and one snapshot against the unchanged wheel with SHA-256
`1687b733ad9d42db6c6a4ed820bffa33654ba48c0dfaeffcdb821f1caa5976b7`.
