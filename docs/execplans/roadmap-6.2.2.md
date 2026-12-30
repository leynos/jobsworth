# Assess portfolio integration needs (6.2.2)

Status is approved after expert challenge.

## Conformance basis

[Task 6.2.2](../roadmap.md) requires 5.3.5. Stack this evidence review on
roadmap-6.2.1. Preserve [design section 9](../jobsworth-design.md) and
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

Compare the independently measured inventories and controls in #90–92 with the
portfolio demand, operating costs and functions to retire required for each
option. Unknown cost cannot count as zero.

Extend docs/deferred-extensions.md with the recommendation, pinned evidence,
limits and reopening conditions. Verify the contents link and each cited
revision. Run make fmt, make check-fmt, make markdownlint and make nixie
sequentially. Revert this section and its new links together to recover.

Separate the service proposal from resolution maintenance. For each, require a
named owner, an existing function to retire, access and retention boundaries
and measured costs. Keep local measurements distinct from portfolio costs.

## Progress

- [x] 2026-12-30 04:04 UTC. Review scope and predecessor.
- [x] 2026-12-30 04:09 UTC. Verify inputs and record the recommendation.
- [x] 2026-12-30 04:53 UTC. Merge f28090b and specify ORT access boundaries.

## Surprises & discoveries

Pilot counts establish inventory size only.

## Decision log

Keep the evidence assessment separate from roadmap acceptance.

## Outcomes & retrospective

The revised pilot notes include nine Axinite lock inventories. The ORT
reopening conditions now distinguish resolution permissions from access to
supporting evidence. No access rights have been assigned.

Verified the three pinned pilot notes. No portfolio cost or named retirement
function is measured. Both options remain deferred. Hosted checks remain
separate.
