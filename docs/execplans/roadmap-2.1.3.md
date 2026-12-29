# 2.1.3 Aggregate coverage and diagnostics independently

Status: Independent implementation qualified. Integration pending.

## Purpose / big picture

Callers need one process status without losing secondary causes. Implement the
pure decision boundary independently. Keep the roadmap open for 1.2.2 and 2.1.2
integration, native evidence retention and the audit command.

## Constraints

Use Python 3.14 without new dependencies, I/O, scanners or CLI changes.
Preserve ADR 0001. Treat required coverage separately from blocking findings.

## Tolerances (exception triggers)

Escalate beyond 500 net code lines, eight files, a new runtime dependency or
any change to the status contract.

## Risks

Empty required inventories can pass vacuously. Missing, duplicate or unexpected
observations can hide gaps. Retain every supplied diagnostic.

## Progress

- [x] 2026-12-29. Check design and search for existing aggregation.
- [x] 2026-12-29. Implement and qualify the independent library.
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

Finite exhaustive cases and permutation properties suffice for this bounded
decision table. No additional compiler or proof assumptions are needed.

### Suggested BDD features

Show a blocking finding alongside partial coverage, then interruption.

## Plan of work

### EP-M1 Independent result

Commit this plan, add tests and the evaluator, document the internal contract
and record receipts. A reviewer can replay all examples without a scanner.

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

The sole public calculation accepts typed records and returns an immutable
summary. No installation or tool invocation occurs during evaluation.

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
