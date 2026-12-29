# 5.2.2 Prove universal dependency ancestry

Status: Supplied graph integration verified. Capture remains pending.

## Purpose / big picture

A reviewer can distinguish a proven ancestor cut from a surviving route and
from insufficient evidence. This library milestone starts independently. Final
acceptance requires 5.2.1 to supply a compatible Cargo graph.

## Constraints

Keep this pure Python 3.14 logic free of command execution, policy decisions
and new dependencies. Preserve ADR 0001 and all application removal checks.

## Tolerances (exception triggers)

Escalate beyond 650 net code lines, 10 files, a new runtime dependency or
changes to the evidence contract. Stop on any oracle disagreement and diagnose
before publishing.

## Risks

A disconnected target could pass vacuously. Check original reachability.
Collapsing sources could hide an alternate route. Retain opaque package IDs.

## Progress

- [x] 2026-12-29. Confirm design and challenge with Wyvern and expert.
- [x] 2026-12-29. Implement the predicate and oracle. All 37 tests pass.
- [x] 2026-12-29. Bind the 5.2.1 adapter. All 99 tests pass.

## Surprises and discoveries

The CodeGraph index reflects a sibling branch. No existing ancestry predicate
was found. The repository layout page is absent on main.

## Decision log

Wyvern recommended explicit unknown evidence and source twins. Expert review
added a four-node diamond and a zero-edge target path. Include both.

## Outcomes and retrospective

The oracle exercises 98,824 combinations. An in-memory mutation returning
`PROVEN` unconditionally failed on empty roots as expected. No consumer parity
claim.

## Context and orientation

Read section 6 of docs/jobsworth-design.md and task 5.2.2 of docs/roadmap.md. A
root is an audited workspace package. Each directed edge points from a package
to a dependency. A cut intersects every route before the target.

## Conformance basis

The terms of reference require honest incomplete evidence. The graph producer
owns identity and selection. The domain owns only the path decision.

## Verification plan

### Abstract model

For finite vertices V, edges E, roots R, target t and approvals A, first
require a reachable target and complete evidence. Return unknown otherwise.

### Invariants and lemmas

Each visited vertex has one parent except roots. Queue insertion marks it
visited, bounding insertions by the vertex count even on cycles. Removing A
minus t preserves exactly the paths avoiding approved proper ancestors. A
surviving walk contains a simple path by cycle erasure. Reverse parent links
reconstruct such a witness. Sorted traversal breaks ties consistently.

### Axioms

Trust the producer to bind exact source IDs, platform, features and roots.
Missing or incompatible evidence arrives as None.

### Methods per obligation

Enumerate all directed graphs through three vertices, including self-loops,
root subsets, approvals and targets. Compare with simple path enumeration and
check returned witnesses. Exercise incomplete adjacency separately.

### Formal verification decision

Use executable exhaustive checks and the argument above. A Rust bridge would
add a packaging boundary without verifying the executing Python code.

### Suggested BDD features

A source-qualified diamond survives one approval and fails to survive both.

## Plan of work

### EP-M1 Pure predicate

Add jobsworth/ancestry.py and tests under tests/. Use a structural view of the
agreed graph pending integration. Confirm the oracle catches a deliberately
incorrect result using a negative control.

### EP-M2 Integration and delivery

Bind the validated graph, replay tests, document limitations and deliver a
draft against the verified producer. Leave the roadmap open until evidenced.

## Milestones and plateaus

EP-M1 is independently testable. EP-M2 depends on task 5.2.1.

## Concrete steps

From the repository root run make fmt, make check-fmt, make lint, make
typecheck, make test, make markdownlint and make nixie sequentially. Record any
unavailable checks separately.

## Validation and acceptance

Require no disagreement and no fabricated witnesses. Check unknown for a
missing leaf and a disconnected target. Run hosted checks on the pushed head.

## Idempotence and recovery

Tests are deterministic and side-effect free. Revert the bounded change to
withdraw the predicate. Retain the plan and repeat gates after replay.

## Artefacts and notes

Record receipts here and in the leased marathon ledger.

## Interfaces and dependencies

The producer supplies roots and edges keyed by exact Cargo IDs, including leaf
entries. The predicate returns a verdict and a tuple of witness IDs.

## Revision note

Initial reviewed plan separates the proof from graph admission.

The independent oracle now covers all directed graphs through three nodes. The
producer integration remains pending.

Replayed on the supplied metadata adapter at `593d8b18`. The only replay
conflict concerned adjacent developer guide additions. Both sections were
retained. A recovery bundle preserves `55889e0`. Use the real `CargoGraph` for
both exhaustive checks and integration tests. Capture and operational
qualification depend on task 2.1.2 and remain outside this milestone.

The integrated case verifies an exact surviving source, a proven root cut and
an unknown result after a platform mismatch using the same supplied bytes.
