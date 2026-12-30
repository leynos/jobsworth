# Assess action dependency evidence (6.1.1)

Status is approved after expert challenge.

## Conformance basis

[Task 6.1.1](../roadmap.md) requires 5.3.5. Stack this evidence review on
roadmap-5.3.5. Preserve [design section 9](../jobsworth-design.md) and
[ADR 0001](../adrs/adr-0001-scanner-and-policy-boundary.md).

## Constraints

Keep the task open pending release qualification. No policy, enforcement,
runtime or service changes.

## Tolerances (exception triggers)

Limit changes to two non-plan Markdown files and 90 net guide lines. Reuse the
shared decision note.

## Risks

Distinguish missing evidence from evidence of absence. Record any expansion and
alternatives before proceeding.

## Verification plan

Use #87–89 to test whether independently admitted local definitions or a pinned
reference establish anything about referenced code. Require both named demand
and a reliable attributable evidence source.

Create docs/deferred-extensions.md with the recommendation, pinned evidence,
limits and reopening conditions. Verify the contents link and each cited
revision. Run make fmt, make check-fmt, make markdownlint and make nixie
sequentially. Revert this section and its new links together to recover.

Separate caller references from local definitions and remote or composite code.
Verify pinned links and named demand independently. Keep the shared index and
links on rollback if later sections still need them.

## Progress

- [x] 2026-12-30 04:04 UTC. Review scope and predecessor.
- [x] 2026-12-30 04:06 UTC. Verify inputs and record the recommendation.
- [x] 2026-12-30 04:51 UTC. Merge 4837415 and check consumer requests.

## Surprises & discoveries

A pin identifies the revision but supplies no dependency inventory.

## Decision log

Keep the evidence assessment separate from roadmap acceptance.

## Outcomes & retrospective

A GitHub search for `"action dependency"` in issue titles and bodies across
Ghillie, Simulacat Core, Podbot, Axinite and Wildside returned eight results.
Axinite #675 and Wildside #381 established pin maintenance needs. This sample
cannot establish owner demand for dependency expansion. No owner interview was
conducted.

Verified six candidate revisions. Keep the extension deferred. Hosted checks
remain separate.
