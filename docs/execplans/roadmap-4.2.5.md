# Attribute supplied GitHub Actions checks (4.2.5)

Status is owner-authorized for the supplied evidence milestone. Keep roadmap
acceptance open until pinned native reports are qualified.

## Purpose and conformance basis

[Task 4.2.5](../roadmap.md) depends on 4.2.3 (#71, bbc180b). Stack on 4.2.4 for
shared profile admission. Follow the workflow target in
[the design](../jobsworth-design.md), G4 and G5 in the
[terms of reference](../terms-of-reference.md) and
[ADR 0001](../adrs/adr-0001-scanner-and-policy-boundary.md). A maintainer can
tell whether supplied records account for each required workflow and rule.

## Constraints

Keep the domain pure. Do not execute or parse workflows, fetch remote
definitions, assess action dependencies or change a required gate. No new
dependencies or alternative coverage, digest or discovery implementation. Use
an independently declared inventory. A failed rule can establish execution
without granting acceptance. A skipped or rejected workflow cannot.

## Tolerances (exception triggers)

Allow 500 net code and fixture lines and eight non-plan files. Record reuse and
scope mitigation before applying any owner-authorized doubling. Stop on a new
dependency, incompatible contract or need for privileged credentials.

## Risks

A report-derived inventory loses silently dropped files. Require independent
expectations. A reusable definition remains local input even when its caller is
absent. The producer must supply complete bytes and schema outcomes.

## Progress

- [x] 2026-12-30 03:23 UTC. Reconcile #71, #84 and #82 with the design.
- [x] 2026-12-30 03:26 UTC. Incorporate domain and architecture review.
- [x] 2026-12-30 03:31 UTC. Implement the profile and exercise adverse
  evidence against an isolated staged preview of 4.2.4.
- [x] 2026-12-30 03:38 UTC. Integrate the 4.2.4 implementation and update both
      guides.
- [x] 2026-12-30 03:46 UTC. Replay gates and record candidate receipts.

## Surprises and discoveries

Discovery in #82 independently classifies direct workflow candidates. Keep that
filesystem concern separate from validating a declared target.

## Decision log

Add jobsworth.workflow_profile.reconcile_workflows(request) over 4.2.4
ProfileInput and reconcile_profile. Fix github-actions-v1, the exact root
.github/workflows and workflow-configuration capability. Accept direct
canonical lower-case .yml and .yaml inputs only. Reject the ambiguous
pnpm-lock.yaml dependency file. Share attribution and 4.2.2 pair
reconciliation. Require SourceFile.admitted to attest schema admission. A
reported schema rejection defeats even passing records. Preserve pointers.

## Plan of work

For EP-M1, implement the pure wrapper in `jobsworth/workflow_profile.py`,
exercise `tests/test_workflow_profile.py`, document assumptions and a worked
example in both guides and publish the replay receipts together. The observable
outcome is a private profile result with retained evidence and a completeness
flag. No CLI change or native coverage claim follows.

## Verification plan

Given typed evidence, check each declared path against the exact directory,
profile and capability before attributing supplied records. No normalization
may turn a different file into that name. Each required file has a selected
rule. Completeness requires that every required coordinate executed exactly
once and all evidence was admitted. Since removing a required coordinate leaves
its expectation unchanged, omission always defeats completeness.

Exercise ordinary and reusable local definitions in both extensions through the
shared public boundary. Include nested, wrong-root, malformed, missing,
duplicate, skipped, explicitly rejected and silently omitted cases. Vary path
and outcome independently with Hypothesis. Use pytest-bdd for the mixed
workflow case. Check mutation sensitivity by removing a path check and
discarding rejection evidence independently. Verify changed bytes against the
existing comparison without implementing another digest. Require a
caller-bounded Cartesian product of declared files and rules.

Expert challenge added a decoded target, capability swap, mixed-case suffix,
lockfile collision and nested same-name cases. Reject an inconsistent capture
digest separately from recomputing a changed file digest. Pair coverage can be
clear while the reusable definition fails schema admission. Keep the unrelated
ordinary failure attributable. Test omission despite a passing neighbour.
Schema admission is a caller attestation, with no YAML recognition.

A separate formal proof engine would duplicate the small ownership check. Use
generated path equivalence and concrete fault injections as independent checks
of the invariants above. No compiler dependency is justified.

Run the following sequentially on CPython 3.14.

```sh
make fmt
make check-fmt
make lint
make typecheck
make test PYTEST_XDIST_WORKERS=2
make audit
make markdownlint
make nixie
make build-release
cs delta --staged --error-on-warnings
```

Replay complete and incomplete cases from the installed wheel. Distinguish line
coverage from branch instrumentation. Keep logs in the leased workflow425
evidence area. Record hosted checks separately. The plan checkpoint uses the
documentation gates.

## Recovery

Revert only this feature commit to restore predecessor behaviour. Retry failed
checks after diagnosis. Do not discard other worktrees or publish a native
qualification claim from these tests.

## Outcomes and retrospective

EP-M1 passed the local checks below. Native qualification remains open.

## Revision note

Two reviewers requested independent witnesses for path collisions, schema
attestation, capability and changed content. These are included above and must
pass before publishing implementation results. The fixed capability argument to
the shared reconciler prevents accidental use of the playbook contract.

## Revision note 2

The isolated 4.2.4 preview passed eleven workflow tests. Removing direct parent
ownership admitted a nested file. Overriding schema admission to true
incorrectly cleared a reusable definition alongside an ordinary failure. The
property and behaviour tests detected the respective changes. Focused CodeScene
gave both Python files 10.00. These results concern a staged preview. Repeat
the checks against the committed predecessor before delivery.

## Revision note 3

Integrated [PR 87](https://github.com/leynos/jobsworth/pull/87) by ordinary
merge. Reused the rejected-definition fixture for the failed identity case and
extracted a single-definition helper after the duplication gate flagged
repeated property setup. No suppression was added. This revision adds 279 code
and fixture lines and 46 guide lines in five non-plan files.

Tree `691b7dbe72cfa4bd1aa62cea9faf08bb8da37c9e` passed the nine Make targets
and direct staged CodeScene check. Both one and two workers passed 654 tests.
The isolated mutations for root, direct parent, suffix case, lockfile conflict
and schema rejection each failed the intended test. The installed CPython
3.14.7 wheel with SHA-256
`854b795d24ea1ac3ad883a35a0efeffe3bc08b968cf827404edc6bb44eb7d4ad` matched all
31 source modules. One complete case and three incomplete controls passed.

Both SlipCover runs passed 654 tests. Default instrumentation recorded 5,800 of
6,007 lines (96.55 percent) over tracked modules in the XML, including tests.
The unexecuted vendored gate was absent from that report. Including the
environment gives 47,523 of 90,089 lines. Explicit source selection across
jobsworth, tests and scripts included the vendored gate and additional
inherited statements, giving 5,800 of 6,563 lines. Workflow profile runtime
coverage was 16 of 16. Branch coverage remains unverified. The leased
workflow425 area retains both XML reports and replay logs.

## Revision note 4

Assessment 8209433022 requested a worked developer example, generated path
equivalence controls and independently checkable provenance. The earlier tested
tree differs from the published implementation at 00e71fb only in this plan's
receipt. Keep the executable example in the developer guide. It shows the same
failing check before and after independent schema rejection.

- [x] 2026-12-30 04:09 UTC. Reuse the single-definition helper for ordinary
  inputs. Vary generated stems with both extensions and include an explicit
  ordinary YAML witness. Align declaration, capture and observation at every
  spelling. Require only the canonical path to qualify and carry identity.
- [x] 2026-12-30 04:09 UTC. Run thirteen focused cases. Removing the shared
  canonical file guard lost the wrong-owner gap for the dot component and
  failed the new property even though pair coverage still failed closed.

The parent directory, redundant separator and dot aliases cannot replace the
canonical path. The path spelling belongs to the identity. No runtime change is
needed. Recheck the integrated predecessor, then record tracked object
identifiers and replay instructions for the published head.

## Revision note 5

Integrated the published 4.2.4 revision by ordinary merge. The nine Make
targets and staged CodeScene check passed. The two-worker test and separate
one-worker SlipCover run each passed 656 tests. Dynamic XML measured 5,821 of
6,031 lines (96.52 percent) for tracked modules including tests. The unexecuted
vendored gate is absent. Environment-inclusive totals were 47,544 of 90,113
lines. Branch instrumentation remains unverified.

Verify the published inputs from a checkout with the following command.

```sh
git rev-parse 0d0213f:jobsworth 0d0213f:tests 0d0213f:docs/developers-guide.md
```

The expected runtime tree, test tree and guide blob respectively are

```plaintext
7c4e8f6d54afacf66d6fc323cb0f4364a0d668d8
e2dacb8631d68e22f11bf86ef1597ad8ea64af43
4248805ca5cab9b5d354f6c740ca0c8e38d5a845
```

Repeat the Make commands above and run the Python block in the developer
guide's supplied workflow evidence section against the installed wheel. The
unchanged wheel digest from revision 3 reproduced the example and all four
previous controls. To reproduce the new negative control in a disposable
checkout, remove only the canonical path condition in the declared input loop of
`configuration_profile._file_gaps`, retaining ownership validation. Run
`uv run --frozen pytest tests/test_workflow_profile.py -k equivalent_spellings`.
The explicit ordinary YAML example failed for the dot alias as expected.

The leased local log manifest has SHA-256
`17f5b46465bbbff9c66405b7887e46387fefe5bbe5b4f93a98937ada220930a8`. These local
logs are separate from hosted verification. The branch now adds 309 code and
fixture lines and 82 guide lines in five non-plan files.

## Revision note 6

Integrate the generated playbook properties from PR 87 and address the workflow
review's two follow-ups. Name the library entry point in the users' guide. Keep
the one-byte newline control and reuse its comparison assertions for generated
changed bytes up to 2,048 bytes, including explicit empty and non-text cases.
Schema admission is held fixed to isolate byte identity. These synthetic bytes
establish no claim of valid workflow syntax. Require the stale capture to
remain incomplete and unattributable and the new capture to carry the
independently computed digest. No release has been selected.

All 14 focused tests passed. Removing only digest validation in an isolated
copy made the generated property report a stale digest as accepted. The
integrated parent is `53cdbbc`. The updated test tree is
`7c51c51cca36e8508c84873c975e5ea5971c568e`. Runtime and developer guide objects
remain unchanged. Revision 5 now names its historical head explicitly.

All nine Make gates and staged CodeScene passed. The two-worker test and
one-worker coverage replay each passed 659 tests. The default XML recorded
5,898 of 6,108 tracked lines (96.56 percent) including tests, excluding the
unexecuted vendored gate. Including the environment gives 47,644 of 90,190
lines. Branch coverage remains unverified. The wheel digest remained unchanged.
Its installed example and four replay cases passed again. The branch adds 327
code and fixture lines and 83 guide lines in five non-plan files. Native
qualification remains outstanding.

## Revision 7. Integrate supplied coverage, 30 December 2026

Integrating 23ca840 into a1372b1 yielded
`f971a350277179071836aadcad4bf75fd7f88a98`. Only the parent plan differs from
the earlier downstream trial e86d8ec. The workflow adapter and tests match
a1372b1. The shared checks match 23ca840. The workflow profile retains its own
capability and ownership predicate.

The downstream documentation branch 731951f diverged at 0d0213f. Combining it
directly with 23ca840 omitted the latest workflow property and ran only 100
focused tests. Instead, applying its four documentation changes with a
three-way temporary index on the integrated tree produced
`963e847ccfb0ef097d5fb614d8794bf32fab5c38`. All 101 focused checks passed in
that archive, including the stale digest control. This establishes supplied
evidence behaviour only.

The formatted integration tree `35a5e4220758cf22ce6b63011aad0aac5ef123f4`
passed the nine Make gates and staged CodeScene. Both test runs passed 667
tests. SlipCover measured 5,914 of 6,124 tracked lines including tests,
excluding the unexecuted vendored gate. Branch coverage remains unverified.
Only this receipt changed afterwards.

## Integrated wheel verification, 30 December 2026

Build the archive of 8d8658a with uv build --offline --wheel. Install the
unpublished wheel without dependency resolution into a fresh CPython 3.14.7
environment with the offline, hash-checked development export. The wheel
SHA-256 was `7b4f4eb2ffa6d73cbb058c71d411505d7e8a068d1bd40d2738b1e73d50606a4d`.
The package check passed. All 31 installed Python modules matched the archive
byte for byte. Run the archived coverage and playbook tests plus the workflow
suite outside the checkout. Import the package from site-packages before adding
the isolated test directory. All 101 tests passed, including attribution,
missing bytes, stale digests and an unrelated finding retained when a file is
missing. Silent, duplicate, skipped and parsing-error observations also
remained incomplete.

Rechecking the nine gate logs and staged CodeScene output confirmed both
667-test runs. Only this plan differed between the qualified tree and 8d8658a.
The archived overlay matched the package and test blobs in 963e847, and its log
recorded 101 passes. The verified manifest in the leased experiment
integrated87-88/88 has SHA-256
`0ad31da07e246786710afcd48d4a8b5c962d3681a211b1984c4d080cec4482d0`. These
checks establish supplied evidence behaviour only. Branch coverage and native
qualification remain unverified.

## Integrate the playbook oracle

Merge predecessor 61c4225 into 59adee9 to retain the complete playbook
qualification notes and its new bounded oracle. The previous branch point
23ca840 predated the two design and wheel entries. Preserve those sections
unchanged. Document the fixed workflow profile, capability and ownership
boundary beside the shared reconciler. No production module changed. Task 4.2.5
remains unchecked pending native qualification.

Both runs passed 684 cases on the integrated candidate. All nine Make gates and
staged CodeScene passed. SlipCover measured 5,980 of 6,191 tracked lines
including tests, excluding the unmeasured vendored script. Branch coverage
remains unverified. The playbook plan matches 61c4225 byte for byte.
