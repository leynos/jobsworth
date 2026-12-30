# Preserve Wildside ledger meaning (5.3.4)

Status approved after expert challenge. Jobsworth #83 at 034da30 is the base.
Use #77 at 823bd0d as an external Bun profile inventory reference. Pin Wildside
main 7365676d65d9f83baf639b3cce6b666b6abc3544.

## Conformance basis

Task 5.3.4, G1, G3, G4 and G6, ADR 0001 and design policy lifecycle demand no
silent broadening. Establish the historical ledger witness only. Full shadow
qualification depends on 5.3.1 and 4.1.3 and remains open.

## Constraints

Read only public input data at the pin. No consumer execution, scanner,
dependency installation, policy edit, grant generation or gate replacement. Use
CodeGraph for code exploration.

## Tolerances (exception triggers)

Keep a single evidence note and contents link within 160 net guide lines, two
non-plan files. Reuse existing controls.

## Risks

Missing identity blocks translation. Preserve independent inventory rows.

## Proof sketch

Preserving every record requires a one-to-one inventory before deduplication.
Keep addedAt, expiresAt, issue and application removal witness distinct per
entry. Existing assertNoExpired rejects expiresAt earlier than today's UTC date
or inverted dates. Test day before, same day and next day and a reversed range
independently of findings. No inferred review instant. Existing Bun ignore
projection discards scope and cannot imply an exact Jobsworth grant. A single
lost record, changed date or missing removal test invalidates parity.

## Verification plan

Record Git revision, input SHA-256, count, field coverage, stable entry IDs,
dates, issue links and removal test permalinks. Compare a standard-library JSON
projection to an independent jq projection. Use disposable data only for
negative controls. Check lock generation and ownership against the pinned Bun
inventory contract. Record unsupported formats or missing source facts. Keep
the separate Cargo application guard. Do not copy raw reports or secrets. Run
make fmt, make check-fmt, make markdownlint and make nixie sequentially. Check
the recorded links, digests and complete ID set independently.

Compare complete records by position including reason and multiplicity. Check
expiry midnight, the final microsecond and next midnight. Include equal dates
and an expired entry without findings. Change just the removal reason with
unchanged ID and issue, then just the expiry. Verify both fail the same-record
comparison. Keep static source inspection distinct from executed consumer
controls.

## Progress

- [x] 2026-12-30 03:54 UTC. Verify detached revision and inspect existing
      policy controls.
- [x] 2026-12-30 03:58 UTC. Compare six records and record input gaps.
- [x] 2026-12-30 04:40 UTC. Address the [ownership assessment][review].
      Replay unchanged lock and manifest bytes at 823bd0d and 90bb34d.
      Check both input digests and compare workspace declarations with
      each revision's ownership predicate.

[review]: https://github.com/leynos/jobsworth/pull/91#issuecomment-8209976079

## Surprises & discoveries

The native expiry comparison is inclusive at date granularity.

## Decision log

Keep the native expired-ledger failure and application tests authoritative.

## Recovery

Revert only the evidence changes. No consumer rollback is needed.

## Outcomes & retrospective

The [witness](../wildside-ledger-witness.md) records 36 date cases and 19
record controls. Both revisions returned only a generation gap. The lock has
four workspace keys and the manifest declares workspaces. This independently
conflicts with both single-root profiles. No consumer policy was changed. Keep
5.3.4 open until native comparison is possible.
