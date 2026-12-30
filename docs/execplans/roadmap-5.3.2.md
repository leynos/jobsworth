# Compare Podbot lock inventory (5.3.2)

Approved after both expert challenges on 30 December 2026.

## Conformance basis

[Task 5.3.2](../roadmap.md) depends on #83 at 034da30. Use the Cargo library
from #79 at 2784fed26298b9c5f4be18293517e6a77936896a and Podbot
700a171b9d0d3be9fc0e64dd4e8471ca9e1a4e58. Follow G4 to G6 in the
[terms](../terms-of-reference.md), the [design](../jobsworth-design.md) and
[ADR 0001](../adrs/adr-0001-scanner-and-policy-boundary.md).

## Constraints

This evidence-only milestone compares ordinary package inventory and the
existing workspace contract. Never run consumer code or scanners, install
dependencies, change gates, publish raw reports, grant exceptions or infer
finding parity. Leave the roadmap open for full shadow qualification.

## Tolerances (exception triggers)

Allow two non-plan Markdown files and 130 net guide lines. No runtime edits.
Record scope and duplication mitigations before any necessary expansion.

## Risks

Source-free lock rows cannot establish local paths. A workspace lock does not
prove selected features, runtime reachability or complete coverage. Preserve
existing health and failure checks unchanged.

## Progress

- [x] 2026-12-30 03:54 UTC. Verify pinned inputs and isolate worktrees.
- [x] 2026-12-30 03:57 UTC. Compare inventory, controls and documented
      limitations.
- [x] 2026-12-30. Gate, publish and verify the evidence. The four ordered
      documentation gates passed for the inventory milestone. The remote
      branch matched `a7592905374e269ae0a4d5bfc53688b4612e7d17`.

## Review follow-up

[Assessment jobsworth-90-a759290](https://github.com/leynos/jobsworth/pull/90#issuecomment-8209799784)
identified missing replay steps and stale publication status. The leased
replay reproduced the original two projection digests and six controls. The
witness now runs those mutations in the same process, reusing the multiset
comparison for every accepted variant. This verifies the inventory milestone
only. The full shadow comparison remains open.

## Surprises & discoveries

The local bare main was stale. The detached checkout uses the verified GitHub
main commit. CodeGraph located the Podbot workspace contract tests in
tests/make_audit_target.rs.

## Decision log

Keep the candidate separate from the #83 branch so the evidence review does not
pull in the entire Cargo implementation.

## Verification plan

Assume immutable committed root manifest and lock bytes. Extract each via git
show at the pinned Podbot commit into leased evidence. Use CPython 3.14 from
the isolated #79 checkout. Pass raw lock bytes to
jobsworth.cargo_lock.inventory. Independently parse with tomllib and compare
the complete multiset of name, version and literal optional source, plus unused
patches and the SHA-256 digest. Require nonempty rows and no hidden
multiplicity. Reordering rows must preserve identity but change the digest. A
changed source must change identity. Truncation and duplicate rows must reject
the inventory atomically.

## Delivery and recovery

First gate and push this plan. Then document exact commands, digests, counts,
the workspace and failure comparison and retained controls in a linked evidence
note. Compare with the consumer contract tests by static inspection only.
Distinguish missing evidence from measured differences. Run make fmt, make
check-fmt, make markdownlint and make nixie in order, commit, push and verify
the remote head. Retain logs in leased podbot532. On disagreement preserve both
results, document the gap and leave controls in force. Revert only the evidence
commit if necessary.

## Outcomes & retrospective

The [replay](../podbot-inventory.md) matched 508 identities. All six controls
passed. A missing complete block still parses, so a trusted input digest is
necessary. No replacement is proposed.

## Revision note

Expert review requested complete input accounting. Inventory committed Cargo
manifests and locks as data, recording paths and digests, declarations, default
members, exclusions and independent roots. Do not equate source-free rows with
local manifest identities. Report ambiguous ownership separately. Use CodeGraph
to check the fake Cargo contract for working directory, arguments and failure
propagation. Reconcile package rows separately from unused patches. Verify a
same-name, same-version alternate source both substituted and alongside the
original. Record the isolated import path. The independent projection shares
the TOML parser and proves only agreement on the selected fields.

The second review requires a stable multiset encoding and a distinction between
invalid TOML truncation and omission of a complete row. Detect the latter
through independent input and inventory digests. Give each static consumer
control a separate comparison row.
