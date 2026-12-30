# Verify the Axinite inventory boundary (5.3.3)

Approved after expert challenge.

## Conformance basis

[Task 5.3.3](../roadmap.md) requires 5.3.1 (#83, base 034da30) and 5.2.2 (#68,
d195988). Follow G4 to G6 in the [terms](../terms-of-reference.md), the
[design](../jobsworth-design.md) and
[ADR 0001](../adrs/adr-0001-scanner-and-policy-boundary.md). The external Cargo
candidate is #79 at 2784fed. Use Axinite main at
`994fea6d4870eaf15fc4d11981464cd6426986ab`.

## Constraints

This evidence milestone keeps the existing dependency-health and ancestry
controls intact. No consumer execution, fetching dependencies, scanning, grant
creation, workflow or production edits. Never publish private paths, source
URLs or raw reports. Keep the task open pending real shadow parity.

## Tolerances (exception triggers)

Allow two non-plan Markdown files and 160 added guide lines. Reuse the existing
Cargo projection receipt. Record any expansion and alternatives.

## Risks

A lock inventory can overstate graph coverage. Treat unbound selections,
missing metadata and unproven workspace ownership as unknown. Do not count a
source patch as an authenticated graph edge.

## Verification plan

1. Verify the detached consumer revision with `git rev-parse HEAD`. Hash
   the root manifest and lock bytes with `sha256sum`. Compare the lock digest
   with the #79 receipt. Record any mismatch before further use.
2. Use CodeGraph to identify existing graph and removal controls. Reconcile
   declared roots and exclusions with available capture evidence. For each
   admitted graph require a unique selection and source-qualified edges. An
   absent graph cannot prove a universal path. Check an omitted capture and
   changed selection independently of the positive inventory count.
3. Record the comparison and outstanding controls in a linked pilot note.
   Run `make fmt`, `make check-fmt`, `make markdownlint` and `make nixie` in
   order. Verify links and unchanged consumer status. Revert the note and its
   link together to recover.

## Progress

- [x] 2026-12-30 03:54 UTC. Confirmed detached Axinite revision.
- [x] 2026-12-30 03:59 UTC. Verified available evidence and documented limits.
- [x] 2026-12-30 03:59 UTC. All four documentation gates passed.
- [ ] Publish and review the comparison.

## Surprises & discoveries

The local bare repository lacked the current main object. Fetching the single
verified commit allowed a detached checkout.

## Decision log

Keep the witness on #83 and reference #79 externally. This avoids combining
independent implementation branches merely to record evidence.

## Outcomes & retrospective

The [comparison](../axinite-inventory.md) covers seven independent lock
projections. Nine exclusions lack an adjacent lock. No consumer graph receipt
was supplied. Keep the prescribed shadow comparison open.

## Revision note

Two reviewers required explicit selection multiplicities before deduplication.
Record owner, exclusions, target, flags, patches, lock digests and source twins
where known. Identify each retained control and failure consequence. Use a
successful fixture capture to check omitted or changed selections separately.
Two missing captures alone cannot establish discrimination.
