# Axinite inventory and retained controls

[Axinite at 994fea6d][consumer] and the [Jobsworth Cargo candidate][cargo] were
compared offline on 30 December 2026. **Keep the existing gates.** This is a
lock inventory witness for [task 5.3.3](roadmap.md). No selected Axinite graph,
native report, scanner database, policy snapshot or grant decision was
supplied. No workflow ran and no consumer setting changed.

## Reproduce the inventory

Use CPython 3.14.7 and the candidate at
`2784fed26298b9c5f4be18293517e6a77936896a`. Verify the consumer revision
`994fea6d4870eaf15fc4d11981464cd6426986ab` before reading files. The root
manifest SHA-256 is
`b8dd08e2b5712357a99000fc8a660f9e87f47e6024cd7dcfc4c4ca9c9ab86cad`.

Follow the [replay commands](execplans/roadmap-5.3.3.md#replay-commands). Read
the root and the 15 entries in `workspace.exclude` in declaration order. All 15
have manifests. For each adjacent lock, compare the SHA-256 of the unchanged
bytes with `jobsworth.cargo_lock.inventory` and compare every returned name,
version and literal source tuple with an independent `tomllib` projection.
Preserve missing sources as absent. Count rows before forming sets. A missing
lock gives no selection evidence.

The root digest matched the [prior replay][replay] with 991 registry rows,
three Git rows and five local rows. Eight additional projections agreed on
every tuple and digest. Within each lock the row count, distinct triple count
and distinct name/version count agreed. These inputs therefore provide no
same-name/version source twins within a lock. Keep the candidate's separate
synthetic collision controls.

Table 1. Lock witnesses by root, zero-based exclusion index or additional
manifest label.

| Owner | Rows | SHA-256                                                            |
| ----- | ---: | ------------------------------------------------------------------ |
| Root  | 999  | `32dbad33c331bb1c2fe40111de2f138f180f284fa612987da30a7af375db3168` |
| 0     | 218  | `6436995940f703c292c92f1d7069c1a740e4d12ab380bf2aa242e93c942753d5` |
| 1     | 43   | `ab79bb19ac4706831fc920193934c8635a385505ba844274888768252a3ec14d` |
| 2     | 64   | `737b0dd9147280bffc6dfb6a17c25bd98987b11f94b54b3953181ac74048b062` |
| 3     | 43   | `1175298f927e1485b8aa7b2a64aabd70305a26587de22911bccc616a08a3d463` |
| 4     | 43   | `c26993bbb00bbd7a66e6a5ff728f51c1dc60d34b71bad8e265a5b8c55ad67d63` |
| 14    | 774  | `1fab4982ad61bc49e300f8d7c059b20cc9e73c6bbf95036ba0b39d8c8044810d` |
| A     | 1    | `87451922aff9ddd160e55344c29ce30b5ec644b7f4f449ceddc1fc680fc98b13` |
| B     | 1    | `d6e967c811ab48e32743a3212c05450dec9582f9b6224e62c5a01f089523100b` |

Indices 5 through 13 have no adjacent lock. Never inherit the root result for
them. The five root member declarations do not establish five distinct audit
graphs.

The tracked traversal model counts 19 manifests. It includes the root, 14
exclusions and four further manifests, A through D in ascending order of their
repository-relative parent paths using forward slashes. A and B each have one
lock row. C and D have no tracked adjacent lock. Keep all four in scope pending
ownership and selection evidence. Index 0 is pruned from this traversal and
checked separately, giving 20 distinct manifest positions and nine locks
overall. Untracked files remain outside this model.

## Retain the graph checks

The [consumer Makefile][make] shares the root lock across workspace members.
Its Rust audit traversal prunes the crates subtree and separately checks the
excluded interpreter helper at index 0 when present. The helper has its own
lock and ignore contract. Keep both invocations and the existing handling of
manifests without adjacent locks. Do not copy root exceptions to the helper.

The [path guard][guard] indexes package names and versions, follows parent
edges and requires an expected ancestor witness. A route reaching an unapproved
parentless node fails the reverse traversal. Reported validation errors return
status 1. Keep this check and the dependency-health gate. An inventory
agreement cannot retire either guard or establish removal.

For every intended root, record each required platform, explicit features,
default-feature and all-feature switches, resolved patches and lock digest.
Compare expected and captured multiplicities before deduplication. Exactly one
authenticated graph per selection is required. The root manifest declares
twelve feature keys and one patch entry. Neither count specifies which graphs
the consumer requires. Across all twenty manifest positions, the intended
selection count is unknown, the supplied graph count is zero and no selection
is bound. Missing and duplicate selection counts cannot be certified without
that denominator.

The [candidate fixture replay][replay] separately admits matching selections,
rejects missing capture evidence and rejects each changed feature switch while
bytes stay fixed. These controls demonstrate discrimination on fixtures. They
establish no ancestry, accepted occurrences or failure parity for Axinite.
Compare actual counterexample paths, removal criteria and retained controls
before any replacement.

[consumer]: https://github.com/leynos/axinite/tree/994fea6d4870eaf15fc4d11981464cd6426986ab
[cargo]: https://github.com/leynos/jobsworth/tree/2784fed26298b9c5f4be18293517e6a77936896a
[replay]: https://github.com/leynos/jobsworth/blob/2784fed26298b9c5f4be18293517e6a77936896a/docs/execplans/roadmap-2.1.2.md
[make]: https://github.com/leynos/axinite/blob/994fea6d4870eaf15fc4d11981464cd6426986ab/Makefile
[guard]: https://github.com/leynos/axinite/blob/994fea6d4870eaf15fc4d11981464cd6426986ab/scripts/verify_audit_ignore_paths.py
