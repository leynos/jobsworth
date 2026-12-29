# Admit a selected Python lock inventory (2.2.1)

Status: Approved for planning and execution by the owner. Reviewed.

## Purpose / big picture

A caller supplying a Python manifest, lock, explicit environment and selected
groups needs the exact packages reachable under that selection. Distinguish an
excluded development dependency from missing source evidence. A failed
admission must never become a valid empty inventory.

## Constraints and traceability

Follow roadmap task 2.2.1 to deliver G4 and G5 of the terms of reference. Apply
sections 2–4 of the design and ADR 0001. Build on #74 at `cb6e745`. Task 2.1.3
remains open. Deliver the independent inventory only and leave 2.2.1 unchecked
pending integration. Do not execute consumer code, fetch dependencies, resolve
live inputs, run scanners or change policy. Use Python 3.14 and existing
packaging. No runtime dependency changes.

## Tolerances (exception triggers)

Allow 1,900 net code lines including tests, 16 files excluding this plan, and
200 guide lines. Escalate a new dependency, incompatible design change, or
projected overrun before implementation of that change.

## Risks

Implicit host markers, duplicate names, local paths and partial selection can
all create false certainty. Fail closed on unsupported input. Treat raw bytes
as untrusted and return bounded diagnostic codes without raw source values.

## Progress

- [x] 2026-12-29. Reconcile design, dependencies and Ghillie input shapes.
- [ ] Review and publish this checkpoint.
- [ ] Implement and qualify admission, traversal and failure controls.
- [ ] Replay Ghillie and record publication evidence.

## Surprises & discoveries

Ghillie at `c5ef8f02139440b57bda5f9dcd87271016dcc667` has 58 lock records
including the editable root, 55 registry records and two Git records. Its dev
group selects an extra on py-pglite. Merely enumerating package records would
include edges whose markers are false.

## Decision log

Support a single root, uv format 1 revision 5, exact registry or pinned HTTPS
Git identity and explicit marker values. Reject unsupported workspace shapes,
multiple candidates for one canonical name, unbound local dependencies and
unknown groups. Separate decoding supplied bytes from pure graph selection.
Record input digests independently of group selection. Do not claim wheel
availability or lock regeneration equivalence.

## Outcomes & retrospective

Pending implementation. No consumer gate or production policy changes.

## Context and orientation

The package has structural exception validation but no uv inventory reader. Add
focused Python profile modules under jobsworth and tests under tests. Keep
package records separate from grants. The caller supplies both byte strings,
never paths. Read the user and developer guides before updating them.

## Plan of work

First add red tests for the public entry point and explicit failure outcomes.
Decode bounded TOML and validate the root and group declarations against the
locked direct requirements. Use packaging for names, versions, requirements and
markers. Select runtime and requested groups independently, carrying group
provenance and extra activation through the closure. Sort output
deterministically. Add property tests, behaviour scenarios and negative
controls. Document the admitted subset and retained limitations.

Require a complete explicit PEP 508 environment and compatible manifest and
lock Python constraints. Require matching root name and version, group and
marker partitions, extras, direct version bounds and unique candidates. Bind
Git URLs and immutable revisions from both inputs. Reject empty runtime or
requested group closures. Retain all group memberships and distinguish direct
from transitive and extra activation. Verify representative direct and
transitive packages independently on Ghillie.

Cap each input at 8 MiB, decoded nesting at 32 levels, package count at 4096
and total edges at 16384. Require exact HTTPS Git host, path and full commit.
Exercise Linux and Windows marker differences, propagated extras and runtime
and dev identities. Report unsupported and excluded records, and challenge
reachability with generated graphs of up to six vertices.

## Proof sketch

Assume a validated finite index and complete marker environment. Each queued
state identifies a reachable package, selected group and optional extra. Seed
only the root's applicable direct edges. Each expansion follows exactly the
active edges of a reachable state. Induction on path length proves
completeness, and induction on expansion proves soundness. A visited set bounds
expansion by distinct states, including cycles. Reject missing targets before
publishing. Compare generated small closures with an independent fixed-point
oracle. Change individual marker, group, version, revision, source, ambiguity
and extra facts to test sensitivity.

## Milestones and plateaus

Publish this plan as a checkpoint. Publish one implementation milestone after
the full local gates and pilot replay. The lead maintains the draft stack.

## Concrete steps

From the roadmap-2.2.1 worktree run focused pytest selections before and after
implementation. Run make fmt, make check-fmt, make lint, make typecheck, make
test PYTEST_XDIST_WORKERS=6, make audit, make markdownlint and make nixie
sequentially with logs. Inspect DF12, CodeScene and line coverage. Use private
memory-backed test data only. Compare the pinned Ghillie pyproject.toml and
uv.lock under runtime and dev selections at Python 3.14 on Linux. Record
hashes, counts, Git identities and limitations.

## Validation and acceptance

Require non-empty runtime selection, extra activation, group exclusion,
platform variation, cycles and precise failures. Invalid data yields no partial
inventory. Replay identical inputs twice. Independent checks must verify source
and selected membership, beyond comparing counts.

## Idempotence and recovery

All selection is in memory. Repeat from immutable input bytes. Revert the
feature commit to recover the prior public surface. Preserve failed receipts in
leased scratch and leave consumer files untouched.

## Artefacts and notes

Keep raw pilot inputs in leased cache pilot-inputs-5037 only. Store sanitized
receipts in leased evidence marathon-5037.

## Interfaces and dependencies

Expose an immutable selection and an admission result from the Python profile.
The TOML adapter consumes bytes. Pure selection performs no I/O.

## Revision note

Revision 2 incorporates binding and bounds review and records the independent
inventory boundary and early Ghillie probe.
