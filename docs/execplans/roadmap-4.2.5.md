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
