# Wildside ledger preservation witness

[Task 5.3.4](roadmap.md) remains open. This read-only comparison covers
[Wildside at 7365676][wild] and the [Jobsworth Bun candidate at 823bd0d][bun].
It does not replace a gate. No scanner, consumer workflow or application test
ran, so there is no report, feed snapshot, grant or finding parity claim.

## Preserve all six entries

The [original JSON][ledger] is authoritative for exact package labels,
advisories, reasons and optional `introducedBy` fields. The first column is a
JSON pointer into that immutable source. Keep every row, including those
sharing a tracking issue or deadline. The final column links the existing
application controls, which were inspected statically.

| Pointer | ID                                    | Added (UTC) | Last permitted date (UTC) | Issue       | Removal witness                                       |
| ------- | ------------------------------------- | ----------- | ------------------------- | ----------- | ----------------------------------------------------- |
| /0      | `BUN_PICOMATCH_POSIX_2026_06`         | 2026-06-28  | 2027-01-19                | [492][i492] | [Bun resolution, paired entries][pair]                |
| /1      | `BUN_PICOMATCH_REDOS_2026_06`         | 2026-06-28  | 2027-01-19                | [492][i492] | [Bun resolution, paired entries][pair]                |
| /2      | `BRACES_NESTED_PATTERN_DOS_2026_10`   | 2026-10-04  | 2027-01-04                | [527][i527] | [Resolution and dependency parents][braces]           |
| /3      | `ZOD_ARRAY_MEMORY_EXHAUSTION_2026_10` | 2026-10-24  | 2027-01-08                | [561][i561] | [Resolution, parents and workspace declarations][zod] |
| /4      | `TYPEDOC_MINIMATCH_GLOBPARTS_2026_12` | 2026-12-02  | 2027-01-01                | [576][i576] | [Separate pnpm threshold for this ID][glob]           |
| /5      | `TYPEDOC_MINIMATCH_ESCAPE_2026_12`    | 2026-12-02  | 2027-01-01                | [576][i576] | [Separate pnpm threshold for this ID][glob]           |

Keep the [tracking and removal tests][pair], including their separate Cargo
listener condition. A tracking issue alone does not enforce a removal test.
Rows 2 to 5 use the application package label `frontend-pwa`. Treating that
label as the exact resolved dependency would change the scope.

## Replay the time comparison

The [Bun wrapper][wrapper] checks [ledger dates][dates] before processing
findings. Expiry is a UTC date. The date check rejects an entry when its expiry
is earlier than today or its addition date is later than expiry. The native
failure status is 1 even with no findings. The addition date is not proof of
review.

For each row, a separate Python model compared ISO dates at midnight the day
before expiry, midnight on expiry, the final microsecond of that day and the
next midnight. Only the last instant failed the expiry comparison. Equal
addition and expiry passed on that day. Reversed dates failed before either
date. These 36 checks model the predicate without running Wildside. For
example, rows 4 and 5 still pass the date check at
`2027-01-01T23:59:59.999999Z` and fail at `2027-01-02T00:00:00Z`.

Jobsworth uses an exclusive instant and a separate review instant. Do not
invent either timestamp. The wrapper projects six distinct advisory IDs to
advisory-wide ignores. This loses record identity, dates and removal criteria.
No exact source, version, target or review evidence follows from that
projection. Keep both the expired-ledger failure and application controls.

## Reproduce the input comparison

In the pinned consumer checkout, compare the input SHA-256 digests and the
ordered projection. No consumer executable is required.

```sh
sha256sum security/audit-exceptions.json bun.lock pnpm-lock.yaml package.json
jq -cS 'to_entries|map([.key,.value])' security/audit-exceptions.json | sha256sum
```

| Input                          | SHA-256                                                            |
| ------------------------------ | ------------------------------------------------------------------ |
| security/audit-exceptions.json | `5ccf980a1821f6804151f2bf660a50320afd0177bf44c3e4106ca11d7c1fb4af` |
| bun.lock                       | `919b15bd803952ab90f2f56fed22850ed4b646bb3805511c3d1e5d0492cb2639` |
| pnpm-lock.yaml                 | `48a97ffac94a6da594c83fc6fb6c898be26a7255b9f37b450cd04309ff967d3d` |
| package.json                   | `17c2a8b6d03aec4104beef958076cff62c2e34b5d2fd69828d8c7c39ab8f33b9` |
| Ordered projection             | `aad452a16765aff1a7ae05c9c5fd0c33cf5ee15ad01294985380d86effa769a5` |

Python JSON serialization of the enumerated records with sorted keys, compact
separators, UTF-8 and a final newline matched jq byte for byte. Removing each
row, changing only its expiry, appending text to its reason while retaining the
issue and ID, and duplicating one row produced 19 distinct changes from the
baseline. This tests record preservation only.

At the pinned Jobsworth checkout, pass the original bytes to
`jobsworth.bun_profile.inventory("bun.lock", lock_bytes, manifest_bytes)`.
Wildside supplies `lockfileVersion = 1` and `configVersion = 0`. The candidate
requires both values to be 1. The result was zero slots, zero missing edges and
the gap `generation`. Inventory is incomplete. Do not rewrite the lock or infer
package absence. The separate pnpm controls remain necessary.

## Workspace ownership

Replaying the unchanged inputs at [#77 revision 90bb34d][updated] also returned
only `generation`. Both revisions check generation first. Neither replay
reached the ownership check.

Static inspection reveals a separate incompatibility. Both the
[original profile][original] and the [later profile][updated] require the empty
root key to be the only lock workspace and forbid a `workspaces` field in the
manifest. Wildside's [manifest][manifest] declares `workspaces`, and its
[lock][lock] contains four workspace keys including the root. Supporting this
lock generation alone would still leave workspace ownership unresolved.

[original]: https://github.com/leynos/jobsworth/blob/823bd0d3509aa28d5016e4ae1e01e12eabab306a/jobsworth/bun_profile.py#L114-L116
[updated]: https://github.com/leynos/jobsworth/blob/90bb34d8c5406f05424e56087ea08e97f2e03382/jobsworth/bun_profile.py#L124-L126
[manifest]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/package.json#L17
[lock]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/bun.lock#L4

[wild]: https://github.com/leynos/wildside/tree/7365676d65d9f83baf639b3cce6b666b6abc3544
[bun]: https://github.com/leynos/jobsworth/tree/823bd0d3509aa28d5016e4ae1e01e12eabab306a
[ledger]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/security/audit-exceptions.json
[wrapper]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/security/run-bun-audit.js
[dates]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/security/audit-exception-policy.js
[pair]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/tests/workflow_contracts/audit_exception_test.py
[braces]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/tests/workflow_contracts/braces_exception_test.py
[zod]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/tests/workflow_contracts/zod_exception_test.py
[glob]: https://github.com/leynos/wildside/blob/7365676d65d9f83baf639b3cce6b666b6abc3544/tests/workflow_contracts/minimatch_glob_exception_test.py
[i492]: https://github.com/leynos/wildside/issues/492
[i527]: https://github.com/leynos/wildside/issues/527
[i561]: https://github.com/leynos/wildside/issues/561
[i576]: https://github.com/leynos/wildside/issues/576
