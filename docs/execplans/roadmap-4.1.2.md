# Admit npm and pnpm workspace inventories (4.1.2)

Status: Locally qualified library. Hosted assessment pending.

## Purpose / big picture

Given one complete supplied manifest map and a text lock, identify the
installed slots reachable from each workspace through runtime and development
edges. Preserve missing source evidence and reject ambiguous owners. This is a
library milestone. Keep the roadmap open for audit integration.

## Constraints

Use pure Python 3.14 and immutable outputs, no installation of fixture
dependencies, external resolution, scanner, I/O in domain code, consumer
changes or policy decisions. Support npm package-lock generation 3 and pnpm
lock generation 9 only. Explicitly reject unsupported forms. No credentials or
raw input in diagnostics. Keep each Python file below 400 lines.

## Tolerances (exception triggers)

Allow 5,000 net code lines including tests, 200 configuration lines including
lock changes, 200 prose lines excluding this plan, 22 non-plan files. Compare
against integrated 2.2.1 using git diff --numstat. Escalate before exceeding
any limit or adding dependencies beyond the existing PyYAML 6.0.3 pin.

## Risks

Limit input bytes, nesting, package and traversal counts. Reject duplicate
JSON/YAML keys, YAML aliases and unsupported tags. Avoid silently inheriting
ownership from filenames or a different importer. Require supplied exact
workspace directories or one-level terminal wildcards, a complete set of
manifests, unique names, canonical paths and matching lock owners. Unsupported
local links, aliases and peer contexts must not silently become registry
packages. Missing resolved sources must remain visible.

## Progress

- [x] 2026-12-29 22:41 UTC. Check dependencies and fast-forward to 6274add.
- [x] 2026-12-29 22:44 UTC. Publish challenged checkpoint 1fea797.
- [x] 2026-12-29 22:59 UTC. Qualify both adapters and the shared reducer.
- [x] 2026-12-29 22:59 UTC. Integrate and verify Python parent 4c957d4.
- [x] 2026-12-29. Reject workspace dependency edges atomically in 5632c31
  after integrating 31397e0.
- [x] 2026-12-29. Reject peer-qualified pnpm snapshots in 24aab6a.
- [x] 2026-12-29. Reproduce two plain-key peer metadata failures, correct
  admission and check the new controls against disposable mutations.

## Surprises & discoveries

The referenced repository layout guide is absent. CodeGraph found policy name
checks but no reusable JavaScript inventory parser. PyYAML is locked only for
development. Promote it into runtime and verify the installed wheel.

## Decision log

Keep a common pure reachability model, separate npm nearest-installed-slot and
pnpm exact snapshot resolvers, and strict bytes decoders. Use supplied
pnpm-workspace.yaml for multi-importer ownership. Treat unresolved source as a
gap on a known package. Reject structural errors without partial rows.

## Outcomes & retrospective

Both library inventories retain owner and category on every reachable slot. The
comparisons cover inert workspace fixtures only. Roadmap item 4.1.2 remains
unchecked pending audit integration and consumer evidence.

## Conformance basis

Follow roadmap task 4.1.2, G4 and G5, design sections 2 and 3 and ADR 0001.
Stack on roadmap-2.2.1 checkpoint 6274add and integrate its implemented head
before qualification. Scanner and audit integration remain separate.

## Verification plan

Assume a complete trusted selection of supplied input files. Manifest and lock
contents are untrusted. Each root category seeds a separate traversal. Visited
sets are keyed by owner, category and exact slot. Each step consumes one
pending state and adds only unseen successor states. Finiteness of slots and
categories bounds traversal. Induction on shortest path length establishes
coverage. Conversely every insertion follows an actual dependency edge. Sort
immutable outputs for deterministic replay. Verify shared, nested,
development-only and cyclic paths against an independent small-graph closure
oracle. Discrepant declarations fail admission.

First add tests in tests/test_js_inventory.py and run
`uv run --locked pytest tests/test_js_inventory.py` before implementation.
Observe missing API, then require green positive and negative contracts. Add
proposed tests/features/js_inventory.feature scenarios for shared runtime and
dev slots, missing owner and unsupported generation, backed by pytest-bdd. Use
nonempty npm and pnpm fixtures, explicit unknown registry evidence and a
manifest mismatch. Change one owner, version or path at a time. Remove the dev
seed in a disposable copy and require failure of the mixed-category test. Run
the same inputs through an isolated installed wheel. Keep fixture data inert.
Record commands, versions, digests and evidence in this plan.

## Milestones and recovery

Gate this document with make fmt, make check-fmt, make markdownlint and make
nixie. Commit and push the checkpoint. Deliver library, docs, tests and lock as
a single implementation milestone. Run make fmt, make check-fmt, make lint,
make typecheck, make test PYTEST_XDIST_WORKERS=2, make audit, make
markdownlint, make nixie and make build-release sequentially with logs and
private memory-backed test inputs. Require raw DF12, CodeScene delta and 96.04%
line coverage. Update the developers' and users' guides and design. Revert only
this milestone if recovery is needed. No persistent data changes.

## Review refinements

The caller selects a complete directory inventory including root ".". The
adapter reconciles all supplied directories against declared selectors and the
exact npm owner slots or pnpm importers. Any missing, extra or duplicate owner
fails atomically. Discovery of unreported directories is outside this pure
adapter. Reject optional, peer, alias, local dependency, override, resolution
and platform conditions explicitly with unsupported-feature instead of
inferring an operating system. Permit npm workspace link metadata only where it
points back to its sole exact owner. Use npm ancestor precedence for the named
installed path, never a global same-name fallback. Require pnpm exact snapshot
keys. Missing dependency edges and missing source or integrity remain explicit
gaps alongside known rows. Treat a mismatched declared selector as a structural
conflict. Unsupported generations fail atomically with unsupported-version.
Lock-only packages remain visible as orphan gaps.

Expect separate nonempty runtime and development witnesses sharing a transitive
package. Compare each owner and category against an independent fixed-point
oracle on graphs of up to five slots, including cycles. Bind fixtures to npm
10.9.9 and pnpm 10.33.2 format contracts. Tool version availability alone does
not prove a native replay. Limit aggregate bytes to 4 MiB, depth to 48, edges
to 20,000 and traversal states to 50,000. Exercise exact and over-limit checks.
Record wheel hashes and installed identities.

Proposed BDD acceptance text for the focused pytest command above:

- Given a workspace with runtime app and development tool both using shared
- When the supported lock is admitted
- Then shared at 1.0.0 belongs to both categories of that owner

## Inventory qualification

On 29 December 2026, the initial focused suite failed because
`jobsworth.js_inventory` was absent. The two public functions now accept an
explicit manifest map and lock bytes. The pnpm adapter also accepts workspace
YAML. The command `uv run --locked pytest tests/test_js*.py -q` passed 47 cases
including the BDD scenarios and generated graph oracle. Four additional
controls first failed on contradictory owner declarations, non-finite JSON,
stale pnpm metadata and registry shadowing of workspace names. Each now rejects
the complete inventory. Omitting npm development seeds in a disposable copy
failed `test_workspace[npm]` with an orphaned slot. Import origin was verified
inside the copy.

For a native inventory comparison, write the member() manifest and npm_rows()
root and lock from tests/test_js_inventory.py as JSON in an empty directory.
Use a sibling directory for pnpm_lock() serialized via yaml.safe_dump, an empty
root object, the same member in apps/web, and a single apps/* workspace
selector. Disable scripts and set npm_config_offline=true. No fixture
dependency was installed. Native commands were:

- `npm ls --offline --workspaces --package-lock-only --json --all`
  using npm 10.9.9.
- `pnpm list --recursive --lockfile-only --json --depth 3`
  using pnpm 10.33.2.

Both native trees matched all four Jobsworth owner, category, name and version
tuples. Under apps/web, app and shared are runtime, tool and shared are
development, and all versions are 1.0.0. npm lists both direct dependencies
together, so the category comparator used the independent manifest split. The
pnpm output reports the two categories separately. These are synthetic
inventory checks only.

The exact serialized lock SHA-256 values were:

- npm
  `e79af5f70a8824a3c3f0a819382a94c70b9be61664adde4b365228e76beae1db`
- pnpm
  `ec73be94608cf3e3b8d9b2b0f94dadf95ba8387d16c1f55cd9f4a2d7574f3b8a`

The implemented parent 4c957d4 was merged on 29 December 2026. A byte
comparison of the staged JavaScript patch against the pre-merge checkpoint
verified that the child implementation was preserved. The independent graph
oracle uses four bounded relaxation steps for five vertices. The replay case
exercises all three BDD inputs and checks that manifests are unchanged.

## Initial qualification at d11c198

On 29 December 2026, the integrated candidate passed make fmt, check-fmt, lint
(including DF12 and duplication), typecheck, test, audit, markdownlint, nixie
and build-release. The two-worker run using private memory-backed test data
passed all 557 tests. Earlier lint findings led to workspace and resolution
helper extraction, explicit assertions, BDD fixture replay and structural YAML
dispatch. The final staged CodeScene delta found no issues across 14 eligible
files. Local actionlint skips ShellCheck integration.

The initial coverage command did not produce usable results. The corrected
SlipCover 1.1.0 run passed 557 tests with 5,674 of 5,901 lines covered
(96.15%). It used the locked environment with `--branch --xml` and
`--omit '.venv/*'`. All tracked Python files except the vendored
`scripts/uv_gate.py` appeared in the XML, consistent with the predecessor. The
pytest hook warning leaves branch instrumentation unverified.

The fresh CPython 3.14.7 installation used a hash-enforced, wheel-only runtime
export including PyYAML 6.0.3. The built wheel SHA-256 was
`f161c3c374cf3ed8b6074800ae5367af3ef83a9f209fc9ecb49c168ca196378c`. All 32
installed modules matched both source and archive bytes. Running from outside
the checkout with Python isolated mode reproduced both four-row native
comparisons, rejection of a missing generation and rejection of explicit YAML
tags. The installed dependency check passed.

Against 4c957d4 the candidate adds 1,281 code and feature lines and 58 guide
lines across 15 non-plan files. The dependency manifest and lock each have zero
net lines. This milestone leaves Jobsworth audit integration open, with no
consumer policy changes or release claim.

## Revision 2, workspace link and closure review

Assessment 8202832573 at d11c198 found that a dependency on an npm workspace
link became a missing edge. The regression test initially failed with other
package rows still present. Preserve exact link slots separately from external
packages. On each nearest-ancestor lookup, reject a selected link atomically
with unsupported-feature. A nearer installed package still wins. A link used
solely for workspace ownership remains valid.

The expanded closure oracle generates directed graphs on five vertices. Each of
two owners gets its own nested copy of every slot and a distinct version.
Opposite runtime and development seeds exercise four independent closures. A
simple path has at most four edges, so four relaxation steps suffice even for
cyclic graphs. Compare the exact owner, category, installed slot and version
sets and row count. The focused run passed 50 tests.

Integrated parent 31397e0 through an ordinary merge. Both guides retain the
updated Python text before the existing JavaScript sections. The earlier
candidate qualification above remains historical.

Two independent disposable mutations were detected. Removing link registration
failed the atomic rejection example. Collapsing all seed owners to the root
failed the generated closure comparison even on an edgeless graph. Both drivers
verified that they imported their own copies.

The integrated candidate passed 573 tests with two workers. Formatting, lint,
type checking, audit, Markdown, Mermaid and release build all passed. A
duplication finding led to shared nested fixture setup, followed by new format,
lint, type, test, CodeScene and coverage checks. The staged delta was clear.
Line coverage was 5,828 of 6,062 lines (96.14%). The branch hook limitation
remains. Current accounting is 1,382 code and feature lines and 58 guide lines
across 15 non-plan files against 31397e0.

The fresh isolated installation used the same hash-enforced dependency export
and the integrated wheel with SHA-256
`71d2f877e3180233fa4d6f6822bfdf63173e822d808658020007705b478443d4`. All 32
installed modules matched the source and archive. Both four-row inventories
replayed, and a dependency on the web workspace link returned
unsupported-feature without retaining any records.

## Revision 3, peer diagnostics and verification

Assessment 8203107824 identified incorrect diagnostic precedence. Two new cases
demonstrated that peer-qualified pnpm snapshots returned conflict. Check
snapshot keys before comparing them to the metadata table. A plain version
mismatch remains a conflict. Any unsupported peer context rejects all rows. The
new tests cover both single and multiple scoped peers.

The assessment banner also identified four insufficiently isolated guards.
Supply an importer whose version satisfies two different selectors, two members
with identical names, an extra nested workspace link and an owner absent from
the selected patterns. Each failure must retain its exact diagnostic and no
rows.

The pnpm property compares two importers, four independent seeds and four
snapshot vertices to Warshall closure. After pivot k the relation contains all
paths through the first k intermediate vertices. The npm property generates one
to six nested levels with an independent presence flag at each level. The last
populated level in construction order is the nearest slot. No population means
the root wins.

Keep the reachability model independent of YAML, SRI and registry syntax. The
wire adapter validates declaration formats. The workspace module translates
common manifest vocabulary. Each lock adapter owns its distinct binding rules
and passes opaque slots to the common graph reducer. The domain owns the stable
rejection contract and count limits.

Revision 3 passed 59 focused and 582 integrated tests. Separate disposable
copies verified that removing each of five guards caused an assertion failure.
The peer-key check was detected twice, and the importer selector, expected
owner set, unique member name and link path checks were each detected by their
own isolated case. Import origin was verified for each mutation.

Final formatting, lint, type, test, audit, Markdown, Mermaid and release build
checks passed. Earlier duplication and complexity findings led to smaller test
fixtures and a separate closure oracle. The staged CodeScene delta checked nine
eligible modules and reported no issues. The two-worker run used private
memory-backed test data. SlipCover 1.1.0 reported 5,937 of 6,177 lines
(96.11%). The branch instrumentation limitation remains.

The isolated CPython 3.14.7 installation used a hash-enforced dependency export
and the wheel with SHA-256
`bbd2a538736651076be52a69a1dedc06ed0410cf472f9a0ffeeb43a905df5e5f`. All 32
modules matched the source and archive. Both four-row comparisons replayed, and
the installed library rejected a peer-qualified pnpm snapshot atomically with
unsupported-feature. Against the last integrated parent, 31397e0, the totals
are 1,596 code and feature lines and 64 guide lines in 16 non-plan files. No
further dependency changes were needed.

## Local qualification

At 24aab6a the revision 3 results above supersede the initial qualification.
All 582 tests passed with 96.11% line coverage. Wheel SHA-256 was
`bbd2a538736651076be52a69a1dedc06ed0410cf472f9a0ffeeb43a905df5e5f`. Both the
npm 10.9.9 and pnpm 10.33.2 comparisons returned the expected four owner,
category, name and version tuples. Git merge-tree verified clean prospective
merges of 12ca988 and its successor 37657c3. Neither was merged into this
candidate. The last integrated parent remains 31397e0.

In separate scratch copies with import paths verified, the first two commands
below detected lost link registration and collapsed workspace ownership at
5632c31. The three remaining commands detected the five guard removals listed
in revision 3 at 24aab6a, each run against one mutation at a time.

```sh
python -m pytest -q test_js_inventory.py::test_workspace_dependency_rejected
python -m pytest -q test_js_reachability.py::test_workspace_closure
python -m pytest -q test_js_bindings.py::test_pnpm_binding
python -m pytest -q test_js_bindings.py::test_distinct_owners
python -m pytest -q test_js_bindings.py::test_duplicate_link_path
```

## Revision 4, plain snapshot keys

Assessment 8203373242 exposed two gaps. Plain keys may carry transitive peer
metadata, and a manifest may declare optional peer metadata alone. Both new
cases failed before extending the existing unsupported field set. Preserve
atomic rejection without introducing a second parser or a new diagnostic.

All 66 focused tests passed. Each command below detected its own changes in
isolated copies. The first detected both removed peer fields separately. The
second detected missing development and URL checks, including both dot
segments. The next two detected removed orphan and empty diagnostics. The
closure oracle now predicts the complete gap tuple. Injecting an extra gap
failed both the generated oracle and the reordered replay test.

```sh
python -m pytest -q test_js_bindings.py::test_unqualified_peers
python -m pytest -q test_js_inventory.py::test_rejection
python -m pytest -q test_js_inventory.py::test_orphan_slot test_js_reachability.py::test_closure
python -m pytest -q test_js_inventory.py::test_empty_inventory
python -m pytest -q test_js_behaviour.py::test_replay_with_reordered_records test_js_reachability.py::test_closure
```

Revision 4 passed formatting, lint, type, audit, documentation and release
build checks. The two-worker run and separate SlipCover run each passed 589
tests. SlipCover reported 5,975 of 6,217 lines (96.11%). The pytest branch hook
warning remains. CodeScene flagged the combined fixture and oracle, then
reported no issues across five eligible files after the split. Both affected
mutation controls still failed as expected.

The CPython 3.14.7 environment installed hash-verified binary dependencies and
the wheel with SHA-256
`0357d52eaabb57044694d4e4f4730e3624fbc8842c4f43e65b12ea5132c8279c`. All 32
modules matched their source and archive bytes. Both native comparisons
replayed with four expected tuples, and both new peer cases rejected the entire
inventory. Against 31397e0 the totals are 1,681 code and feature lines, zero
net configuration lines and 66 guide lines across 16 non-plan files.

## Revision 5, admission controls

Assessment 8207488053 confirmed the peer metadata fix. The refreshed testing
checks exposed independent wire, link, name and ownership guards. Preserve the
fixed cases and add generated claim counts across both public adapters. A
dependency-free workspace returns the empty diagnostic only after admission. A
non-root manifest declaring its own workspace, duplicate names, uncovered
members or multiple pattern claims must instead return ownership. Positive
major versions let an integer oracle distinguish exact, caret and tilde upper
bounds without reimplementing a semantic version parser.

Reuse the JSON fixture encoder, the public admission functions and the typed
inventory result. One additional test module keeps the existing 380-line
fixture module below its 400-line ceiling. Expand module documentation and
remove a dictionary equality assertion that cannot prove ordering. The replay
still compares complete inventory results after changing serialization. No
migration guide applies without a named release and its predecessor.

All 12 isolated in-memory guard changes triggered the intended focused tests.
The first YAML fixture exceeded both budgets, so removing the event limit alone
still yielded the expected error. A second fixture with 50,000 empty sequences
exceeded only the event budget and detected the missing check. The generated
ownership scenario now uses a separate claim-count oracle after CodeScene
identified excessive complexity in its fixture builder.

The final format, lint, type, audit, documentation and release build gates
passed. The one-worker Make suite and separate SlipCover run each passed 597
tests. The earlier two-worker SlipCover run hit the unchanged 200 ms deadline
in the documentation refresh property. The final XML records 6,076 of 6,317
lines (96.18%). Branch coverage remains unverified.

All six runtime modules retained the same executable syntax trees after
excluding their module docstrings. The offline CPython 3.14.7 installation used
hash-checked dependencies and wheel SHA-256
`1eded17c4507521fb8cdb554b280c1540dfad65ec947d432e28b36d960b311b3`. All 32
modules matched the archive and source bytes. The installed adapters rejected
an npm root link and an unsupported pnpm workspace key. The leased `js-guards`
directory retains the controls. Against 31397e0 the totals are 1,889 net code
and feature lines, zero net configuration lines and 66 guide lines across 17
non-plan files. No ceiling changed.

## Revision 6, importer and resolution guards

Assessment 8208244817 found no further implementation defect. It requested the
exact two-worker Make run. The associated testing review identified two missing
witnesses. Removing each guard independently in memory left all 74 previous
JavaScript tests green. The importer case now keeps both declarations at
`^2.0.0` and the pin at `1.0.0`, so the specifier equality check cannot explain
the rejection. A second case adds an unknown resolution field. Both reuse the
single-package fixture, preserving existing default metadata.

Each removed guard now fails its own new assertion and leaves the other ten
binding tests passing. All 76 JavaScript cases pass without mutation. The leased
`js-bindings` receipts retain the probe and before and after results. The
installed wheel and runtime sources have no changes in this revision.

The first fixture extension exceeded the four-argument lint limit. Pass the
snapshot map as one value, preserving all previous defaults. The repeated
format, lint, type, audit, Markdown, Mermaid and release build checks passed,
as did the staged CodeScene check. The exact two-worker gate ran as follows and
reported two workers and 599 passing tests in 26.31 seconds.

```sh
TMPDIR=/dev/shm/jobsworth-js-bindings-r6b.SZUu4i \
  PYTEST_ADDOPTS=--basetemp=/dev/shm/jobsworth-js-bindings-r6b.SZUu4i/pytest \
  make test PYTEST_XDIST_WORKERS=2
```

The independent single-process SlipCover run passed the same 599 tests and
covered 6,088 of 6,329 lines (96.19%). Branch coverage remains unverified. The
rebuilt wheel digest matches revision 5. The change totals 1,912 net code and
feature lines across 17 non-plan files against 31397e0. No ceiling changed.

## Revision note 7

Reconcile the six formal review threads on d1cc2b0. Nine focused cases failed
before the repair. Two concerned an omitted empty workspace list, five
concerned member names and installation marker suffixes, one lost an installed
child and one scanned all owners 64 times.

Partition raw paths on complete components. Reject empty components before
binding the owner and every ancestor. A non-root owner may omit its name only
when the directory basename equals the manifest name. Never infer the root name
or replace an explicit value. Normalize only an absent root workspace list to
the empty list. Keep all source checks unchanged.

Index owners by immediate parent once. A terminal wildcard selects exactly the
bucket that the original parent predicate selected. Existing nonempty,
disjointness and total coverage checks still reject ambiguous ownership. The
work is linear in owners, selectors and selected paths. A local CPython probe
reconciled 20,000 disjoint groups in 0.085 seconds. Repeated, missing,
unmatched and overlapping declarations each failed with ownership. Keep the
deterministic traversal count in tests rather than a timing threshold.

Document public parameters, return types and graph attributes. Preserve a
single summary line for private routines. Removing the required return sections
from value-returning private functions failed the repository Ruff gate,
including `_read`, `_slot` and `_walk`. Retain the typed sections and keep lint
settings unchanged. Move two admission checks to the admission suite so the
fixture file remains below 400 lines.

All 93 JavaScript tests passed. Focused Ruff and ty checks passed. The change
measures 2,313 net code and feature lines against 31397e0 and uses 17 non-plan
files. No ceiling or dependency changed.

Both runs passed 616 tests. Correcting Markdown code spans in this plan
resolved the only documentation gate failure. All nine Make gates and staged
CodeScene passed. SlipCover measured 6,164 of 6,414 tracked lines including
tests, excluding the unmeasured vendored script. Branch coverage remains
unverified. The CPython 3.14.7 wheel from 0c35891 matched all 32 modules. Its
SHA-256 was `d5a033bcd4a536cf48a369acca68407835e6ab664dbe1c76f9ab593e4a25bbac`.
All 93 archived JavaScript tests passed. A separate integrated preview with the
Bun branch passed 199 cases and one snapshot.

## Revision note 8

On 89f0ef2, four malformed slot cases returned the wrong rejection, querying
the graph polluted its gap set and an over-budget edge incremented the count.
Record those six failures before changing the implementation.

Check the raw lock spelling for empty, current and parent components before
using `PurePosixPath` for component identity, basename and ancestor traversal.
The npm root retains its empty key. A top-level directory has no named parent,
so only a literal selector may match it. Both adapters exercise that boundary.
Iterate ancestors lazily to avoid constructing unused parents.

Copy the evidence gaps when projecting an inventory. Derive empty and orphan
gaps locally so an initial query cannot poison later results. Keep the existing
traversal and budgets. Check edge capacity before incrementing and raise the
documented limit error at the public query boundary if a walk exhausts the
state budget. Repeated queries preserve both rows and evidence.

The five existing JavaScript test modules passed all 101 cases. Focused Ruff
and ty checks passed. The private routine summaries remain one line with the
additional return sections required by Ruff as recorded in revision 7.

Ten additional cases exercise package names, rejected workspace directories and
a missing pnpm importer target. Isolated removal of either syntax check, the
reserved directory component check or target membership failed a witness. The
target mutation raised a key error instead of returning a missing edge. The
combined change uses 2,448 net non-documentation lines and 18 non-plan files.
The new test module uses the existing admission API and fixtures.

Use the two expected development names to construct the ordered projection
independently. This resolves the large inline assertion lint without dropping
owner, category or slot checks. All nine Make gates and staged CodeScene
passed. Both runs passed 634 tests. SlipCover measured 6,243 of 6,496 tracked
lines including tests, excluding the unmeasured vendored script. Branch
coverage remains unverified. All 32 installed modules matched the CPython
3.14.7 wheel from 634ccb7. SHA-256 was
`6409493fb5536a3cdf6c863c79b10eae649f3bb948ca1ec991e80c434c3fb923`. All 111
installed JavaScript cases passed with compatible dependencies.

## Native replay after the path and ownership repair

The sole difference between 634ccb7 and 031c25b is this plan. The wheel digest
recorded above verified again. All 32 installed modules matched the tracked
source hashes at 031c25b. Recreate the two synthetic workspaces using the
native comparison commands above. With scripts disabled and offline mode
enabled, npm 10.9.9 and pnpm 10.33.2 each reproduced all four expected owner,
category, name and version tuples. The npm comparison used manifest categories.
The pnpm comparison used the native dependency groups. Both included shared
version 1.0.0 once in each category for apps/web.

The sorted arrays of four tuples serialized with Python json.dumps and no
trailing newline both had SHA-256
`306d62cfd0b2bd3881ff387026844b209e48f8a0f0ceb08bb7cf14d92a9652ac`. This
establishes fixture inventory agreement only. Branch coverage remains
unverified.

## Separate graph construction and workspace rules

The owner authorized doubling a reached ceiling with a reuse record. The first
split used 2,519 code and test lines against 31397e0. Raise only the 2,500-line
ceiling to 5,000. Keep one package.json adapter for npm and pnpm instead of
duplicating their shared field and unsupported-feature mappings. Move existing
path, source and integrity checks into js_values. Retain the existing
semantic_version engine and hide its comparator behind the range check. No
dependency or alternative SemVer implementation was added.

Registration follows the same key validation as before and still precedes every
snapshot edge. Graph registration and edge writes are explicit commands.
Reconcile owner records without JSON or YAML. The first 111 JavaScript cases
passed after the split. Additional direct tests exercise ownership overlap,
name collision and absent versus invalid sources.

The revision uses 2,537 net code and feature lines and 92 prose lines across 21
non-plan files. The configuration delta is unchanged. The shared decoder
exposes unique_pairs for the Bun adapter. Both public inventory calls still
translate decoder errors to the documented stable codes. The 113 focused tests
passed. Pinned Ruff, ty, Pylint and DF12 checks passed on the JavaScript
modules and their tests. Full gates and the downstream merge remain separate.

The separation passed all ten Make gates including build-release and staged
CodeScene. The two-worker run and independent SlipCover replay each passed 636
tests. SlipCover measured 6,307 of 6,560 tracked lines including tests,
excluding scripts/uv_gate.py. Branch coverage remains unverified. A fresh
CPython 3.14.7 installation matched all 35 modules and passed 113 JavaScript
tests. The wheel SHA-256 was
`1a12946a1a026cdcbe737e678020e8a598e3c33be36bef6f109855c076d7d286`. Both native
offline comparisons repeated on the installed candidate. Each matched the same
four rows and the same sorted tuple digest as the previous replay. The raw pnpm
output includes the temporary directory path and its digest varies between runs.

## Review of de3016f

The selector rule applies only to non-root owners. The root manifest remains
mandatory and its selector is implicit. Correct the guide and reuse the
cross-format ownership fixture to test both an empty selector set and a literal
dot. Expand the four module descriptions identified in review and document the
shared duplicate-key decoder. Keep typed return sections for private
value-returning helpers as required by the pinned lint gate.

The existing indexed wildcard, nested suffix, noncanonical slot and top-level
ownership tests remain applicable after the split. Those checks and the new
root case passed all 15 selected examples. All 114 JavaScript tests passed, as
did focused Ruff, ty and DF12 checks. Against 31397e0 the revision uses 2,580
code and feature lines and 93 prose lines across 21 non-plan files. No
configuration, validation or graph traversal logic changed.

Tree 5c9968d3 passed the sequential Make gates including release build and
staged CodeScene. Both test runs passed 637 cases. SlipCover measured 6,310 of
6,563 tracked lines, excluding the vendored gate, with a pytest rewrite
warning. The wheel SHA-256 was
`3b052345f60cdb9f390d6341eb529674110320ef2097763fc2e2514ed8968a29`. A fresh
offline installation matched 35 Python modules and passed all 114 JavaScript
checks. The native comparisons above belong to the previous revision. This
repair changes documentation and adds a root regression.

## Shared manifest documentation

Reviews 6560165880 and 6560166886 identified a missing description of the
shared manifest checks. The module docstring now names the npm and pnpm
callers, the field rejection and dependency extraction functions, and the
workspace reconciliation boundary. Only the module description changed. Against
`31397e0` the revision uses 2,587 code and feature lines, 93 prose lines and no
configuration changes across 21 non-plan files. Recheck the module
documentation and qualify the rebuilt wheel before publication.

Tree `13f3f6dcf06fcf5038790c219cd1e11fadae1b11` passed the sequential gates,
release build and staged CodeScene. The two-worker test and single-worker
SlipCover runs each passed 637 tests. SlipCover measured 6,310 of 6,563 tracked
lines with the existing rewrite warning. All 35 installed modules matched and
114 installed JavaScript cases passed on CPython 3.14.7. The wheel SHA-256 was
`255f48a60d6a6160fcf4fa316df62dda530f8388a343cc7c387e517d6ef782b4`.
