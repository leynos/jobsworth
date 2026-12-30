# Aggregate selected package outcomes (2.1.3)

## Purpose and constraints

Approved under the roadmap mandate. Combine #103 at 3d36997 with #70 at
fcdb064. Follow G1 to G4, ADR 0001, the design exit table and the package and
selection plans for 2.1.3 and 3.2.2. A trusted application has supplied the
observations, occurrences, verified selection, admitted local policy and one
aware instant. No collection, CLI, publication, consumer changes or authority
transport. Leave the roadmap open.

## Design and proof sketch

Wyvern located the existing aggregation path. Expert review in `pk_i66c4ccc`
identified a vacuous pass on an empty report. Normalize the instant before
iteration. Validate composition with unknown target facts for an empty report,
without using that scope to grant anything. For non-empty reports use each
occurrence's own scope. Never evaluate local grants after failed acquisition.
Preserve the keyed evidence and actual decisions.

Share the existing independent coverage, coordinate and evidence checks.
Withheld rows must retain gaps and duplicate diagnostics without creating a
rejected decision. Record acquisition failure once per batch. A composition
error must produce invalid policy. Preserve all supplied diagnostics and derive
precedence only in the existing aggregator. Reordering rows cannot change the
summary. Do not copy raw input into diagnostic codes.

## Milestones

- [x] Reconcile the two parents and record the reviewed plan.
- [x] Merge #70 and demonstrate the missing batch interface.
- [x] Implement and test empty, withheld, invalid and evaluated batches.
- [x] Document and qualify the candidate, including installed replay.

## Acceptance and recovery

Exercise a naive instant, empty local policy, conflicting ledgers, failed and
pending selection, missing source, repeated coordinates, unobserved keys,
expiry, interruption and permutation. Verify that accepted grants cannot
restore coverage and only real decisions contribute blocking findings. Use
pytest, BDD and property tests. Run make fmt, check-fmt, lint, typecheck, test,
audit, markdownlint, spelling, nixie and build-release in order. Check staged
CodeScene, SlipCover and a fresh installed wheel. Record hosted results on the
draft. Revert the integration to recover the independent interfaces.

Allow 650 net code lines in eight files and 120 guide lines in three files
beyond the two parents. Reuse existing validation, evaluation and diagnostics
without new dependencies. Record any expansion and alternatives here.

## Progress

The clean merge matched preview 7065c6b apart from this plan. The initial test
failed because PackageBatch was missing. A central grant in a local fixture
correctly failed admission. The corrected local scope exercises real
authorization before expiry. All nine focused checks passed. CodeScene flagged
nested checks and complexity. Separate the shared coordinate pass, empty
composition and withheld evidence processing to keep each path small.

## Local qualification

Vulture required the behavioural step to consume its time fixture. Using
qualified Hypothesis decorators in the inherited outcome test avoided duplicate
imports without suppressing checks or changing its assertions. The integration
adds 307 net code and feature lines in five files and 28 guide lines. It shares
the existing evidence, policy and status logic.

Tree `73647b5a140c57eeee30628d7bb1d53dade72d79` passed the sequential Make
gates and staged CodeScene. The normal and SlipCover runs each passed 1,146
tests with two snapshots. SlipCover measured 10,536 of 10,910 tracked lines
including tests and excluding the unmeasured vendored gate. Its pytest rewrite
warning remains. Independent Coverage.py 7.18.1 measured 23 of 24 branches in
package_outcomes across 372 focused cases. Removing the empty batch check broke
three controls for failed, pending and invalid policy.

The wheel built at c28b0806 had SHA-256
`4825f6478e42014e13c2f56ad8b29f7710116032199dc18139904acf88f630dd`. Only test
imports and decorator spelling changed afterwards. All 49 installed modules
matched, and 604 installed checks passed again on CPython 3.14.7. The later PR
103 repair at ff3e299 changes tests and the plan only. The initial draft used
the original 3d36997 parent. Hosted results follow below.

## Review follow-up

Assessment 8216721741 confirmed the implementation and requested a direct
non-empty batch control. At 61fc3b8 over ff3e299 all three hosted checks
passed. The combined tree f274df7f passed 607 installed checks, including the
legacy replay fixture, with all 49 module hashes verified. We integrated that
parent and confirmed that one complete occurrence under an empty policy yields
one blocking diagnostic, the original occurrence and no grant assessments. The
only uncovered package outcome branch in the earlier focused measurement was
the type-checking import block. Leave it unexecuted at runtime.

## Integrated milestone receipt

Commit `6a22ef1b7ad0671f28900bc18d03cf7b36ebdf64` merged the predecessor
ff3e299 and added the non-empty batch control. It passed the full local Make
sequence, staged CodeScene and all three hosted checks. The new control
confirmed exactly one blocking diagnostic and an intact rejected decision. Both
test runs passed 1,150 cases and two snapshots. SlipCover measured 10,579 of
10,953 tracked lines on the same basis as before. The installed wheel passed
608 checks with all 49 module hashes verified. Assessment 8216932312 found no
implementation defect. Track subsequent documentation checks and formal review
on PR 105.
