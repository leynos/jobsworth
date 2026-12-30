# Assess native ignore equivalence (6.2.1)

Status is approved after expert challenge.

## Conformance basis

[Task 6.2.1](../roadmap.md) requires 5.3.5. Stack this evidence review on
roadmap-6.1.1. Preserve [design section 9](../jobsworth-design.md) and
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

Use #91 to compare advisory projection with exact selectors. Vary one source, a
withdrawal and the expiry boundary independently. Require equivalence for every
case and preservation of separate removal controls.

Extend docs/deferred-extensions.md with the recommendation, pinned evidence,
limits and reopening conditions. Verify the contents link and each cited
revision. Run make fmt, make check-fmt, make markdownlint and make nixie
sequentially. Revert this section and its new links together to recover.

Compare the same advisory across repository, root, profile, source and version.
Check overlap, withdrawal, independent coverage, raw visibility and digest
changes. A collision rejects only the tested projection.

## Progress

- [x] 2026-12-30 04:04 UTC. Review scope and predecessor.
- [x] 2026-12-30 04:07 UTC. Verify inputs and record the recommendation.
- [x] 2026-12-30 04:52 UTC. Merge baaa813 and check projection limits.

## Surprises & discoveries

Advisory identity survives a change of source while exact eligibility does not.

## Decision log

Keep the evidence assessment separate from roadmap acceptance.

## Outcomes & retrospective

The independent model crossed the four subsets of two active grants with
complete and incomplete coverage. It kept the same raw JSON bytes and
`/findings/0` pointer in all eight records. Projection to the advisory alone
discarded both evidence fields. Adding whitespace or moving the value to
`/findings/1` retained the identifier but produced three distinct digests.
Three cases were accepted, one unaccepted and four incomplete. SHA-256 differed
for single-byte files `a` and `b`. An explicitly allowed second version and a
repository change under unrestricted scope still matched. These are logical
controls only.

Five hypothetical selector changes shared one identifier. Three date probes
confirmed the inclusive date model. No native export was performed. Hosted
checks remain separate.
