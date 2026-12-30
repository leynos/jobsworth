# Compare exact file identities (4.2.3)

Status is partial. PR #71 integrates the supplied coverage milestone from PR
[84](https://github.com/leynos/jobsworth/pull/84) at
`293f6117aaf74bd5642627f90b04e0d7cad160ac`. The following historical receipts
describe earlier candidates. Native evidence and final authorization remain
outside this milestone.

## Purpose and conformance basis

The original independent implementation started from PR #64 at 4748fd7 on branch
`roadmap-4.2.3`. Read [task 4.2.3](../roadmap.md) and the
[file example](../jobsworth-design.md). ADR 0001 separates evidence and policy.
A maintainer can determine whether a supplied file still matches a decoded
selector. Full integration depends on 4.2.2 and 2.1.3. Keep the task open.

## Constraints

Keep comparison pure and use the schema's admitted identifiers and paths. No
scanner execution, filesystem access, coverage changes or authorization.

## Tolerances (exception triggers)

Escalate beyond 350 net code lines, 14 files or any new dependency.

## Risks

Normalizing line endings or paths could silently broaden scope. Compare exact
bytes and strings. Missing evidence cannot imply equality.

## Progress

- [x] 2026-12-29 12:32 UTC. Wyvern and domain review completed.
- [x] 2026-12-29 12:36 UTC. Implement the comparison and exercise 148 tests.
- [x] 2026-12-29 12:44 UTC. Replay on e43c241 and check line coverage.
- [x] Share domain predicates and integrate coverage at `92ae3f1`.
- [x] Exercise decoded selectors at `bbc180b` and verify retained receipts.
- [x] Record the predicate boundary in the design document.

## Surprises and discoveries

The existing Match carries the selector. Reuse its representation.

## Decision log

Expert review distinguished empty bytes from missing bytes. Check evidence
before inequality, so missing facts cannot become a definite mismatch.

## Milestone and verification plan

Add a file comparison module under `jobsworth`, tests under `tests` and the
interface contract to the developers' guide. Given an admitted selector and
complete bytes, equality requires the exact rule and canonical path and the
SHA-256 of those bytes. By conjunction any differing field prevents equality.
Assuming SHA-256 collision resistance, a changed byte changes the digest. Prove
the implementation relation with a known vector, generated one-byte mutations,
missing fields, aliases and a behavioural example.

Run make targets fmt, check-fmt, lint, typecheck, test, markdownlint and nixie
sequentially. Check line coverage and CodeScene. Retain failure logs under
/tmp. Repair failures before pushing. Revert the isolated implementation commit
to recover without changing schema admission.

## Outcomes and retrospective

On 4748fd7 the seven named targets passed, with 148 tests and CodeScene 10.00
on both Python files. The staged patch is preserved before replay because the
predecessor needs an offline wheel test repair. There is no consumer evidence
or release claim.

## Revision note

Initial checkpoint records review and the integration boundary.

The schema repair required a replay onto e43c241. The plan range comparison is
unchanged. All seven targets passed again, including 148 tests. SlipCover
measured 1371 of 1408 lines (97.37%). The pytest hook warning leaves branch
coverage unverified. CodeScene delta reported no issues. See
`/tmp/jobsworth-filematch-restack-coverage.xml`. No dependency audit or scanner
qualification was run. The comparison milestone is complete. The roadmap
remains open for evidence and evaluator integration.

PR #71 hosted lint identified four missing assertion messages (C9102). The
local pass did not establish hosted lint parity. Give each assertion a failure
diagnostic and verify the tracked test module reaches DF12.

PR #64 moved identity admission to `policy_match.decode_match` at 62c74b2.
Replay both guide sections and compare its admitted record directly with the
selector. This avoids reconstructing the equality relation in the caller.

The replay passed all seven named targets. DF12 included both Python files and
CodeScene delta was clear. All 170 tests passed with six workers and a private
test directory in shared memory. SlipCover measured 1512 of 1564 lines
(96.68%). Branch coverage remains unverified after the hook warning. Logs are
under `/tmp/filematch-base62*`.

## Supplied coverage integration and domain boundary

The domain review at 7dd459b identified a dependency on document decoding.
Preserve the public API and first demonstrate that blocking imports of the
document adapters prevents comparison. Move the canonical text check, relative
path predicate and qualified rule grammar into the policy domain. Reuse them in
the adapter and the file comparison. Do not copy the wire dictionary, duplicate
patterns or catch errors from a document parser in the domain. Keep syntax
diagnostics and locations at the adapter boundary.

Assume that the selector has been admitted and the bytes are complete. A path
is usable exactly when text and relative spelling are canonical and there is at
least one path component. A qualified rule has the same grammar as a file
grant. Compare the resulting domain value directly. Substitution of the shared
predicates therefore preserves the prior comparison for all known fields.
Missing or malformed inputs still yield unknown. Matching a skipped pair cannot
establish coverage.

Rehearsal against fb8e992 reproduced the adapter import failure before the
repair, then passed all 21 cases. A comparison against the previously published
function agreed on 15,070 combinations, including 14,755 unknown, 314 different
and one identical result. Repeat the controls on the merged candidate. The
verified pre-merge bundle and comparison oracle live in leased evidence under
`filematch-m2`. Recover the original branch from
`refs/recovery/filematch-m2-7dd459b` in a separate worktree if needed.

## Supplied-pair qualification receipt

The ordinary merge preserves the previous file comparison branch at `7dd459b`
and the complete parent guide before the revised file section. The test and
runtime blobs from tree `fef90d39f40edfe28ce23d17ff087577f1ba1b99` passed the
nine Make targets, including audit and build-release. CodeScene compared the
candidate with `6f48fd0`. It passed after grouping the input coordinate and
extracting the file-path condition. The change uses 270 net code lines across
seven files, including this plan in the file count.

The two-worker test and SlipCover runs each passed 602 tests. SlipCover
measured 5,369 of 5,575 lines (96.30%) including tests. Branch coverage is
unverified. The merged candidate reproduced the rehearsal's exact comparison
counts. Six independent changes to the text, root, grammar, rule, path and
digest checks triggered the intended failures. All 28 packaged Python modules
matched their source bytes. This is a local wheel comparison, with no
publication, consumer or native execution claim.

## Decoded selector review

The seven-file limit was fully used at `92ae3f1`. Under the owner's standing
direction, double that limit to 14 to update the users' guide. Only eight files
are needed. Reuse the existing test module's known empty-file digest, rule and
path. Call the real decoder and comparison without introducing a second
decoder, custom fixture parser or new dependency. Keep the 350-line code
ceiling unchanged.

A disposable copy that discarded the decoded path passed all 21 previous
comparison tests. The new boundary test failed on that same copy at the
identity assertion. Verify all three results on the real candidate and retain
the earlier domain-only control. Publish a receipt against a reachable commit
so reviewers can compare the implementation bytes directly.

The reviewed commit `92ae3f1c0496d4ba497124979b71a2c15bb6feec` differs from the
earlier qualification tree only in this plan. Its runtime tree
`5652bdfe598c8cda82d3a9257cd5e8c9a8e8fe06` remains unchanged. The new test blob
`ff362f32937b36e7b36c46e84ad3104b180c9ab3` covers the decoded selector against
empty bytes, an added newline and missing bytes. All 22 focused cases, 603
tests on two workers, nine Make gates and staged CodeScene passed. SlipCover
measured 5,384 of 5,590 lines (96.31%) including tests. Branch coverage remains
unverified. The rebuilt wheel's digest was unchanged. The change totals 291 net
code lines and eight files.

## Verification of published revisions

The [published comparison][comparison] has the same runtime and test trees as
the original local qualification tree. The [decoded-selector change][delta]
adds one test and updates two documents. Verify the unchanged runtime tree and
the added test from a checkout containing both commits.

```sh
git rev-parse 92ae3f1:jobsworth bbc180b:jobsworth
git diff --stat 92ae3f1 bbc180b
git rev-parse bbc180b:tests/test_file_identity.py
```

All 28 modules in wheel
`eaa2e2887e7f8a06d6d70a1b5923812c4830ac55e2ae76bc28a16242eb38be34` matched the
published source byte for byte. The 17 retained log and XML files matched their
originals. The 56-entry local checksum manifest
`filematch-m2/review-bbc180b.sha256` verified successfully. Its digest is
`0941c8c4d48218be0f2457ef36c5a8078b465d38b58fbbfe3c831749506e0539`. The logs
retain outcomes but lack separate numeric exit records for some steps. The
[hosted tests][tests] and [workflow validation][actions] passed. This
documentation update brings the change to nine files without changing the
runtime or tests. Task 4.2.3 remains open.

[comparison]: https://github.com/leynos/jobsworth/commit/92ae3f1c0496d4ba497124979b71a2c15bb6feec
[delta]: https://github.com/leynos/jobsworth/compare/92ae3f1...bbc180b
[tests]: https://github.com/leynos/jobsworth/actions/runs/52670574752
[actions]: https://github.com/leynos/jobsworth/actions/runs/52670574720

## Revision note on the coverage parent

The parent updated the validator documentation beside the shared rule grammar.
GitHub reported a merge conflict. Preserve both changes in an ordinary merge
from `293f611` into `1819d14`. A verified recovery bundle retains both tips.
Before updating this plan, the staged merge matched the predicted tree
`9e83a0d1bdc28d5286ad74d43c9dc7207f2e6834`.

The exact byte check replaced only the original validator docstring in the
previous file identity candidate with its parent revision. This matched the
merged policy values module byte for byte. The parent's only change to that
module was the same docstring substitution. Keep the upstream path tests and
verify both file comparison and supplied coverage together. Native input
qualification remains open.

All 67 focused cases passed. The nine Make targets and staged CodeScene check
passed. The two-worker test and one-worker SlipCover replay each passed 611
tests. Dynamic XML measured 5,400 of 5,606 tracked lines (96.33 percent)
including tests. The unexecuted vendored gate was absent. Including the
environment gives 47,120 of 89,688 lines. Branch coverage remains unverified.

The new runtime and test trees are `a7d389daefc3be1b2740e2e4204ac7f475b3e236`
and `8685faa6e83592c014fa26b2dbd59ad510c38146`. The CPython 3.14.7 installation
of wheel `ba21d09a34690f6d4345c1bcf2b941f0f24f28c304192fd2abd9b5642845d43f`
matched all 28 modules. It reproduced exact and changed byte comparisons plus
five coverage controls for a literal dot prefix, a skip, repeated separators, a
dot alias and padded traversal.
