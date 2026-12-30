# Admit a selected Python lock inventory (2.2.1)

Status: Inventory implementation locally qualified. Integration pending.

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

Allow 3,800 net code lines including tests, 16 files excluding this plan, and
200 guide lines. Escalate a new dependency, incompatible design change, or
projected overrun before implementation of that change.

## Risks

Implicit host markers, duplicate names, local paths and partial selection can
all create false certainty. Fail closed on unsupported input. Treat raw bytes
as untrusted and return bounded diagnostic codes without raw source values.

## Progress

- [x] 2026-12-29. Reconcile design, dependencies and Ghillie input shapes.
- [x] Review and publish this checkpoint.
- [x] Implement and qualify admission, traversal and failure controls.
- [x] Replay Ghillie and record local evidence.
- [ ] Qualify hosted checks and integration.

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
availability or lock regeneration equivalence. Reject set-valued marker
variables during decoding before any group selection.

## Outcomes & retrospective

Revisions 4–9 bind root metadata, bound traversal work, separate typed sources
and marker predicates, and reject unsupported marker variables. Ghillie replay
and seven original mutation controls remained unchanged. Revision 19 passed 126
focused cases. SlipCover passed all 575 tests and measured 5,467 of 5,671 lines
(96.40 percent). Branch coverage remains unverified.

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

## Real input witness

Ghillie commit `c5ef8f02139440b57bda5f9dcd87271016dcc667` supplied the
following exact SHA-256 digests.

- pyproject.toml
  `03e0326b30b6fd2be0a01cf4724ab8554eda0cb2de742a94dbfeac1360e16467`
- uv.lock
  `c3cfc465d903f7b59053ccaedf31267dbe088c0ba613be5cd2dee291330aec46`

Run admit_python twice per selection with CPython 3.14.0 on x86_64. Set
platform release and version to 1. Linux uses posix and linux. Windows uses nt
and win32. Compare each package against the locked name, version and source.
Independently seed each root edge set and add transitive names until stable,
including greenlet on both platforms and the two Windows-only dependencies only
on Windows. The dev extra asyncpg also has a direct dev edge. Synthetic tests
separately require a unique extra dependency.

| Target  | Groups          | Selected | Excluded |
| ------- | --------------- | -------: | -------: |
| Linux   | Runtime         | 26       | 31       |
| Linux   | Runtime and dev | 55       | 2        |
| Windows | Runtime         | 27       | 30       |
| Windows | Runtime and dev | 57       | 0        |

All four inventories agreed on direct and transitive memberships with zero
unsupported records. The editable root is outside these totals. Runtime Git
identity femtologging used `691a73962df8f99308a82348d99c4f707c245e63`.
Development Git identity hecate used
`46f8c8798e7a80a3a1ab5a13c2a000a4423ffc12`. Changing one manifest Git revision,
lock fragment agreement, generation, registry to local path or direct version
constraint each yielded the expected error and no packages. Leased evidence
contains uv-pilot.py and uv-controls.py. These checks cover inventory only. No
package was installed from either input.

## Local qualification

Revision 3, 2026-12-29. The entry point initially failed to import. Focused
controls then exposed a missing extra marker context on ordinary dependencies
and a malformed registry host. Both regressions now pass. The complete
candidate passed make fmt, check-fmt, lint, typecheck, test, audit,
markdownlint and nixie. Staged CodeScene delta is clear. Two workers with
private memory-backed test data passed 510 tests after earlier inherited
Hypothesis deadline failures on shared resources. No deadline changed.
SlipCover 1.1.0 reported 96.23 percent line coverage. Its pytest hook warning
leaves branch instrumentation unverified. Local actionlint omits ShellCheck
integration. Hosted checks remain pending.

The implementation adds 1,089 code and feature lines and 52 guide lines across
nine non-plan files. No runtime dependency changed. Qualification logs have
prefix /tmp/uv221-fifth-. The scanner and audit prerequisites remain
outstanding. A selected package alone cannot determine a grant.

## Revision 4. Review corrections

Review 8202675101 identified two gaps. Compare every static direct requirement
against editable-root metadata, including bounds even when the chosen version
satisfies both sets. Reject missing, duplicate and unsupported metadata.
Require Git metadata to match the exact pinned URL without subdirectories.
Charge work for every attempted edge and activated extra before expanding it,
including repeated, ignored and cyclic edges. Reject the entire inventory on
exhaustion. Exercise the exact boundary and a fan-out graph.

The excluded-record counts are pilot comparison evidence. The inventory API
returns only selected records. A failed admission publishes none, so callers
cannot confuse a rejected input with an excluded dependency. Retain the pinned
pilot and all existing controls, then repeat full qualification.

## Revision 5. Review qualification

Red controls reproduced a stale jointly satisfiable bound, Git subdirectory
metadata and excessive repeated work. The corrected profile passes 74 focused
cases. The fan-out test spends 256 root units and traverses 255 ordinary edges
in each of 256 contexts. This admits exactly 65,536 units and rejects 256
outgoing edges with no partial result. Every reachable state requires at least
one charged unit, so this also bounds the visited set.

Replay of both original Ghillie inputs preserved all four inventories. Relaxing
aiosqlite from 0.22.1 to 0.22.0 or packaging from 25.0 to 24.0 while retaining
the original lock failed with `metadata_bounds`, including when dev was
unselected. The other five pilot mutations still fail as expected. A Git
subdirectory in manifest, lock source or root metadata fails closed. No new
input generation was admitted.

The full candidate passed 523 tests on two workers and repeated all 523 under
SlipCover. Line coverage is 5,122 of 5,324 (96.21 percent). Branch coverage
remains unverified due to the hook warning. Staged CodeScene delta is clear.
The revised branch has 1,253 code and feature lines and 63 guide lines across
nine non-plan files. Logs use /tmp/uv221-review- and leased evidence
uv221-review.

## Revision 6. Follow-up review

The live review banner at 31397e0 confirms the package, edge and Python
compatibility gaps. Test 4,096 and 4,097 total packages, 16,384 and 16,385
edges, and a consistent 3.13 environment against a 3.14 lower bound. Keep the
error reason exact. Challenge each guard with a disposable mutant.

Move lock source parsing and marker evaluation behind the adapter boundary.
Represent registry and Git identities explicitly and compare typed values
across manifest, lock and root metadata. Preserve the existing package source
accessor for callers. Exercise selection on typed nodes without TOML. Repeat
the Ghillie oracle to ensure exact source spelling is preserved.

## Revision 7. Exact boundaries and source values

The typed graph test initially failed to import GitSource. The adapter now
decodes each supported URL once and compares immutable repository and revision
values. Registry values retain their exact URL. Package.source remains
available as the original spelling, and Package.source_identity exposes the
typed value. Selection uses predicates bound to explicit marker inputs. The
domain test constructs nodes and predicates without TOML or packaging. Both
Ghillie source comparisons and all seven negative controls remained unchanged.

The public entry point admitted exactly 4,096 package records including the
editable root and rejected 4,097 and 4,098. It admitted 16,384 edges before
deduplication and rejected 16,385. A consistent 3.13.2 target failed the 3.14
floor. In five disposable copies, shifting each numeric guard one step in
either direction or bypassing the Python floor failed the intended test. Import
origins and single substitutions were checked. No collection failure was
credited. The leased evidence directory uv221-follow holds mutation and replay
receipts. Exact diagnostic assertions replace generic rejection checks.

The revision passed 81 focused cases and all 530 repository tests. The separate
SlipCover replay measured 5,231 of 5,436 lines (96.23 percent). The branch hook
warning prevents a branch coverage claim. The shared rejection helper resolved
a duplicate-test finding. DF12 scored 10.00/10 and the staged CodeScene delta
is clear. Logs use /tmp/uv221-follow2-. Totals are 1,459 code and feature lines
and 67 guide lines across ten non-plan files.

## Revision 8. Marker context

Review 8203248334 identified a selection-dependent admission error. Test
unsupported set-valued marker variables in optional edges of a development
package, both with and without that group. Check names independently of whether
an expression would be true. Quoted values and the singular extra variable
remain valid. Reject unsupported variables while decoding all edges, before the
first selection. Repeat Ghillie and the full local gates.

## Revision 9. Marker qualification

All ten unsupported marker controls failed before the repair, while a quoted
value control passed. All 92 focused tests now pass. Packaging normalizes the
expression. The adapter checks name tokens against the supported environment,
the singular extra and marker operators. Quoted values cannot introduce a
marker variable. Truth evaluation remains in the bound predicate.

All four original Ghillie selections and seven previous mutations replayed.
Adding either set-valued marker to the optional asyncpg edge in memory produced
`unsupported_marker_variable` and no packages under both runtime and dev
selections. The pinned inputs remained unchanged.

All eight Make gates passed with 541 tests. SlipCover repeated all 541 and
measured 5,258 of 5,464 lines (96.23 percent). Branch coverage remains
unverified because of the pytest hook warning. Both Pylint passes scored
10.00/10. Staged CodeScene delta found no issues. The 1,514 code and feature
lines, 70 guide lines and ten non-plan files remain within tolerance. Logs use
/tmp/uv221-marker- and leased evidence uv221-marker.

## Revision 10. Guard review

The saved testing assessment referenced 12ca988. The updated 7cac41a assessment
passed testing, but deleting each of seven admission guards in isolation left
all 92 focused tests passing. Add eight targeted examples to the existing
tables, including both absent and multiple project roots. Preserve exact
diagnostics and atomic rejection. Expand module documentation and reconcile the
outcome summary with the latest receipts.

## Revision 11. Guard qualification

The public admission tests now distinguish nested groups, noncanonical
partitions, unknown record fields, duplicate direct edges, root extras, missing
group metadata and missing or multiple editable roots. Each case requires its
exact rejection code and an empty package list. Repeating the seven isolated
guard deletions with verified import paths detected all seven. Six caused one
failure each and the root guard caused two. The unmodified 100 focused cases
passed. The production syntax trees were identical after removing module
docstrings.

All eight Make gates passed. Both full runs passed 549 tests. The pytest hook
warning precludes a branch coverage claim. DF12 scored 10.00/10 and the staged
CodeScene delta is clear. Ghillie replay retained the original four inventories
and all eleven negative outcomes. The branch uses 1,572 code and feature lines
and 71 guide lines across ten non-plan files. Logs use /tmp/uv221-guards- and
leased evidence uv221-guards. Hosted checks on this revision and audit
integration remain pending.

Revision 12 keeps the marker decision separate from the selection paragraph so
dependent guide additions merge independently.

## Revision 13. Validate marker comparisons

Review 8203593291 identified an unsupported comparison on an inactive
development edge. Reproduce the marker on selected and unselected edges,
including true disjunctions and false conjunctions. Use packaging's own
evaluator with explicit environment values to verify comparison support before
selection. Discard its truth result at admission and retain the predicate for
actual extra activations. Preserve valid version comparisons.

## Revision 14. Comparison receipts

Four runtime-only controls failed before the repair. Packaging 26.3 raised
UndefinedComparison for invalid operators even after a true disjunction or a
false conjunction. Admission now checks the explicit environment before
decoding edges. The same packaging implementation evaluates every parsed marker
once with the empty extra for support and again when selection needs its truth
value. A valid compatible-release comparison and activated extra still select
the driver.

The 108 focused cases and both runs of 557 tests passed. SlipCover measured
5,276 of 5,482 lines. Branch coverage remains unverified. All eight Make gates
passed and staged CodeScene found no issues. All four Ghillie inventories and
eleven previous negative controls remained stable. Six further in-memory
controls placed invalid comparisons on the optional asyncpg edge with and
without dev. Each returned invalid_input and no packages. Logs use
/tmp/uv221-comparison- and leased evidence uv221-comparisons.

## Revision 15. Clarify adapter boundaries

The live architecture review at 7cac41a identified uv serialization in the
selected domain package, packaging text in the edge record and shared error
vocabulary. Move the URL accessor to the application-facing result. Keep the
exact spelling and typed identity returned by admit_python. Keep marker objects
in the adapter-owned predicate. Compare parsed markers directly and expose
typed stable diagnostic strings at the application boundary. Prove matching and
mismatched marker declarations and preserve all previous receipts. No new
dependency, selector or supported input is required.

## Revision 16. Adapter receipts

The lock adapter owns parsed markers and raises a separate decoding error. The
application projects the selected typed identity to its source spelling. It
keeps the original marker evaluator and selected package fields. Direct marker
binding accepts equivalent quotations and rejects a changed platform. The exact
Git spelling assertion now exercises the public admission result.

Four Ghillie inventory projections and seventeen negative outcomes matched the
comparison receipts byte for byte. The leased evidence directory is
`uv221-domain`. This revision uses 1,675 code and feature lines and 80 guide
lines across ten non-plan files. No dependency or profile changed.

Two explicit raw regular expressions fixed lint findings in the new tests. The
automatic worker count exceeded the 200 ms deadline for documentation refresh.
With two workers and the same deadline, all 560 tests passed. Both Pylint
passes scored 10.00. The staged CodeScene check was clear. All Make gates
passed. SlipCover's pytest hook warning leaves branch coverage unverified. Logs
use /tmp/uv221-domain2-.

## Revision 17. Input bounds and group closure

Use the existing profile fixtures to verify 1 MiB and 8 MiB admissions, the
first rejected byte, exact nesting depth 32, depth 33 and both explicit uv
package settings. Generate separate runtime, development and documentation
roots whose reachable extras activate optional partitions. Compare every
isolated selection and the joint graph with an independently saturated set of
memberships. An explicit development-only root must never escape into runtime.
This milestone changes only tests. Preserve the existing source projection for
comparison clients and address manifest binding separately.

## Revision 18. Keep syntax at the input boundary

All 568 tests passed for the preceding test checkpoint. The closure property
completed 100 examples. Each of six isolated alterations to depth, size or
package mode failed exactly the targeted assertion. Retain the same admission
API while moving manifest decoding and direct binding to `python_manifest`.
Reuse the previously qualified binding functions and existing packaging parser.
No new declaration model or duplicated parser is needed because the binding
step returns the existing typed node index and group roots. Only that typed
graph crosses into selection. Keep the compatibility spelling on the profile
projection for inventory clients. It has no dependency from the domain, whose
selected records retain only typed source identity.

The revision passed staged CodeScene and every Make gate. Both test runs passed
568 cases. SlipCover measured 5,445 of 5,648 lines (96.41%). Its pytest hook
warning leaves branch instrumentation unverified. Importing the selector under
Python with site packages disabled loaded neither packaging nor TOML nor any of
the three adapters. Rechecked the pinned Ghillie input digests. All four
inventory projections and seventeen negative controls matched the earlier
receipts byte for byte. Evidence lives in the leased `uv221-review17`
directory. Totals are 1,882 net code and feature lines and 84 guide lines
across thirteen non-plan files. No ceiling increase was needed.

## Revision 19. Reserved names and explicit environments

Review of 28b182c identified two untested requirements. Reject a reserved
runtime group even when unselected, and require every supplied environment
value to be unpadded text. Test the neighbouring exact key-set constraint too.
The previous head had 18 lines left. Under the owner's standing instruction,
the new cases triggered a ceiling increase from 1,900 to 3,800 lines. Keep the
existing file and guide ceilings. Reuse the valid manifest, lock, environment
builder and profile API. Add parameter rows to the existing input-limit suite
rather than another fixture module, independent parser or copied project. Check
diagnostic codes and empty results together. Replay each removed guard in an
isolated copy before and after the additions.

At 28b182c all 119 existing cases passed after each independent guard change.
The first runtime fixture omitted the no-space spelling of the metadata key.
Correcting both spellings made the mutant admit the shadow group instead of
hitting an unrelated metadata check. The final removals caused two, four and
one failures respectively. The unchanged implementation passed all 126 profile
tests. The complete suite and SlipCover each passed 575 tests. All Make gates
and staged CodeScene passed. Leased evidence is in `uv221-review19`. The two
parameter tables use 33 additional lines in an existing file. Totals are 1,915
net code and feature lines and 84 guide lines in thirteen non-plan files. The
unchanged runtime retains the earlier Ghillie qualification.

The generated closure oracle already relaxes every edge once per vertex. After
each pass it contains every vertex reachable within that many steps. A shortest
path is simple, so the vertex count suffices. The reported chain from core
through e and a reached b on pass three. A separate depth-first traversal
agreed with the existing property on all 4,096 loop-free directed graphs over
these four vertices. See leased evidence `uv221-oracle`.
