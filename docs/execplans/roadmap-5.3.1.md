# Exercise supplied package interactions (5.3.1)

Status is approved after review under the owner's standing implementation
authority.

## Purpose / big picture

Prove that matching a package grant cannot hide a known coverage failure, even
when overlapping grants change eligibility at expiry. Keep roadmap 5.3.1 open.
Its prerequisites 3.2.3, 4.1.3, 4.2.6, 5.1.2 and 5.2.2 require later
integration evidence.

## Constraints

Only tests of supplied facts and this plan may change. Do not fetch policy,
invoke scanners, change runtime code, grant exceptions or touch consumers.
Partial package coverage models the reported consequence of suppression. Failed
authority coverage models a reported outage. Neither exercises the producer,
stale cache handling or propagation from a real failure.

## Tolerances (exception triggers)

Escalate before exceeding 450 net test lines or four files including this plan,
changing dependencies, changing production behaviour or relaxing a gate. Stop
and report a contradicted contract after preserving a red test.

## Risks

Fixture drift could make every case reject. Require a positive witness and
exact counts by exit. An oracle that calls the evaluator to derive expected
results would conceal defects. Derive expectations from independent case labels
and compare exact match identities, reasons and diagnostics.

## Progress

- [x] 2026-12-29 23:25 UTC. Reconciled base and evaluator with planning peer.
- [x] 2026-12-29 23:26 UTC. Checkpointed challenged plan at `2dafe4f`.
- [x] 2026-12-29 23:28 UTC. Verified 112 focused tests including two
  behavioural examples, histogram and empty-source control.
- [x] 2026-12-29 23:31 UTC. Verified the finite matrix for publication.
  The implementation remains a preliminary slice of 5.3.1.

## Surprises & discoveries

The existing overlap test injects a gap after evaluation. Exercise actual
decisions with independently supplied coverage instead.

## Decision log

Use public package evaluation and summary functions together. Retain every
assessment even when the outcome is incomplete. Keep the tests independent of a
particular policy transport.

## Outcomes & retrospective

The 108 combinations yielded five clear, 13 blocking and 90 incomplete. There
were 88 unaccepted, 36 missing-source, 54 partial and 54 failed diagnostics. An
in-memory replacement of temporal reasons with the empty tuple failed the exact
match identity assertion at expiry. Forcing the summary status to clear with
simultaneous package and authority gaps failed the coverage precedence
assertion. The unmodified suite then passed. No scanner, release or migration
evidence is implied.

## Context and orientation

Branch `roadmap-5.3.1` starts at PR #70, `5664cf9`, on `roadmap-2.1.3`. Use the
typed occurrence and policy examples in `tests/package_examples.py` and
existing ledger fixtures. Ownership of coverage remains separate from the
occurrence evaluator.

## Conformance basis

Follow [roadmap 5.3.1](../roadmap.md), [design](../jobsworth-design.md) for
expiry and exit precedence, and
[ADR 0001](../adrs/adr-0001-scanner-and-policy-boundary.md) for the scanner
boundary. Preserve the pure domain and its existing ports.

## Verification plan

Assume one well-formed occurrence and two required capabilities. Enumerate the
Cartesian product of three instants (one microsecond before expiry, exact
expiry and one microsecond after), three alternatives (absent, longer-lived and
withdrawn longer-lived grant), three source states (exact, changed and absent),
two package states (complete or partial) and two authority states (complete or
failed). Exercise all 108 combinations.

An exact source permits the first grant only before expiry and the second only
when present and active. Check withdrawal, expiry and mismatch reasons
independently. Unknown source adds a gap. Incomplete evidence always wins,
otherwise a non-empty eligible set passes and an empty set blocks. Assert exact
sorted diagnostic multiplicity, retained observations, both input orders and a
separately calculated exit histogram. Only 18 cases have both coverage states
complete and known source. The three before-expiry exact cases and two later
exact cases with an active alternate clear. The other 13 block and the
remaining 90 are incomplete. Assert 36 rows per ternary value and 54 per binary
value. Require one partial and one failed diagnostic when both apply, 54 each
overall, 36 missing source and 88 unaccepted. Compare entire outcomes under
permutation. A changed source is a known mismatch. Check empty source
separately against absent source. Exhaustive enumeration suffices for this
finite model without a proof runtime.

### Behavioural examples

Given an active alternate and an expiring grant, when the instant reaches
expiry, then only the alternate matches. Given the same pair and partial
coverage, when authority also fails, then both gaps survive and the overall
status is incomplete. Given changed source with complete coverage, when both
grants are active, then neither authorizes and the status blocks.

## Plan of work

Checkpoint this plan after challenge and documentation gates. In one
implementation milestone add the independent oracle, enumeration and
behavioural witnesses. Demonstrate sensitivity by injecting private, in-memory
implementation faults in coverage and expiry handling and checking that the
expected assertions fail. Restore the original candidate before final gates.

## Concrete steps

Run `uv run --locked pytest tests/test_package_matrix.py` from this worktree
and expect all 108 combinations to pass, plus boundary checks. Delegate
sequential `make fmt`, `make check-fmt`, `make lint`, `make typecheck`,
`make test PYTEST_XDIST_WORKERS=2`, `make audit`, `make markdownlint` and
`make nixie` to the gate runner. Use private temporary test inputs. Record the
terminal results and staged delta before committing.

## Validation and acceptance

All enumerated states and behavioural witnesses must pass. Report observed exit
totals, deliberate failure controls and residual upstream obligations. Do not
infer native suppression or live outage handling from supplied states.

## Idempotence and recovery

Rerun with fixed instants and immutable fixtures. Restore only this task's test
edits if needed. Revert the test commit on a branch for published work.

## Artefacts and notes

Keep bounded logs with the leased marathon evidence. Record durable results
here without absolute paths.

## Interfaces and dependencies

Call `jobsworth.package_evaluation.evaluate_package` followed by
`jobsworth.package_outcomes.summarize_packages` with typed observations from
`jobsworth.outcomes`. Add no runtime dependencies.

## Revision note

Review added histogram, partition sizes and in-memory fault controls. Live
interactions remain outside this preliminary test milestone.

## Qualification receipt

After removing a redundant annotations import and sharing the positive control
with the empty-source test, format, lint including DF12, type check, 656 tests
with two workers, audit, Markdown lint and Nixie passed. CodeScene found no
staged issues. SlipCover reported 5,177 of 5,384 lines (96.16%). The pytest
branch hook warned about its incompatible signature, so branch coverage remains
unverified. The change adds 281 test lines across two files. No production code
changed. Native suppression, real authority outages and the prerequisite
integration matrix remain open.

## PR #83 review follow-up

- [x] 2026-12-29 23:37 UTC. Added the planned changed-source behavioural
  example. The matrix already covered this combination, but the feature omitted
  the readable witness. The scenario failed before the new step definitions and
  then all 113 focused tests passed. Starting from the overlapping positive
  control, change only the source and verify two explicit source mismatches
  plus a blocking outcome with complete coverage.

This revision retains the existing controls and all integration limitations.
