# 2.1.3 Aggregate coverage and diagnostics independently

Status: Independent library qualified. Package integration qualified locally.

## Purpose / big picture

Callers need one process status without losing secondary causes. Implement the
pure decision boundary independently. Keep the roadmap open for 1.2.2 and 2.1.2
integration, native evidence retention and the audit command.

## Constraints

Use Python 3.14 without new dependencies, I/O, scanners or CLI changes.
Preserve ADR 0001. Treat required coverage separately from blocking findings.

## Tolerances (exception triggers)

Escalate beyond 1,000 net code lines, 16 files, a new runtime dependency or any
change to the status contract.

## Risks

Empty required inventories can pass vacuously. Missing, duplicate or unexpected
observations can hide gaps. Retain every supplied diagnostic.

## Progress

- [x] 2026-12-29. Check design and search for existing aggregation.
- [x] 2026-12-29. Implement and qualify the independent library.
- [x] 2026-12-29. Review M2 using evaluation pack `pk_poln4poa`.
- [x] 2026-12-30. Integrate and qualify package decisions on the repaired
      parent.
- [ ] Integrate with the audit command after prerequisites land.

## Surprises & discoveries

The referenced repository layout guide is absent at 560fa553. Use the contents
index and design directly.

## Decision log

Use immutable records and deterministic sorting. Reject empty requirements as
incomplete because no capability was established.

## Outcomes & retrospective

This branch cannot establish scanner or consumer parity.

## Context and orientation

Read docs/jobsworth-design.md lines 196–206 and docs/roadmap.md task 2.1.3.
Wyvern found no equivalent aggregator. Put the pure result in
jobsworth/outcomes.py and behavioural witnesses in tests/.

## Conformance basis

Goal G4 requires honest coverage. The domain receives explicit observations and
diagnostic identifiers from adapters. It cannot grant an exception.

## Verification plan

### Abstract model

Given required capability keys, observations and reported problems, compute the
maximum applicable code and return sorted evidence with multiplicity.

### Invariants and lemmas

Exact key equality, unique observations and complete states are necessary for
complete coverage. The maximum over 0, 1, 2, 3, 4 and 130 respects precedence.
Maximum and canonical sorting commute with permutation. Neither can erase the
diagnostic multiset. Removing a required observation forces at least 2.

### Axioms (trusted, not verified here)

Callers supply typed values and trustworthy requirements. Input decoding and
evidence authenticity remain outside this function.

### Methods per obligation

Exercise all simultaneous problem combinations against an ordered oracle,
coverage mutations and generated permutations with pytest and Hypothesis.

### Formal verification decision

The following results are exhaustive only within their explicit bounds. No
unbounded proof is claimed. The executable checks in
`tests/test_outcome_properties.py` call the actual Python reducers. Prefer
these small products to symbolic execution through data classes and tuple
sorting. For stronger proof, model the count and ordering laws independently
and prove a refinement from the Python implementation before relying on that
model.

- Precedence is proven for the existing 32 presence combinations by the
  unchanged `test_precedence` table. Declaration order is the domain order.
- Coverage and removal are bounded-checked for `jobsworth.outcomes.summarize`
  with two required keys, each absent or in any of the three coverage states.
  Check every ordering of both inputs. Missing either key forces incomplete.
- Permutation and multiset preservation are bounded-checked for all 27
  ordered diagnostic triples over three priorities. For
  `jobsworth.package_outcomes.summarize_packages`, enumerate all 85 sequences
  of length zero through three over two capabilities and two dispositions
  sharing one coordinate. Per-key counts determine the expected collisions and
  blocks independently of row order. Compare the entire sorted result.
- Larger key spaces, concurrent gaps and distinct coordinates remain sampled
  by Hypothesis. These checks do not prove scanner or adapter behaviour.

### Suggested BDD features

Show a blocking finding alongside partial coverage, then interruption.

## Plan of work

### EP-M1 Independent result

Commit this plan, add tests and the evaluator, document the internal contract
and record receipts. A reviewer can replay all examples without a scanner.

### EP-M2 Package status integration

After the parent pull request is available and #70 is retargeted, preserve the
old head in a recovery ref. Merge the published evaluation branch without
rewriting either history. Preserve both developers' guide additions. Stop on
unexpected conflicts, aborting only this merge. Gate and push the revised plan
checkpoint before writing code. Account against that integrated parent using
`git diff --numstat`. M1 used 246 code and feature lines and five files. The
original 500-line and eight-file ceilings applied until the PR 70 review.

Add `summarize_packages` in `jobsworth/package_outcomes.py`. The caller
supplies required keys, independent observations, a sequence of capability key
and `PackageDecision` pairs, and existing diagnostics. One observation can have
zero or many decisions. A complete observation with no findings needs no
synthetic decision. A decision without an observed key is incomplete. The
caller owns exhaustive binding of normalized facts to the original evidence and
keeps the immutable traces. Never infer coverage from the decision count.

For each pair emit a blocking reason for a missing match and an independent
incomplete reason for every occurrence evidence gap, including missing or
malformed coordinates. Detect repeated report digest and pointer coordinates
within one capability and inconsistent evaluation instants. Keep diagnostic
keys free from raw report values and malformed coordinates. Delegate all
capability checks and precedence to `summarize` once. The result is a sorted
multiset union of the original and derived diagnostics. Permutations preserve
that union and its maximum status. A match can remove only its own blocking
reason. No result can remove an independent coverage failure.

Run `pytest tests/test_package_outcomes.py` before and after adding the
function. Expect missing API failure first, then passing tests. Use the real
evaluator and include a behavioural case with an accepted occurrence and a
missing required capability. Exercise complete empty reports, empty required
keys, several occurrences per key, unknown keys, missing source and pointer,
duplicate coordinates, overlapping grants, mixed instants and simultaneous
statuses 1, 2, 3, 4 and 130. Check multiplicities, safe diagnostics and
permutation invariance. Independently disable the acceptance and evidence
guards in disposable copies. Require targeted assertion failures and verify
unchanged primary files. Run the gates below plus `make audit`, line coverage
and CodeScene on the integrated candidate. Record the results here.

This milestone depends on the pure package evaluator for 1.2.2 integration.
Task 2.1.2, native evidence retention and the audit command remain outstanding.
Keep 2.1.3 unchecked.

## Milestones and plateaus

Publish the library milestone independently. Defer command integration.

## Concrete steps

From the repository root run make fmt, make check-fmt, make lint, make
typecheck, make test, make markdownlint and make nixie sequentially. Record any
unavailable checks explicitly.

## Validation and acceptance

All combinations and coverage failures must return the specified status while
retaining every problem. Verify a reversed precedence mutation fails.

## Idempotence and recovery

Repeat pure tests safely. Revert the isolated implementation commit to roll
back without changing stored evidence or policy.

## Artefacts and notes

Context pack pk_finq2bkt records the design boundary.

## Interfaces and dependencies

Both calculations accept typed records and return an immutable summary. No
installation or tool invocation occurs during evaluation.

## Revision note

Expert review clarified that requirements remain a sequence through duplicate
validation. Callers pass only required observations, filtering optional extras
before evaluation. Test empty requirements separately as a conservative library
assumption pending integration. These refinements leave the CLI deferred.

The implementation now covers the independent result. The full formatting,
lint, type and test targets above passed with 73 tests. SlipCover measured 553
of 570 lines (97.02%). Its pytest hook warned that branch measurement could not
activate, so branch coverage remains unverified. Substituting `min` for `max`
in memory failed exactly the 26 precedence cases with two or more problems. The
six remaining cases passed as expected. No dependency audit or scanner
qualification was performed. CLI and consumer evidence remain outstanding.

## Package integration receipts

Checkpoint df0bd92 retained both histories and both guide sections. The focused
tests initially failed because the new API was absent. All nine subsequently
passed. A second ordinary merge incorporated the scope repair from parent
e75b6e8. Comparing the staged patch before and after that merge showed only the
changed guide blob identifiers. Against that parent the branch adds 440 Python
and feature lines and eight files including this plan.

In two disposable copies with verified local import origins, disabling the
unaccepted branch failed test_blocking and dropping occurrence evidence gaps
failed test_overlap. Each test produced one assertion failure. The original
module digest stayed unchanged. Earlier coverage measured 95.92% with all
production outcome lines covered. Naming expected and actual values kept the
assertions and their failure text while avoiding multiline messages that only
execute on failure. An inherited documentation timing property took 376 ms and
then 2.60 ms on the same input with six workers. Using two workers retained its
200 ms deadline.

On the repaired parent all eight Make targets passed with 542 tests, two
workers and private memory-backed test input directories. SlipCover 1.1.0
measured 5,005 of 5,208 lines (96.10%) against 96.04%. Branch instrumentation
remains unverified after the pytest hook warning. The staged CodeScene delta
was clear. Local actionlint leaves ShellCheck integration to hosted CI. The
audit command and scanner integration remain outstanding.

## Package status review follow-up

The
[assessment](https://github.com/leynos/jobsworth/pull/70#issuecomment-8202903298)
identified two missing integration witnesses. Exercise statuses 1, 2, 3, 4 and
130 in a single call, requiring interruption and the exact ordered diagnostics
including both blocking occurrences. Pass an absent pointer through the
evaluator with all other facts fixed and verify that the summary retains the
rejection and incomplete evidence. No runtime contract changed.

All 11 focused tests passed. In separate disposable copies, retaining only the
first caller diagnostic preserved interruption but failed the combined
diagnostic assertion. Dropping occurrence gaps changed the absent-pointer
result to blocking and failed its status assertion. Both copies imported their
own module. The original source digest remained unchanged.

The review candidate adds 34 test lines for a total of 474 code and feature
lines within the eight files. All Make gates passed. The inherited refresh
property took 1,212.91 ms and then 0.90 ms with two workers. One worker
retained the 200 ms deadline and passed all 544 tests. SlipCover reported 5,030
of 5,233 lines (96.12%) with the branch hook warning still present. The staged
CodeScene delta was clear.

## Revision for PR 70 review

Merge the evaluated parent c83de3f into 5664cf9. The predicted and actual
pre-edit tree matched c7838ae. The recovery bundle verified in leased
`outcomes70r` evidence.

The existing 474 code lines leave 26 for two independent properties and the
user guide requires a ninth file. Under the owner's standing instruction double
500 to 1,000 lines and eight to 16 files. Reuse Hypothesis, the existing
decision fixtures, and standard tuple counts. Keep one test module for both
generated oracles rather than duplicating strategies or inventing a new fixture
framework. No extra dependencies or process adapters.

The public Exit integer values remain stable for downstream callers. Treat
declaration order as logical precedence, independently of numeric encoding. No
code here terminates a process. The predecessor now translates timestamp text
in package admission. Keep that conversion out of this module.

The duplication gate identified a production-shaped generator in the first
oracle. Replace it with state-specific grouping and explicit expected reasons.
Extract that grouping to remove the subsequent CodeScene complexity finding.
The final staged delta was clear. All nine Make gates passed including 559
tests on one worker. The first coverage run hit the inherited documentation
deadline. The final separate SlipCover 1.1.0 run passed 559 tests at the
original deadline and covered 5,179 of 5,387 lines (96.14%) including tests.
Branch coverage remains unverified.

Four isolated mutations removed missing-key detection, ignored one duplicate,
ignored the second instant or discarded the capability from the coordinate.
Each failed the intended count assertion. Overlays passed 113 matrix cases from
034da30 and 37 coverage cases from 6f48fd0. Leased evidence is under
`outcomes70r`. Relative to c83de3f the candidate adds 601 code and feature
lines, 43 guide lines and nine non-plan files. Hosted verification is pending.

## Revision for generated identifier coverage

Assessment 8208441322 found that the count models sampled only fixed names and
Boolean-derived coordinates. Generate fresh shared pools of Unicode keys,
escaped pointer tokens and 32-byte report digests for every example. Reuse pool
entries within each example so repeated and missing observations remain
possible. An independent dimension witness changes one coordinate at a time and
then repeats the first occurrence. Require exactly one duplicate. This retains
the existing count oracles and admitted package fixture.

The ordinary integration of 79d2100 into b92ab0a matched the predicted tree
6354aad before edits. Leased evidence directory `70r2` holds the verified
recovery bundle. The parent improves tests only. No status, admission or other
runtime contract changes.

All nine Make gates passed with 561 tests and one worker. The staged CodeScene
check was clear. A stale coverage environment lacked Cuprum and
semantic-version, so its collection failure does not count. The locked project
environment with SlipCover 1.1.0 via offline uv passed all 561 cases using four
xdist workers. Coverage was 5,246 of 5,440 lines (96.43 percent), including
tests. The pytest hook warning leaves branch coverage unverified.

Six isolated mutations removed missing-key detection, ignored one duplicate,
discarded a second instant or omitted each of the three coordinate fields. Each
failed the intended count or distinctness assertion. This revision uses 662
code and feature lines, 43 guide lines and nine non-plan files relative to
79d2100. Hosted assessment remains pending.

## Revision for bounded verification

Review of c95eff2 requested bounded evidence. The ordinary integration of
8bebe5b produced the predicted tree be9c1a5 before edits. The verified recovery
bundle is in leased directory `70bounded`.

Keep the public `Exit` values because changing them would break the accepted
library contract. The reducer ranks by declaration order and returns a value
without terminating a process. Process termination belongs to the calling
adapter. Introducing a parallel enum and conversion table for the same six
values here would create a second source of truth. No audit command or
process-status adapter is introduced by this test revision.

The duplication gate flagged a repeated import block. Keeping the bounded
checks beside the sampled properties removed it. A lookup table replaced nested
conditionals after CodeScene review. Six isolated mutations lost a missing key,
returned unsorted evidence, reversed priority, erased repeated diagnostics,
merged unrelated coordinates or omitted a second blocking reason. Each broke
the corresponding bounded check.

All nine Make gates and staged CodeScene passed with 565 tests. The four-worker
coverage replay exceeded the inherited lifecycle property deadline (421.25 ms,
then 0.04 ms). One worker with private temporary storage passed all 565 tests
under the same 200 ms deadline. SlipCover 1.1.0 measured 5,310 of 5,506 lines
(96.44 percent), including tests. Its pytest hook warning leaves branch
coverage unverified. Relative to 8bebe5b this revision uses 742 code and
feature lines, 43 guide lines and nine non-plan files. The later test-only
parent 99d17e6 was outside this local qualification. Hosted checks remain
pending.

## Replacement base for the local audit slice

[Issue 117](https://github.com/leynos/jobsworth/issues/117) puts a working
local audit ahead of remote authority. This branch replays the exclusive
changes of #70 (`fcdb064` against #75) on the replacement evaluation branch
`roadmap-2.1.3-evaluation-s1`. Earlier sections describe the original branch
and its evidence.

The replacement at `ac99906` passed every Make gate locally with 820 tests.
Hosted CI passed the same 820 tests with 96.42 percent coverage, and hosted
CodeScene and act validation passed. Branch coverage remains unverified,
because SlipCover could not activate its pytest hook.
