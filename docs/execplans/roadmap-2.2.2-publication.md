# Publish package evaluations for historical explanation (2.2.2)

## Purpose and constraints

An operator needs to explain a retained decision without building a sidecar by
hand. Build on #98 at e035ef2, the evaluator from #75 and the private store
from #97. Follow ADR 0001, the design's evidence and explanation contracts and
goals G1, G3 and G4. Roadmap 2.1.3 remains incomplete. This step consumes
normalized facts supplied by a trusted caller. It neither discovers findings
nor establishes the truth of a supplied mapping, coverage or authority. Keep
the roadmap open.

## Design and proof sketch

A trusted caller supplies an immutable package occurrence and policy, an aware
evaluation instant, receipt key, private store and original coverage and
diagnostic bytes. The new application function calls
`package_evaluation.evaluate_package` once. Project that same decision with
`explanation.encode_decision`. Derive the occurrence identifier from its
coordinates with the existing codec. Pass these bytes and identifiers to
`retained_decision.publish_record`. Return the decision, occurrence identifier
and record digest together only on success. Never accept caller sidecar bytes
or a second clock. Leave existing CLI modes intact.

Assume collision-resistant digests and a caller that protects the returned key.
The evaluator preserves grant order and reasons. The projection preserves the
trace and the existing publisher checks report, pointer and exact receipt time
before writing the index last. The stored sidecar must equal the direct
projection. Replay must equal explain_record on that projection and the
original report. Rendering adds accepted and complete flags. An expired or
rejected decision is still publishable. A bad binding cannot create a usable
new index. A failed sync can leave objects visible, so retry identical inputs
without deleting data.

## Milestones and acceptance

- [x] Commit this plan after independent challenge and documentation gates.
- [x] Add a typed bridge and tests. Reuse existing policy and storage
      fixtures. Exercise an active grant and exact expiry, missing evidence,
      overlapping grants, mismatched digest, pointer and instant. Compare
      verified rendering with retained CLI output. Change one binding at a
      time. Prove retry stability and no sidecar injection.
- [x] Document the trusted caller in the developer guide and design, qualify
      the wheel and prepare a draft against roadmap-2.2.2-retained.

From the worktree root run make fmt, check-fmt, lint, typecheck, test, audit,
markdownlint, spelling and nixie in order, then cs delta --staged. Run the
installed wheel on CPython 3.14 with fixed inert inputs in a private store.
Record the digest and comparison, plus any untested boundary. Revert this
additive bridge independently to recover. No store migration is required.

## Tolerances and risks

Allow 700 net code lines in eight non-plan files, 100 prose lines and no
dependency changes. Reuse codecs, the publisher and the evaluator. Avoid a
second policy implementation, store or coverage interpretation. A record key is
private evidence and never an authorization token.

## Progress and decisions

Wyvern traced the missing call chain on e035ef2. Use the existing publisher for
validation and storage so that failures and retry behaviour stay shared.

Policy and storage reviewers corrected the replay oracle. Check accepted and
complete independently. Missing source is a publishable gap. Missing
coordinates fail before writes. An unresolved pointer fails binding while
another valid pointer changes identity and remains the caller's mapping
responsibility. Equivalent offsets must agree. Reject naive time and a
microsecond mismatch. Across expiry keep the occurrence identifier stable,
change the record key and recheck the original replay. Vary coverage and
diagnostics independently to change only the key. Inject a failed write and
require a successful deterministic retry without assuming rollback.

## Qualification and integration

The checkpoint at e136238 passed all nine Make gates and staged CodeScene. Both
runs passed 842 tests including two snapshots. SlipCover measured 7,878 of
8,151 lines in tracked measured files including tests. The vendored gate was
absent. The pytest branch hook did not activate.

The unpublished wheel has SHA-256
`134613f86fd2285a09147bb4d3f02d24e35d61fbb98cc4f9a540320930db8c81`. All 41
modules matched on CPython 3.14.7. Thirteen isolated tests passed with locked
test dependencies. The installed command replayed an original acceptance, the
rejection at exact expiry and the original acceptance again. An inherited
directory mode failed the private store check. Setting the disposable directory
to exactly 0700 allowed publication.

The parameter limit prompted a closed typed keyword record. The checks share
the original evaluation and retention fixtures. A single parameterized case now
rejects time drift, naive time and sidecar injection before writes. No
dependency or schema changed. The integration includes the additional index
tests and documentation from #98 at bd64f38. Production sources are identical
to the qualified wheel inputs.

The integrated candidate e4a09c2119e1b527c7f1692325aa203154b217af passed all
nine Make gates and staged CodeScene. Both runs passed 844 tests and two
snapshots. SlipCover counted 7,919 of 8,191 measured tracked lines including
tests. The same branch and vendored gate limitations apply. Only this plan
changed after the runs. The delta from the parent is 369 code and feature
lines, 30 guide and design lines, and five non-plan files. No runtime
dependency changed. Hosted review and scanner integration remain open.

## Integrate the current retained command

Merge #98 at 999a1eb into 292917e. Preserve the command permission tests and
private error contracts. The publisher, feature and publication cases remain
unchanged. Compare the updated runtime against the preview tree e5533fe0, then
qualify the integrated package before building the selected decision bridge.

The runtime matched e5533fe0. All ten Make gates including build-release and
staged CodeScene passed. The single-worker run and SlipCover replay each passed
1,060 cases and two snapshots. SlipCover measured 9,547 of 9,886 tracked lines
including tests, excluding scripts/uv_gate.py. Branch coverage remains
unverified. All 47 modules matched on CPython 3.14.7. The installed wheel
passed 518 cases and one snapshot. Its SHA-256 was
`8315d2f96e1553dd47bbb55eae57e494f7e26b5c5bc528494b94931d4f6289b8`. Only the
plan changed after testing staged tree 65e70442.

## Replacement base for the local audit slice

[Issue 117](https://github.com/leynos/jobsworth/issues/117) puts a working
local audit ahead of remote authority. This branch replays the exclusive
changes of #100 (`7ef9014` against #98) on `roadmap-2.2.2-retained-s1`. Source
and test files came across unchanged. Earlier sections describe the original
branch and its evidence.

Commit `35c472f` (tree `2284482`) passed every Make gate locally with 1,088
tests. Its wheel has SHA-256
`70c8e3cc41ff39e06c4ee6a718b2a30aa47f234cef093a99650d71944490624c`. A fresh
offline CPython 3.14.7 environment matched all 34 modules and passed 200
package publication and retained replay tests against the installed package.
The gate logs, wheel and test log are listed in a private manifest whose
SHA-256 is `ed80b2658adb9a81668b23c5f462f458b7f34488c5a9d0687c4175e134e663b7`.
This receipt changes only the plan.
