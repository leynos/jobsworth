# Bind Cargo lock identities to selected packages (2.1.2)

Status is verified for the supplied-identity milestone. Hosted lint and tests,
Act validation and CodeScene passed at `7c3ec64` against `e9f5491`. Native
capture, consumer graph qualification and full task acceptance remain open.

## Purpose / big picture

Distinguish a selected Cargo package from a lock-only package and from an
unresolved reference. A same-name and same-version peer must never inherit
another source's identity.

## Constraints

Build on #69. The original plan built on #68 at e9f5491; see the replacement
base below. Follow ADR 0001, design sections 4 and 6, terms G4 and G5. Keep
2.1.2 open for 2.1.1 and native integration. No scanner, consumer execution,
resolution, dependency changes or authorization. Use pure Python 3.14 and the
existing bind_metadata receipt boundary.

## Tolerances (exception triggers)

Allow 1,200 net code lines including tests, 12 non-plan files and 160 guide
lines. Escalate changed predecessor contracts or new dependencies.

## Risks

Lock bytes alone prove neither selection nor a local path. Reject unsupported
generations, invalid UTF-8, malformed TOML, oversized input, duplicate rows and
unrecognized source forms atomically. Use a bounded version 4 identity
projection only. No raw evidence in diagnostics.

## Progress

- [x] 2026-12-29. Inspect model and pinned inventory.
- [x] Challenge and checkpoint plan.
- [x] Implement and qualify inventory and binding.
- [x] 2026-12-30. Address assessment 8202806143 at 33910dd.
- [x] 2026-12-30. Repair the name grammar for 8203017426 at a2e63e4.
- [x] 2026-12-30. Verify domain isolation and generated identity checks.
- [x] 2026-12-30. Exercise independent feature switches on identical bytes.
- [x] 2026-12-30 04:27 UTC. Verify the hosted checks and retained receipts for
  the supplied-identity implementation. Clarify library usage and release scope.

## Surprises & discoveries

Axinite at 994fea6d4870eaf15fc4d11981464cd6426986ab supplies 999 distinct
name/version pairs, 991 registry rows, three Git rows and five local rows. It
cannot demonstrate a same-version collision. Use synthetic peers too. The
referenced repository layout guide is absent.

## Decision log

Require the caller to supply an attested CargoSelection and Capture and
metadata bytes. Reuse bind_metadata. Compare lock SHA-256 and every selected
package against the lock. Bind external packages by literal source, local ones
by explicit manifest path within the attested selection. Never infer missing
coordinates from uniqueness.

## Outcomes & retrospective

The Axinite replay matched 999 tuples including 991 registry rows, three Git
rows and five local rows. The supplied identity milestone preserves source
distinctions. Native selection capture and task 2.1.1 remain open.

## Verification plan

Assume independently trusted capture and selection. Require exact name/version
and source or local manifest. Intersect the reference with the validated
selection. Only a singleton can bind. Unselected external rows remain distinct
from unknown. No reference can change the inventory. Permuting package rows
preserves identities while changing byte provenance. Changing source or lock
digest prevents the original binding.

Use pytest, pytest-bdd and Hypothesis. Run focused pytest against
tests/test_cargo_lock.py. First demonstrate the absent API, then require
passing synthetic controls for two sources, missing identity, local paths,
changed selection, limits and malformed bytes. Add a feature under
tests/features for source isolation. Remove source equality and digest checks
separately in disposable copies and require targeted test failures. Replay
pinned Axinite bytes against an independent tuple projection and record both
input hashes without copying private source details.

## Milestones and concrete steps

Gate the plan using make fmt, make check-fmt, make markdownlint and make nixie.
Commit and push. Implement jobsworth/cargo_lock.py, unit and behavioural tests,
and guide updates. Run make fmt, make check-fmt, make lint, make typecheck,
make test PYTEST_XDIST_WORKERS=2, make audit, make markdownlint and make nixie
sequentially. Inspect raw DF12 and CodeScene results, line coverage and git
diff --check. Publish only after gates pass.

## Recovery

Revert this milestone independently. No persistent data or configuration
changes require migration. Preserve failures and replay affected gates.

## Challenge refinements

Use CPython 3.14 tomllib directly on the root Cargo.lock from the named Axinite
commit. Compare the full set of (name, version, source or None) tuples with the
inventory and the three source counts above. No capture exists for this replay,
so all 999 selection states must remain unknown. No private paths or source
strings belong in the receipt. Do not infer roots or flags from the manifest.
The synthetic graph contains a local root, two source peers and an unselected
lock row. Require exactly three selected, one lock-only and one unresolved
sourceless probe.

Reject unsupported lock generations, invalid rows, unknown source schemes,
malformed bytes and limit violations together with no partial inventory. Bound
each lock to 8 MiB and 32,768 records and metadata to 32 MiB. Require canonical
POSIX local manifests under the attested workspace. Duplicate selected (name,
version, literal source) identities are ambiguous, including multiple local
paths for a single source-free lock row. Recheck roots, features, platform and
kind via the existing capture boundary and include changed metadata with a
refreshed digest but stale selection.

The proposed tests/test_cargo_lock.py scenarios test_source_peers and
test_lock_digest reject a mismatched source and changed lock respectively. Each
mutation should turn its rejection into a selected result. Verify the mutated
module import origin and preserve original source digests.

Hash raw lock bytes before decoding. Check duplicate rows, missing or extra
selected packages and duplicate local paths explicitly. Return selected only
for a single exact match, lock-only only for an unselected exact external row,
and unresolved for missing, ambiguous or inconsistent evidence.

## Local evidence

Team review added the local duplicate, context, malformed record and bounds
witnesses. The plan checkpoint was f9065fa. A formatting wrap from the
checkpoint check was staged with this milestone. The first focused test failed
to import the absent module. A later Vulture failure identified three BDD
helpers. A selected-to-lock-only transition now reuses all three.

All eight Make targets passed with 132 tests, two workers and private
memory-backed test data. Both lint passes scored 10.00. Local actionlint
delegates ShellCheck integration to CI. Two disposable source substitutions
forced the wrong peer and ignored digest drift respectively. Each failed its
corresponding assertion with the changed module import verified. Original
source hashes stayed unchanged.

At the pinned Axinite commit, CPython 3.14.7 compared every projected tuple to
a direct tomllib set comprehension. All 999 tuples matched, with 991 registry,
three Git and five local rows. Graph selection remains unknown for every row
because no trusted capture was supplied. Input SHA-256 values:

- Cargo.toml
  `b8dd08e2b5712357a99000fc8a660f9e87f47e6024cd7dcfc4c4ca9c9ab86cad`.
- Cargo.lock
  `32dbad33c331bb1c2fe40111de2f138f180f284fa612987da30a7af375db3168`.

The leased cargo212 evidence directory retains the replay and mutation drivers
and raw outputs. No source strings are included in these receipts.

## Final qualification

CodeScene flagged complexity in the first candidate. Separate field, record and
local lookup functions now keep the decisions small. Three further negative
cases cover non-text identity, a non-array package value and generation drift.
The final candidate passed all eight Make targets with 135 tests and both
Pylint runs scored 10.00. Staged CodeScene found no issues. SlipCover 1.1.0
counted 1,132 of 1,175 lines (96.34%). Its pytest hook warning leaves branch
coverage unverified. Both mutants failed again and the Axinite tuple replay
remained exact.

The change uses 571 net code and feature lines, 32 guide lines and five
non-plan files against 9abf60f. No configuration or dependency changes. Hosted
qualification and audit integration remain pending.

## Review repairs

The initial hosted runs 52632575919 and 52632575877 and CodeScene 9114145
passed. Assessment 8202806143 then identified three genuine gaps. Thirteen new
cases failed before implementation. The repair enforces unique local manifest
paths across different lock keys, strict semantic versions and DNS-style HTTPS
authorities. Version 4 unused patch rows are now retained separately, never
considered selected and never admitted as lock-only packages. Unsupported or
overlapping patch tables fail atomically.

The Axinite replay again matched all 999 identity tuples. Both disposable
mutations failed their targeted assertions after the repair.

All 151 tests and all Make gates passed after the repair. Staged CodeScene was
clear and both Pylint passes scored 10.00. SlipCover reported 1,198 of 1,243
lines (96.38%). The branch instrumentation caveat remains. Separate removals of
local manifest uniqueness, patch disjointness, semantic version validation and
DNS label validation failed one, one, seven and three cases respectively. The
selected tests used disposable imports. The repaired candidate uses 705 code
and feature lines and five non-plan files.

## Name grammar and review banner

Assessment 8203017426 found invalid names in unrelated rows could be admitted.
Seven of fourteen new tests failed before the repair. The revised adapter
matches the policy grammar for Unicode identifier starts, hyphens and join
controls. It preserves original names. Added targeted host, port and local path
controls, module documentation and direct domain tests. Separate the byte
adapter from cargo_binding, preserving existing imports and requiring
independent authentication of caller-supplied captures. The focused suite
passed all 75 tests.

The predecessor already rejects traversal and noncanonical spelling. Removing
only the traversal guard survived initially. Five isolated path cases now also
replace the predecessor with a permissive test double. Independent removals of
all eight name, path and authority guards then failed targeted assertions. The
domain also rechecks the digest, so the adapter digest removal alone survived
after the split. Removing both checks failed the digest witness. Direct domain
tests exercise the digest independently. One initial disposable copy lacked the
adapter module. No import failure counts as a mutation result.

All eight Make gates passed with 179 tests, two workers and 1,266 of 1,314
lines (96.35%). Both Pylint passes scored 10.00. Staged CodeScene was clear.
Branch coverage remains unverified. The Axinite replay matched the same 999
identities. Final accounting is 860 code and feature lines and seven non-plan
files. The hosted recheck remains pending at publication.

## Domain boundary and generated identity controls

The hosted checks on `a2e63e4` passed. The package initializer is identical to
the predecessor's initializer. Its description is outside this Cargo change.
This candidate names no release and introduces no migration between published
versions. Review of the new modules did identify a dependency on graph types
and incomplete malformed-lock controls.

Keep wire validation at the adapter. Construct a distinct selection of package
identifiers and source keys after capture validation. Its local manifest value
must validate the exact workspace path. Distinct keys, identifiers and local
paths ensure the index remains injective. Exercise generated Unicode names,
versions, authorities, manifest components and selection labels including
unused patches. Reuse the rejection table for malformed-lock bindings with
freshly matching digests. No new parser, dependency or evidence producer is
needed.

## Domain qualification receipt

The first domain suite failed to import the missing manifest type. The four
initial adapter probes already failed closed, but lacked permanent coverage.
Extending the rejection table detected omission of the missing-inventory guard
in all 17 malformed cases via an in-memory mutation. A generated path and three
isolated examples caught dropped canonicality checks during refactoring.
Explicit predicate tuples restored all guards and removed two complexity
findings. The direct tests use a single domain module import to avoid
duplicating the adapter's import list.

All eight Make gates passed on the integrated 9abf60f predecessor. The 187
tests passed again under SlipCover, measuring 1,397 of 1,447 lines (96.54
percent). Branch instrumentation remains unverified. Both Pylint passes scored
10.00. Staged CodeScene was clear. All 88 focused cases also passed against the
separate 2b05f60 runtime with named dependency edges and explicit dependency
kinds. This was an isolated overlay, not a restack. The Axinite lock projection
still matched all 999 identities. The candidate uses 1,075 net code and feature
lines, 72 guide lines and eight non-plan files.

## Feature switch integration

Preserve the two independent Cargo feature switches added in 70d86b2. The
parent validates each selection and compares it with the authenticated capture
before package projection. Reuse that boundary. Duplicating the switches on the
domain value would let two representations diverge. Hold metadata and lock
bytes constant, vary each switch independently and check both directions of
disagreement. Matching captures must still select the package. Move the seven
malformed authority cases beside the other inventory controls to keep the
binding suite below 400 lines.

The earlier parent rejected both new constructor arguments. An isolated preview
against 70d86b2 passed all 90 focused tests. The initial mutation harness used
a missing module. After correcting that import, omitting either switch from
equality made exactly its own disagreement case select the package incorrectly.
A verified bundle preserves both merge parents.

The ordinary merge of d195988 preserved both guide additions byte for byte. The
duplication gate caught repeated alias construction in the relocated tests. A
shared test assertion now builds the unrelated package for both malformed
versions and sources. All eight Make gates and staged CodeScene passed.
SlipCover repeated the 225 tests with one assertion rewriting warning and
recorded 1,577 of 1,631 lines (96.69%). Branch coverage remains unverified. The
offline Axinite replay matched the same 999 identities. Feature selection on
real consumer graphs remains unverified. The candidate uses 1,099 code and
feature lines, 78 guide lines and eight non-plan files.

## Revision note on supplied identities

Assessment 8209496200 identified stale hosted status. At head `2784fed` on
`d195988`, [lint and tests][tests79], [workflow validation][act79] and
[CodeScene][cs79] passed. These receipts apply to the assessed head. The stored
pre-merge documentation check was inconclusive about release signposting. The
owner has not selected a release for this additive library milestone. It
changes no published contract and calls for no migration at this stage.

The retained test and SlipCover logs each report 225 passes. The XML records
1,577 of 1,631 lines and no branch measurement. The two switch mutation logs
each show one failure and one pass. The offline projection receipt records 991
registry, three Git and five local identities for lock SHA-256
`32dbad33c331bb1c2fe40111de2f138f180f284fa612987da30a7af375db3168`. This review
checked the stored results. It did not rerun Axinite or establish that any
particular consumer graph had been selected.

[tests79]: https://github.com/leynos/jobsworth/actions/runs/52674347706

[act79]: https://github.com/leynos/jobsworth/actions/runs/52674347709

[cs79]: https://codescene.io/projects/89744/delta/results/9117161

## Offline Cargo selection replay

On 30 December 2026 the merge of #68 at `cd83875` into `cd87a6a` produced tree
`c1514fe90ef056f5815a10de9439569a1a8c9dd6` before this note. The disposable
fixture used Cargo 1.101.0 and three empty libraries with no build scripts,
registry or Git dependencies. No consumer resolution was attempted.

To reproduce, use edition 2021 and version 1.0.0 throughout. Make the root
`probe` a resolver 2 workspace with member `core` and exclusion `extra`. Depend
on `probe-core` at `core` and optional `probe-extra` at `extra`. Set
`extended = ["dep:probe-extra"]` in the root features. Create the local lock
once and capture two reports without changing it.

```sh
cargo generate-lockfile --offline
cargo metadata --offline --locked --format-version 1 --filter-platform x86_64-unknown-linux-gnu > basic.json
cargo metadata --offline --locked --format-version 1 --filter-platform x86_64-unknown-linux-gnu \
  --features extended > extended.json
```

The version 4 lock digest was
`facc9f80b307b867b4124ec21847d10967c6e417c536ff5c0eb301886e8eb905`. Construct
expected packages from the fixture paths and declared names, without reading
them back from the reports. Each identifier is `path+` followed by the absolute
directory URI and `#NAME@1.0.0`. Use both workspace members as roots. Only the
extended selection adds the optional package and enables the root feature. Bind
each report digest to its own selection. Cross each capture with both requested
selections and exercise three references per pair.

All twelve assertions passed. The core manifest matched both corresponding
captures. The optional manifest matched only the extended capture. Its absence
from the basic graph yielded unknown because lock bytes alone cannot identify a
local path. Omitting its manifest always gave unknown. All six crossed requests
gave unknown, including the shared core. This tests the existing binding
boundary and leaves actual Axinite selection outstanding.

## Local membership review

The review of `10197e6` found a surviving membership mutation (M3). Keep the
local package, selection, manifest and supplied digest fixed in a domain test.
Change only the inventory key from that package to a peer. Expect selected and
then unknown. Using the existing domain values isolates the membership guard
from the wire adapter's digest check. Section 6.1 of the design records this
boundary.

On 30 December 2026 an isolated archive of `10197e6` with only the
`index.keys() <= lock.rows` guard removed returned selected for the missing
key. The new test failed on that result. The unmodified implementation passed
all five domain tests. The test reuses the existing module and requires no new
fixture library or production changes.

The merge of #68 at `e9f5491` preserved both additions to the users' guide. The
shared opening and the policy section match the parent byte for byte. The Cargo
section follows unchanged from `10197e6`.

The merged policy module exposed duplication in the generated name oracle.
Probe each continuation character separately after a valid prefix, allowing
Cargo's hyphen and join controls explicitly. This avoids copying the policy
implementation's translation and keeps the oracle independent.

Before this receipt, tree `93b3cf1359a2c619689cbdf7f64f203147c80c83` passed the
local gates. Both test runs passed 566 cases. SlipCover measured 3,110 of 3,226
tracked lines including tests. Branch coverage remains unverified. The offline
selection replay still matched the twelve expected outcomes. The M3 omission
changed the missing-key result from unknown to selected, which the regression
test rejected.

## Row admission review

The static assessment 8213009774 covered the supplied-identity milestone at
`b5a1e3e`. The testing check identified a missing combined row budget test.
Contrary to the static reading, deleting the unknown-key check already failed
the original final-row `alien` case. Exercise the selected row and an unused
patch independently, plus a scalar row. Reuse the unused patch fixture with
four active rows and one unused row and accept both optional package keys. Run
the duplicate and extra table controls before narrowing the budget. A single
loop checks five rows and one below, avoiding repeated limit setup. Check
explicit inventory presence for the valid version property.

On 30 December 2026 all 215 Cargo module tests passed. Seven independent
archive mutations each failed at least one focused test. The changes removed
the row key check, removed the row type check, omitted the aggregate limit,
made that limit exclusive, disallowed dependencies, disallowed checksums or
allowed an extra patch table. The focused run selected the rejection table and
unused patch test. The original implementation was unchanged.

The local gates passed at tree `1f5ba38636e19eacae027a1bb36aef81fadf4df0`. Both
runs passed 569 tests. SlipCover recorded 3,119 of 3,233 tracked lines
including tests. Branch measurement remains unverified.

## Integrate the shared graph domain

Integrate ancestry revision 9be5734 into ffadc52. Preserve the predecessor's
grant lifecycle section and the supplied Cargo identity guide. Verify that the
six task-specific source and test files remain byte-identical while the Cargo
metadata adapter now uses the shared graph domain.

The six task-specific files matched ffadc52. All nine Make gates and staged
CodeScene passed. Both runs passed 607 tests. SlipCover measured 3,397 of 3,521
tracked lines including tests, excluding the unmeasured vendored script. Branch
coverage remains unverified. The CPython 3.14.7 wheel from 22cb222 matched all
15 modules. Its SHA-256 was
`f14aca5fe6d84bbc61960de2de86266382417a579c1d79787a45156b18392e45`. Dependency
compatibility and all 225 installed Cargo and ancestry cases passed.

## Replacement base for the local audit slice

[Issue 117](https://github.com/leynos/jobsworth/issues/117) puts a working
local audit ahead of ancestry. This branch replays the exclusive changes of #79
(`097b54f` against #68 at `d92ed4c`) directly on #69 at `ebcb8df`. Both source
modules and all three test modules came across byte for byte. They import only
`cargo_graph` and `cargo_domain`, which #69 supplies with its own `CargoGraph`.
The ancestry predicate returns in slice S5. Earlier sections describe the
original branch and its evidence.

Main now requires every published program to carry an identifier and to run in
the tests. The binding example gains the `cargo-binding` marker. A test runs
the unchanged program with a selected package, then with a missing lock.
