# Compare exact file identities (4.2.3)

Status: approved for the independent library milestone by the roadmap mandate.

## Purpose and conformance basis

Start from PR #64 at 4748fd7 on branch `roadmap-4.2.3`. Read
[task 4.2.3](../roadmap.md) and the [file example](../jobsworth-design.md). ADR
0001 separates evidence and policy. A maintainer can determine whether a
supplied file still matches a decoded selector. Full integration depends on
4.2.2 and 2.1.3. Keep the task open.

## Constraints

Keep comparison pure and use the schema's admitted identifiers and paths. No
scanner execution, filesystem access, coverage changes or authorization.

## Tolerances (exception triggers)

Escalate beyond 350 net code lines, seven files or any new dependency.

## Risks

Normalizing line endings or paths could silently broaden scope. Compare exact
bytes and strings. Missing evidence cannot imply equality.

## Progress

- [x] 2026-12-29 12:32 UTC. Wyvern and domain review completed.
- [x] 2026-12-29 12:36 UTC. Implement the comparison and exercise 148 tests.
- [x] 2026-12-29 12:44 UTC. Replay on e43c241 and check line coverage.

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
