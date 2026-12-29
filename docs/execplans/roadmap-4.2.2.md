# Reconcile supplied configuration checks (4.2.2)

## Purpose and status

Approved for implementation under the roadmap mandate. This draft on #70
(`5664cf9`) delivers the pure part of 4.2.2. Task 4.2.1 remains a prerequisite
for native integration and roadmap completion. See the configuration coverage
contract in [the design](../jobsworth-design.md) and ADR 0001.

## Scope and invariants

The caller supplies normalized file and rule pairs for one target and records
with original report pointers. Keep every record. A required pair needs
unambiguous execution evidence. A failed check counts as executed. A skip,
parse error, missing or unexpected pair, repeated or ambiguous evidence,
unknown outcome or empty expectation prevents completeness. No grant
participates. For a finite inventory, compare the keys and count witnesses per
key. A bijection of expected pairs to passed or failed records with unique
pointers proves completeness. Sorting preserves multiplicities and removes
input order from diagnostics. Reject ambiguous repeated pairs until native
resource identity is qualified. Do not discover files, parse reports, execute
scanners, implement rules or authorize findings.

## Milestones and verification

- [x] Checkpoint the challenged plan after `make fmt`, `make check-fmt`,
  `make markdownlint` and `make nixie`.
- [x] Add a pure reconciler using the outcomes API, tests and guide entries.
  Exercise positive and negative examples with pytest and pytest-bdd. Test
  permutations with Hypothesis and preserve exact pointers. Run the above gates
  and `make lint`, `make typecheck`, `make test` and `make audit`.
- [x] Record local results separately from hosted checks. Leave 4.2.2 open
  until real input and expected inventory parity are demonstrated.

## Tolerances and recovery

Limit changes to 1300 net code lines and 12 files. Stop for new dependencies or
changes to the accepted architecture. Revert the isolated implementation commit
to recover. Reapply on the qualified predecessor before native use.

## Progress and decisions

The draft deliberately isolates supplied evidence from acquisition so that the
empty and partial cases can be tested independently. Native qualification and
consumer comparisons remain outstanding.

## Review amendments and test evidence

The upstream adapter must bound the finite input for one canonical target,
verify report membership, pointer resolution, provenance, file processing and
the expected inventory. This contract checks only the supplied relation. The
required tuple contains file and qualified rule pairs. Each record adds an
outcome string and a JSON pointer. Invalid coordinates and malformed pointers
mean incomplete coverage. Retain the original spelling. Use opaque capability
keys with a private ordered pair index to avoid echoing scanner fields in
diagnostics.

For example, given `main.tf` and `checkov:CKV_A`, when the record at
`/passed/0` says passed, then coverage alone is complete. Exercise this and an
inline skip in `tests/features/check_coverage.feature`. Cover duplicate
pointers on different keys, repeated requirements, pass plus fail on one key,
missing and malformed pointers, parsing errors without a rule, absent records
and empty inventory. Assert precise reasons and retained multiplicity. Compare
the entire result under permutations. Run
`uv run --locked pytest -q tests/test_check_coverage.py` before and after the
implementation. Expect import failure then passing cases. A mutation counting
skips as executed without a diagnostic must fail the skip example.

## Implementation receipts

The plan checkpoint passed documentation gates. The targeted suite first failed
to import the absent module, then passed all 27 examples. An in-memory mutation
treating skips as executed failed both the skipped behavioural example and its
unit counterpart. The following receipts supersede that first run.

All eight local Make gates passed. Both Pylint checks scored 10.00. The
two-worker suite passed 571 tests. SlipCover replay passed 571 tests and
covered 5168 of 5372 lines (96.20%). Branch coverage is unverified because the
pytest hook rejected the installed signature. The initial 95.99% run included
unexecuted multiline assertion messages. Extracting diagnostic sets and using
shorter assertion messages preserved the assertions. Hosted checks, real
scanner evidence and consumer parity remain open. No policy or release decision
was made.
