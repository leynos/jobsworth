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
- [ ] Merge #70 and demonstrate the missing batch interface.
- [ ] Implement and test empty, withheld, invalid and evaluated batches.
- [ ] Document and qualify the candidate, including installed replay.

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
