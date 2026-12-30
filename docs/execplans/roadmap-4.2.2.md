# Reconcile supplied configuration checks (4.2.2)

## Purpose and status

Draft [PR #84](https://github.com/leynos/jobsworth/pull/84) targets #70
(`5664cf9cd6e2cf9ac89df4bd5b69e2d12c3ef830`). The roadmap mandate authorizes
the pure implementation. The review repair below supersedes the first local
receipts. Hosted qualification of the repair is pending. Task 4.2.1 remains a
prerequisite for native integration and roadmap completion. See the coverage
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

On the initial implementation all eight local Make gates passed. Both Pylint
checks scored 10.00. The two-worker suite passed 571 tests. SlipCover replay
passed 571 tests and covered 5168 of 5372 lines (96.20%). Branch coverage is
unverified because the pytest hook rejected the installed signature. The
initial 95.99% run included unexecuted multiline assertion messages. Extracting
diagnostic sets and using shorter assertion messages preserved the assertions.
Hosted checks passed on that revision. Real scanner evidence and consumer
parity remain open. No policy or release decision was made.

## Review repair for #84

[Assessment 8203600142](https://github.com/leynos/jobsworth/pull/84#issuecomment-8203600142)
reviewed `9f78522c3c91e02c85832b72a1343c43379a792b` (tree
`5cc06cd36a07cc4331afb68c56d315fd6bbb8267`, plan blob
`f3da5fb76e7c3f1b22915a2657f2db33a3c55573`). Four new coordinate cases
reproduced false completeness. Reusing the policy file path and qualified rule
validators fixed all four. Keep stricter inventory exclusions for colons and
padded traversal segments. All 35 targeted cases passed. Removing the second
duplicate pointer diagnostic and the invalid coordinate diagnostic from a
parser error in memory failed both new exact diagnostic tests.

The repair passed formatting checks, lint, type checking, 579 tests, audit and
staged CodeScene. The separate replay with SlipCover 1.1.0 passed the same 579
cases, covering 5,189 of 5,393 lines (96.22%). Branch coverage remains
unverified. Reuse of the existing policy validators and diagnostic types kept
the change to 305 net code and feature lines across the full eight-file draft.
No dependencies or scanner integrations changed.

## Supplied evidence boundary and properties

The review of `fb8e992` accepted the repaired coordinates and diagnostic
multiplicity. Its module documentation check and property warning called for
clearer adapter responsibilities and evidence beyond permutations. The existing
public records carry untrusted strings so a malformed record can still
contribute more than one diagnostic. Rejecting invalid records at construction
would lose that evidence. Keep these records at the adapter boundary and reuse
the shared coverage model. Only opaque keys, typed observations and diagnostics
cross into the shared summary. The adapter emits the standard coverage result
without invoking a process or setting its exit status. No second rule grammar,
pointer type or coverage model is needed.

For bounded multisets, completeness requires a nonempty collection of distinct
valid requirements, an equal sorted list of recorded keys and unique valid
pointers for passed or failed executions. Check this independently over
generated inputs and include a positive two-key witness in reverse order. For
each generated canonical path, perturb one component at a time and require
incomplete coverage. Keep the existing examples for precise diagnostic counts
and order.

The positive witness exposed two valid fixture pointers missing from the oracle
alphabet. Adding them restored agreement without changing the adapter. One
traced run exceeded an inherited documentation test deadline (201.23 ms against
200 ms). A private memory-backed test directory resolved that failure without
changing the deadline. After simplifying the oracle's conditional, all 37
focused cases, 581 full tests, formatting, lint, type checking, audit and
staged CodeScene passed. SlipCover 1.1.0 replayed 581 tests and measured 5,230
of 5,434 lines (96.25%). Branch instrumentation remains unverified. Hosted
review of this revision is pending.

## Revision note on formal review

Review 6556002751 requested structured documentation and path components from
pathlib. Document the supplied records, input bounds and failure contract. Keep
the existing canonical-path validator ahead of component extraction. A
normalized alias must still leave an invalid-pair diagnostic. Exercise direct,
repeated and trailing separators, dot aliases, padded components and literal
colons against aligned requirements and records. Compare with the previous
component predicate on a bounded corpus and recheck downstream integration
without changing any dependent branch.

Ruff 0.17.8 rejected private summaries without return sections and an explicit
raises section for the exception delegated to the shared text validator.
Preserve the single-sentence summaries and return documentation. Describe the
propagated exception in the public validator's notes. The leased coverage-r5
area retains both lint probes. No suppression or redundant catch and rethrow is
required.

The 45 focused tests passed before and after the component change. For path
lengths of one to four components, the previous and current predicates agreed
on all 69,904 combinations over a 16-element alphabet including spaces,
separators, traversal, Unicode and literal dot prefixes. This finite comparison
cannot establish arbitrary equivalence. The duplication gate prompted reuse of
a shared aligned-pair fixture across the path tests.

All nine Make gates and staged CodeScene passed. The ordinary two-worker run
and one-worker SlipCover replay each passed 589 tests. The default XML measured
5,246 of 5,450 lines (96.26 percent) across tracked modules with tests. The
vendored gate was absent from the report. Including the environment gives
46,955 of 89,532 lines. Branch coverage remains unverified. The runtime and
test tree identifiers for this revision are
`6a54e6ff4d321b0008fb4990eecd253abb1f22bb` and
`8f3c5b6c73514a18acf78931dac5affa80b57241`. The branch uses 473 net code and
fixture lines across the eight-file draft.
