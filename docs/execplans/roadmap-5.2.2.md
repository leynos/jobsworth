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

The exhaustive model checks the public Python decision against permutations
through three vertices. Sample four to eight vertices with Hypothesis and
retain explicit cyclic, disconnected and equal-length examples. The concrete
model exercises Python set subtraction, sorting, queue operations and witness
tuples directly. Symbolic exploration of variable-size permutations would
multiply the path choices without giving a bound beyond the model. The argument
above is a proof sketch, not a machine-checked proof.

Treat termination, cycle erasure, deletion equivalence and ordered parent
reconstruction as tested assumptions. In the finite model each run must finish,
even on a self-loop. A simple route must exist exactly when a walk exists
because erasing a repeated segment preserves its endpoints. Filtering the
oracle's proper prefixes by disjointness therefore tests deletion without using
the production traversal. Queue order visits shorter prefixes first, then
ordered roots and ordered children choose the least prefix on a tie. First
discovery fixes that prefix. Compare the entire returned witness to the first
surviving permutation to test reconstruction and ordering.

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

## Larger graph checks

On 9abf60f, retain the exhaustive comparison of 98,824 combinations and reuse
its permutation oracle for larger inputs. The focused run generated 100 passing
graphs and exercised four fixed examples, including an eight-vertex cycle, a
disconnected component, a self-loop and ties between roots and between
children. Compare three approval choices on each graph. The new property
detected three isolated mutations that reversed root order, reversed child
order or deleted an approved target. Each produced the wrong witness on a fixed
example. No production code changed.

All eight Make gates passed with one test worker, including 100 tests.
SlipCover measured 867 of 901 lines (96.23 percent). Branch coverage remains
unverified. The change uses 280 net code and feature lines across four
implementation and test files, seven files overall. Capture and operational
qualification remain pending.

## Integrating the expanded edge contract

The ordinary merge of 2b05f60 into d61f271 produced tree
`1379cf551709e88b3ecd62c1cf4728587d9336ae`. Replaying the complete ancestry
patch from 593d8b1 onto 2b05f60 in a separate index reproduced that tree. Both
Weave resolutions in `tests/test_cargo_binding.py` retain the new dependency
names, kinds and targets in the successful and dangling-edge fixtures. The
ancestry integration test remains intact. A verified recovery bundle preserves
both parents.

All eight Make gates and staged CodeScene passed. The one-worker test run and
separate SlipCover run each passed 117 tests. Line coverage was 967 of 1,001
lines (96.60 percent). Branch coverage remains unverified. Only this plan
changed after the verified merge tree. Native capture and downstream
qualification remain separate.

## Selection switch integration and review

The leased ledger entry for 3311153 matches the prior parent, plan blob and
117-test receipt. Integrating schema parent 70d86b2 produced a8af04b9, also
reproduced by applying the complete ancestry patch in a separate index. The
adapter now checks both captured and expected feature switches. This revision
moves the existing frozen graph value into the domain. The adapter retains its
public constructor by re-exporting that value. This removes a type-checking
dependency without adding a provider abstraction or converting graph records
twice.

The bounded check now enumerates walks of zero to four edges, including
repeated vertices, for each directed graph through three vertices. Compare the
least surviving walk after deleting approved vertices other than the target
with the first simple path avoiding approved proper ancestors. A shortest walk
cannot repeat a vertex because removing the intervening cycle would shorten it.
On three vertices it therefore needs at most two edges. The longer walks
explicitly exercise cycle erasure. The public decision and reconstructed
witness must match the independent permutation oracle. For four to eight
vertices the comparison remains sampled. These bounds are explicit because a
symbolic search timeout would not establish exhaustion. The only external
assumption is correct producer binding. Beyond the finite model the lemmas
remain a proof sketch.

The reviewed implementation tree `1ef092108a4732f25e02bf59e42ee6c2fa532c2b`
passed all eight Make gates and staged CodeScene. The focused run passed 104
tests. The one-worker test and separate coverage runs each passed 135 tests.
SlipCover measured 1,008 of 1,044 lines (96.55 percent). Branch coverage
remains unverified. An isolated import confirmed the domain loads without the
adapter and both public constructors refer to the same value class. The change
uses 311 net code and feature lines across five files and eight files in all.
This receipt changes only the plan.

## Integrate the reviewed Cargo binding

The predecessor moved to cb3e299. Retain the single domain class and the
adapter alias. Transfer the reviewed attribute documentation to the domain
class. The adapter still owns the other three records and all admission checks.
Retain the pytest workspace fixture, reuse both source identities and exercise
the original positive, negative and incompatible cases. Keep the independent
graph oracle unchanged. Resolve the two conflicts using the archived projection
that passed 123 focused cases. Compare the public interface and the #79 trial
merge, then repeat the gates on the real tree. The verified bundle retains
d195988 for recovery.

The integrated tree `408fd8fc5ce787a7c1f6cfc4f3ca938fb3405bd3` passed 154
tests. Serial and one-worker SlipCover measured 1,153 of 1,203 tracked lines,
including tests. Both the binder and predicate had full line coverage. The
pre-existing three multiline ancestry assertions reported six uncovered lines
in their continuations and failure text. Name each result and the expected
route before comparing them. Preserve the three verdicts, exact counterexample
and all original messages. Measure the same scope again.

A redundant local alias exceeded the lint limit. Pass the fixture directly. The
three isolated mutations changed a proven or unknown verdict or reversed the
surviving path. Each triggered the same assertion message before and after the
rewrite. The unchanged oracle still checks the graph semantics.

Tree `e71c07b25ac2287d383de91b85e8a510d6d9a8cf` passed staged CodeScene and all
nine Make gates. The suite and a one-worker SlipCover run each passed 154
tests. The latter covered 1,157 of 1,203 lines in 15 tracked files (96.18
percent). The branch hook warning remains. The change uses 316 net code and
feature lines across nine files including documentation.

The rebuilt wheel SHA-256 remained
`87081083c2cfbd668fbd30cbd0d9aad852a82d5e88735f8701f6b82aedbabe8b`. All four
installed modules matched the archive and source on CPython 3.14.7. The domain
imported independently. Both graph names refer to the same class, and all
public Cargo record fields retained their documentation. Trial integration with
cd87a6a produced tree `69d5599f20b86d0d195160b17033448c038ed0db` and passed 213
focused tests. Only this plan receipt follows qualification.

### Integrate graph diagnostics, 30 December 2026

The review at cd83875 requested independent receipt checks. The leased marathon
ledger records the 154-test runs and 213 downstream cases. Comparing
e71c07b25ac2287d383de91b85e8a510d6d9a8cf with cd83875 shows only this plan
changed. Branch coverage remains unverified.

Integrate 4b246f6 with both guide sections and the existing graph alias. Keep
the upstream strict JSON decoder, diagnostic query and rejection controls
alongside the ancestry case. The domain predicate stays unchanged. The
resulting task adds 315 net implementation and test lines. A disposable overlay
of the resulting code and tests with 10197e6 passed 218 focused Cargo and
ancestry cases. Its only merge conflict was two additions to the users' guide,
outside the tested projection. Preserve both sections when updating the
downstream branch. No consumer graph is qualified.

The combined run passed 474 tests but measured 2,510 of 2,615 tracked lines,
below the 96.04 percent floor. Every ancestry runtime line ran. Four tests now
name their expected decision or result before asserting it. A new 1,500-package
cycle exercises a complete witness beyond Python's usual recursion depth, an
interior cut and an additional root at the target. All eight focused ancestry
cases passed. No coverage exclusions changed.

## Integrated qualification, 30 December 2026

The final combined tree `a7f41128d7a0c736efe6fefffb2f5635b0d72de9` is the tree
of commit `e9f5491af1cd010b37d1aceec3d6c0b6dc73b3dc`. All nine Make gates and
staged CodeScene passed. Both runs passed 475 tests. The 1,500-node cycle
covers the cut and an additional root. SlipCover measured 2,527 of 2,626 lines
in tracked measured files including tests. The vendored gate was absent. This
clears the 96.04 per cent floor. Branch coverage remains unverified. The lead
checked the leased ledger against the test logs and the measured paths. Hosted
lint and test, Actions validation and CodeScene also passed. The initial draft
is now open for formal review. Neither the finite oracle nor the proof sketch
establishes the completeness of a producer's graph.

## Integrate the separated Cargo domain, 30 December 2026

The merge of `f842d23` into `0a84d7a` conflicted in two headers. Retain the
upstream metadata and JSON adapters byte for byte. Import the existing
`DependencyGraph` as `CargoGraph` in the Cargo domain, so both public import
paths still expose the same class. This avoids a second graph or conversion.
Keep the upstream binding assertions and the ancestry test that distinguishes
the two source-qualified packages. The ancestry predicate and its independent
oracle are unchanged.

Before this note, tree `dbceeef48d2d7f418d974ab8fc4412a37588778d` passed 131
Cargo and ancestry tests. An isolated CPython 3.14 interpreter with `-I -S`
confirmed all four original class aliases and the shared graph identity.
Importing the domain alone did not load either adapter, JSON, hashing or path
handling. The task diff against `f842d23` uses 329 net code and feature lines
across nine files including this plan.

An archive of that tree plus all six code and test additions from `ffadc52`
relative to `0a84d7a` passed 225 Cargo and ancestry cases. This preview checks
downstream compatibility only. The downstream merge still needs its own
qualification. Consumer graph capture and hosted checks remain open.

Both full runs passed 513 tests. All nine Make gates and staged CodeScene
passed. SlipCover measured 2,805 of 2,914 tracked lines including tests,
excluding the unmeasured vendored script. Branch coverage remains unverified.
The offline CPython 3.14.7 wheel from 6c805e9 matched all 13 modules. Its
SHA-256 was `bec825f83cfbebf00ee7e07d542d5c02b94b32ec996c65f1252d9b71dde638fc`.
Dependency compatibility and all 131 archived Cargo and ancestry cases passed.

## Integrate domain selection validation on 30 December 2026

Merge `c65a816` into `9be5734`. The resulting tree
`09fc6c6aee3699704341b8f5f2704f3e05212976` matches the independent merge
preview that passed 134 Cargo and ancestry cases. The only domain change
relative to the parent replaces its graph definition with the shared
`DependencyGraph` import as `CargoGraph`. Weave reported a dangling name
because it missed that alias. A direct identity check confirmed both names
resolve to the same class. The parent selection rules and typed error remain
intact. This checks supplied graph integration only.

Tree `55ae737e75b9efa0be6b7c05b67b3a267638448c` passed the local gates, release
build and staged CodeScene. Both runs passed 517 tests. SlipCover measured
2,836 of 2,945 tracked lines with the existing rewrite warning. All 13
installed module digests matched. The fresh CPython 3.14.7 installation passed
134 Cargo and ancestry cases. The wheel SHA-256 was
`533a5cb8ffaa36b57ebe65c617a881631323df39fb599804e5680ee440b2ac2d`.
