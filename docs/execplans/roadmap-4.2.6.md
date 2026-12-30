# Explain workflow coverage boundaries (4.2.6)

Status is approved after expert review.

## Conformance basis

[Task 4.2.6](../roadmap.md) follows [4.2.5](roadmap-4.2.5.md) at `80c20cf`. Use
G4 and G5 in the [terms](../terms-of-reference.md), the
[workflow profile](../jobsworth-design.md) and
[ADR 0001](../adrs/adr-0001-scanner-and-policy-boundary.md).

## Constraints

Explain the limits of supplied configuration evidence. No workflow execution,
remote fetch, scanner qualification, policy change or release claim.

## Tolerances (exception triggers)

Allow three non-plan Markdown files and 100 net guide lines. Reuse the profile
guide for admission details. Record any expansion and its rationale.

## Risks

A reader may mistake local evidence for transitive coverage. Separate caller
and callee evidence explicitly. Recheck wording against the implemented parent.

## Verification plan

For milestone M1 link a coverage guide from the contents and users' guide.
Assume a trusted inventory and supplied normalized records. Trace a workflow
with a third-party action, a local reusable definition and a remote call. Vary
the callee and remove one local check. Supplied local checks cannot establish
remote coverage, and a missing pair must invalidate completeness. Check a
failed rule separately from a native skip and a schema rejection. Have an
independent reader challenge these conclusions. Check links and run `make fmt`,
`make check-fmt`, `make markdownlint` and `make nixie` in order at checkpoint
and completion. Retain receipts in leased evidence bounds426. Revert only the
documentation commit to recover. Keep native work open.

Compare the parent tests with each row. Distinguish an edited caller digest
from unchanged references to changed remote contents. Include pinned calls,
local composite actions, independent reusable definitions and a failed rule
with complete evidence. Verify Markdown anchors after parent integration.

## Progress

- [x] 2026-12-30 03:29 UTC. Prepared plan against the predecessor checkpoint.
- [x] 2026-12-30 03:30 UTC. Incorporated both expert reviews and approval.
- [x] 2026-12-30 03:48 UTC. Integrated the parent and reviewed M1.
- [x] 2026-12-30 03:48 UTC. All four documentation gates passed. Nine links
  resolved, including the unique local workflow definitions anchor.

## Surprises & discoveries

The referenced repository layout guide is absent. Use the contents index.

## Decision log

Keep a single coverage table so the workflow profile need only link to it.

## Outcomes & retrospective

The parent at `00e71fb` passed its supplied evidence checks. The integration
matched the predicted merge tree. The profile author and lead reviewed the
guide. Added explicit parser failures alongside schema rejection. Compared
`test_incomplete`, `test_capture_binding`, `test_rejected_definition` and
`test_ownership` in the workflow profile suite with the examples. The failed
rule can retain complete execution evidence. A missing reusable file record
cannot. Remote contents remain outside the observable inputs.

## Revision note

M1 adds the reviewed examples and records parent and link verification. The
checkpoint reflow was published separately to preserve gate formatting. Native
qualification and roadmap acceptance remain open.

## Revision note 2

Assessment 8209499599 identified a gap between the guide's three references and
the earlier generic fixtures. Integrated the updated workflow profile from PR
88. Its runtime tree is unchanged. The retained local receipts have three
distinct groups. Each contains format, format check, Markdown lint and Mermaid
logs. Each Markdown run reported zero issues and current spelling
configuration. Each Mermaid log confirmed successful validation.

- The plan checkpoint and wrapping correction used the
  `bounds426-plan-*.out` group.
- The initial guide used `bounds426-m1-*.out`.
- The integrated completion at 2ff0ff1 used `bounds426-final-*.out`.

These are historical local receipts. They do not prove the revised head. Repeat
all four documentation gates for this revision.

- [x] 2026-12-30 04:16 UTC. Recheck all nine local link destinations and the
  unique workflow heading after integration.
- [x] 2026-12-30 04:16 UTC. Replay the guide against the installed 4.2.5
  wheel and challenge independent ownership.

The inert caller `build.yml` included a step with a third-party action pinned
to a forty-digit commit, a local job using `./.github/workflows/test.yaml` and
a remote job using `example/other/.github/workflows/run.yml@main`. The local
callee declared `workflow_call`. Both files were independently declared with
the same selected rule and separate report pointers. Two failed observations
still established complete execution. Both identities matched their respective
entire-file digests. Two passed observations also gave complete execution.

Appending a newline to the reusable definition and updating its capture changed
only the callee identity. Changing the remote reference from `@main` to
`@other` changed only the caller identity. Remote content is absent from the
inputs, so no remote execution or coverage follows.

The lead challenged a count-only interpretation. With two records and two
different pointers, moving the callee observation to the caller left coverage
incomplete. Removing the callee record, skipping it, reporting a parser error
and rejecting its schema despite a pass each independently left coverage
incomplete. Declaring the reusable definition alone with its own record gave
complete execution.

The leased bounds426 area contains `r2-trace.log` and `trace.py` with script
SHA-256 `e4e2403f9614d53ea4ce14aa716b9e7dd8080bf1dc01d615dbb30775a42e9f64`. The
trace uses supplied admission and records only. No workflow ran.
