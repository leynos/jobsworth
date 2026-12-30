<!-- markdownlint-disable MD012 -->
# Resolve and validate one central authority snapshot

Local acquisition passed qualification against the landed lifecycle base
1cf1732. Hosted lint-test, act-validation and CodeScene passed on `7d9df75`.
Review 6559392017 requested wire-type tests and module documentation. The
roadmap records the implemented acquisition behaviour. Final hosted
verification and review equilibrium on the follow-up remain open. Remote
transport is outside this task.

Branch `roadmap-3.1.1`. Roadmap task 3.1.1.

## Purpose and big picture


A caller can resolve an authority ref once and obtain all its policy documents
from that immutable commit. A missing or invalid document yields no usable
snapshot. This makes branch movement during acquisition incapable of mixing
policy revisions. All examples use disposable Git repositories and synthetic
draft grants. No live central authority is changed.

## Conformance basis


The baseline is Jobsworth main 560fa5531d3811a729c886aab216474a6fc1c8cc. The
governing documents are docs/terms-of-reference.md, goals G2 and G3,
docs/jobsworth-design.md revision 0.3 sections 2, 4 and 5, and accepted ADR
0001. Task 3.1.1 requires task 1.2.1. Task 3.1.2 owns persistent verified
caching and live, pinned and local-only mode orchestration. Task 3.2.1 owns
scope matching. This task validates the facts those later tasks will consume.

## Context and orientation


Task 1.2.1 now supplies the strict configuration and ledger codecs. The
implementation is stacked on lifecycle task 1.2.2, accounting predecessor
1cf17324fa4b77d03fe0967a6b795f9baab8c9dd. Published repair
cf1454f3577bff8ef9f459acc258f395d496f4c5 qualifies the typed transaction and
installed wheel locally. The architectural boundary is immutable Git object
access plus format decoding. Git metadata and TOML are untrusted data. Runtime
execution follows docs/scripting-standards.md with Cuprum's catalogue and a
controlled environment.

The worktree is jobsworth-authority-5037 on roadmap-3.1.1. The lead owns PR
state and integration. Execution receipts live in the renewed leased scratch
area evidence/marathon-5037. The plan and implementation share the task PR;
revision notes below preserve the historical decisions and repairs.

## Constraints


Resolve a ref once to a full commit object ID. Read the index and each ledger
by that object ID. Do not execute repository hooks, configuration-defined
commands, submodules or repository code. Deny path traversal, absolute paths,
empty paths, duplicate document paths and non-regular blob objects. Validate
all referenced ledgers, namespace relationships, qualified IDs and group
references before returning any snapshot. Preserve raw document bytes and
digests alongside the commit. The caller binds the authority identity and
requested index path; those are not fields of AuthoritySnapshot.

No vulnerability scanning, policy grants, policy lifetime ratification, live
policy changes, persistent cache, release publication or consumer migration
belongs to this task. Do not introduce hypothetical provider abstractions.
Domain validation remains pure and the Git adapter implements a domain-owned
port. Adapters do not call other adapters.

## Tolerances (exception triggers)


Count changes against the landed lifecycle predecessor (1cf17324). ExecPlan
files are excluded. Approved ceilings are 5,800 net code lines in source and
tests, 120 net configuration lines in manifests and lockfiles, and 220 net
documentation lines. Assign each file to exactly one category. Lockfile lines
count as configuration. Record `git diff --numstat BASE` and category totals
before each commit. The scaffold survey supports these budgets. Stop and report
if any ceiling or accepted trust boundary is exceeded.

## Risks


The shared schema now admits both ledger variants, but central acquisition must
reject local authority even when its namespace matches. Upcoming schema repair
restacks must preserve the typed decoder and static error mapping. Git
replacement refs and ambient configuration can defeat object provenance, so
isolate command configuration and disable replacement objects. A large object
can exceed memory before post-capture size checks, so output must be bounded
during collection. Cuprum output facilities must be verified before selecting
the subprocess strategy. No successful test may claim a bound its adapter
cannot enforce.

## Milestones


M1 commits the final reviewed plan as a checkpoint and establishes failing
validation tests for the index and snapshot transaction. M2 implements pure
index validation and atomic snapshot construction against injected Git object
reads. M3 supplies the bounded Git adapter and real disposable repository
integration tests. M4 updates developer and user documentation, runs sequential
full repository gates through the exclusive scrutineer, and records the
candidate and acceptance receipts for publication by the lead. The review
integration plateau merges the typed predecessor normally, completes the
requested guard/overflow controls within the revised ceiling and requalifies
the combined stack without rewriting descendants.

Each milestone ends with focused tests passing except the deliberately recorded
red stage. Before each milestone completes, check design conformance, accepted
interfaces and evidence links. Recovery is to retain the committed predecessor
and discard only task-owned uncommitted changes after preserving any unique
evidence. Never alter another agent's work.

## Verification plan


Invariant A says every document in a returned snapshot comes from the same
resolved commit. The lemma is that after resolution every object lookup accepts
only that commit ID. Real disposable Git tests replaced planned CmdMox
invocation assertions because the fixed executable and replacement environment
exclude PATH shims; detailed command fault injection remains a limitation. A
real repository test moves the branch after the index read and proves the
ledger remains from the old commit. A deliberately head-relative lookup must
make that test fail.

Invariant B says publication is all-or-nothing. The pure constructor returns
one immutable snapshot only after every ledger validates. Parameterized tests
inject a missing last ledger, malformed last ledger, cross-document duplicate
qualified ID, foreign namespace and unknown group. Each case must return a
structured error and expose no usable snapshot. A valid multi-ledger witness
prevents vacuous rejection of all inputs.

Invariant C says index paths identify regular repository blobs within the
configured authority directory. Tests cover traversal, repeated separators,
absolute paths, symlinks, Git submodules, empty names, duplicate canonical
paths and size violations. Real repositories supply valid nested blobs and
rejected symlinks. No filesystem checkout is needed to read policy bytes.

Invariant D says group declarations are deterministic exact repository sets.
Property tests permute declaration and member ordering, compare normalized
results and reject empty, duplicate or invalid declarations as specified by the
shared schema. Scope references must resolve against the validated index.

The typed repair preserves these invariants under two port assumptions: object
reads enforce their pre-capture byte bounds, and the decoder admits immutable
values corresponding to the supplied original bytes. After each loop step,
staged documents are exactly the validated prefix, qualified IDs are unique,
every group reference belongs to the index and remaining bytes equal the
initial budget minus all acquired bytes. The next step either extends this
prefix once or raises without publication. The terminal prefix therefore
establishes complete, same-commit publication. The fake-port call-list witness
proves one admission per document; real adapters establish the representation
relation separately. Later replay is a distinct acquisition.

The bounded transition check strengthens the named commit-pinning lemma. Let C
be the single resolved commit, T the admitted total limit, M the per-object
limit, and S_i the sum of lengths in the validated prefix. A successful read
uses C and min(M, T-S_i); for ledger reads S_i must be below T. The reader
rejects excess bytes before returning, so the next successful prefix satisfies
S_(i+1)=S_i+L_i<=T and L_i<=M. Decoder failure stops before publication. By
induction every returned prefix belongs to C, consumes exactly its original
bytes and remains bounded; only the complete validated prefix is published.
Branch movement cannot affect C. This argument assumes the immutable-object and
admitted-decoder port contracts, not correctness of an arbitrary reader.

An independent harness executes the actual public `SnapshotTransaction.collect`
against a prefix-sum oracle rather than its private helpers. Its exhaustive
core uses both initial commits, independent length vectors from {1,2} for each
commit's index and two ledgers, limits 1..7, two root layouts and nine movement
points. Those points include before/after resolution and before/after fetch
inside each read, including the nested ledger. Seven source/decoder fault modes
give `2 * 64 * 7 * 2 * 9 * 7 = 112896` combinations. All pass, as do 13
separate boundary probes (12 distinct inputs; above-maximum rejection is
checked twice). The extra initial-commit choice doubles the planned core.

The oracle independently derives the chosen commit, cumulative prefix lengths
and first violating position. It checks resolve count, each requested
commit/path/limit, read-prefix stopping, outcome, error ordinal, original byte
values and complete publication. Four mutants of the actual public method
expose mixed commits, excess aggregate bytes, an oversized object and a
partially published snapshot. This is finite exhaustion plus the conditional
induction sketch, not an unbounded machine-checked proof. Opaque admitted bytes
model transaction contracts; wire parsing and native Git remain separately
qualified. The proof introduces no runtime or dependency.

Git's object-addressed retrieval, TOML decoding and SHA-256 implementations are
external axioms. Tests exercise repository-owned orchestration against actual
Git without attempting to prove Git internals. Digest verification establishes
byte identity and provenance. They cannot authenticate policy approval.

For the commit-pinning lemma and cumulative budget induction, use the
exhaustive Python transition checker in `tests/test_authority_model.py`. Run
`uv run --locked pytest -q tests/test_authority_model.py` to enumerate the
112,896 cases described above. The checker uses opaque typed documents and an
independently moving reference. It compares actual transaction calls and
outcomes with the same prefix-sum oracle as the Hypothesis property. The tests
establish orchestration over these finite states. Real Git and TOML fixtures
separately check adapter behaviour at the port boundaries. The digest and
object-store algorithms remain external assumptions. For unbounded sizes a
further proof could formalize the prefix-sum induction over natural numbers,
with an explicit refinement argument connecting the transition model to the
Python implementation.

The implemented BDD feature is tests/features/authority_snapshot.feature:

```gherkin
Feature: Coherent central authority
  Scenario: Last ledger is invalid
    Given a valid index referencing an invalid final ledger
    When the authority snapshot is acquired
    Then no usable snapshot is published
```

Real disposable Git unit tests independently cover branch movement and its
seeded head-relative counterexample; this is not a second BDD scenario.

Run focused pytest examples in the red stage before production code and again
after each change. Acceptance then runs make check-fmt, make lint, make
typecheck, make test and make audit sequentially, plus make markdownlint and
make nixie for documentation. Capture all outputs under /tmp and retain
receipts in leased scratch. A current passing hosted candidate is required
before merge. Independent verification replays branch movement and partial
fetch witnesses through the public API.

## Progress

- [x] 2026-12-30 Verified the hosted integration at `7d9df75`. Both local
  runs passed 548 tests and the hosted workflow passed after isolating
  inherited Make flags. Requested the formal review in comment 8219198116.
- [x] 2026-12-30 Added index wire-type controls from assessment 8219195161.


- [x] 2026-12-29 Read governing design and roadmap task.
- [x] 2026-12-29 Prepare plan for community review in leased scratch.
- [x] 2026-12-29 Inspect published schema and integrate lifecycle dc4fba1.
- [x] 2026-12-29 Commit reviewed plan as 53fc910 and push checkpoint.
- [x] 2026-12-29 Record missing-module red stage and passing pure transaction
      tests.
- [x] 2026-12-29 Qualify the local Git adapter and negative controls.
- [x] 2026-12-29 Complete full local gates and prepare publication receipts.
- [x] 2026-12-29 M2 admits typed index/ledger values and atomically stages the
      complete same-commit snapshot through explicit ports.
- [x] 2026-12-29 M3 qualifies the local Git adapter with real branch movement,
      nested objects, symlinks/gitlinks and controlled transport witnesses.
- [x] 2026-12-29 Repair PR66 typed decoding, stream drain, protocol denial and
      collection-time metadata bounds without weakening guards or assertions.
- [x] 2026-12-29 M4 publishes cf1454f after seven local gates, 220 tests,
      96.14% line coverage and independent installed-wheel acceptance.
- [x] 2026-12-29 Assessment 8188999616 records passing hosted lint-test,
      act-validation and CodeScene checks for cf1454f.
- [x] 2026-12-29 Independent public-API replay proves branch movement and
      missing-final-blob atomic failure; context pack pk_nrx7zxxs revision 11.
- [x] 2026-12-29 Native Git 2.45.2 transport-denial controls pass offline in
      the cached image; this is not full older-platform qualification.
- [x] 2026-12-29 Preserve pending work as explicit stash dd0b95a8 and merge
      lifecycle b677 normally without rewriting descendants.
- [x] 2026-12-29 Qualify the normal-merge documentation/compatibility plateau
      locally; publication and remote-head verification belong to the ledger.
- [x] 2026-12-29 Integrate first/final local-ledger, self-reference and exact
      diagnostic controls; successful native completion distinguishes overflow
      from the timeout fallback. All three targeted mutants fail as expected.
- [x] 2026-12-29 Cover actual permission/timeout/Unicode command failure
      handlers; require exact static diagnostics without private exception text.
- [x] 2026-12-29 Full combined-stack run passes 258 tests and 96.34% lines;
      the final index-ordinal assertion then passes its focused suite.
- [x] 2026-12-29 Refresh final assertion gates and installed-wheel acceptance.
      The normal-merge repair is ready for publication.
- [x] 2026-12-29 State the commit/budget induction and finite model bounds for
      the property-warning follow-up; product code remains unchanged.
- [x] 2026-12-29 Independent public-transaction model passes 112,896 core
      combinations and 13 boundary probes; four actual-method mutants each
      produce intended witnesses. Bounds and assumptions remain explicit.
- [x] 2026-12-30 Commit the transaction property in f0cc38b. It exercised
      100 generated cases and six deterministic examples. Five independent
      mutations triggered the expected failures.
- [x] 2026-12-30 Inject the Git runner and separate capture from parsing in
      9ac840d. Normalize capture errors and verify nested ledgers in aa5c4e0.
- [x] 2026-12-30 Merge lifecycle fad4c04 in revision 7 at 69fbc88. The
      permanent model checked 18 slices of 6,272 cases using the shared
      prefix oracle. Each slice published exactly 448 snapshots.
- [x] 2026-12-30 Pass all nine Make gates and staged CodeScene. All 367
      tests passed. SlipCover measured 2,853 of 2,954 project lines (96.58
      percent). Branch coverage remains unverified.
- [x] 2026-12-30 Verify all 15 modules in the locked CPython 3.14.7 wheel
      installation, including dependencies and installed help. Wheel SHA-256
      was `b9aba25cbd74a77e1650e9cec4e951fb3688a2b7aeee237e45f83b75baa6183f`.
- [x] 2026-12-30 Confirm hosted checks on 69fbc88. The
      [lint and test run](https://github.com/leynos/jobsworth/actions/runs/52668706669),
      [action validation](https://github.com/leynos/jobsworth/actions/runs/52668706697)
      and CodeScene passed.
- [x] Confirm hosted checks on the successor 187d464 as recorded in revision 9.
- [x] Qualify the integrated parent as recorded in revision 10.
- [ ] Confirm hosted checks and review equilibrium on the published merge.

## Surprises & discoveries


The design's central index has no document_type discriminator; its dedicated
TOML adapter validates that exact wire shape. Ledger wire decoding remains in
the established policy TOML adapter. The pure transaction imports neither.

Planned CmdMox command assertions were replaced by real Git object tests,
because the fixed executable and replacement environment exclude PATH shims.
Those witnesses do not claim comprehensive command-level fault injection.

A 32768-entry duplicate tree exposed a pipe-drain defect: raising inside the
sink could leave Git blocked until timeout. The repaired sink retains bounded
bytes, drains and discards excess output, then reports its sticky limit result.
CodeScene exit zero can still contain warnings; final receipts inspect actual
warning/delta text rather than treating process success as clearance.

## Decision log


- 2026-12-29 The lead authorized isolated implementation after task 1.2.1.
  Persistent caching stays in task 3.1.2; fixtures are disposable.
- 2026-12-29 Owner-approved code ceilings progressed from 900 through 950,
  1050, 1200, 1325, 1400 and 1450. Detailed causes, overrun corrections and
  receipts remain in the dated revision notes below. Configuration and
  documentation ceilings stay 120 and 220; ExecPlans are excluded from
  accounting.
- 2026-12-29 Introduce the once-per-document typed decoder port. The public
  composition root wires the dedicated index TOML adapter and existing ledger
  adapter; the pure transaction receives immutable values and retains original
  byte evidence. This repairs duplicate parsing and raw-dictionary traversal.
- 2026-12-29 Deny all Git transport with empty GIT_ALLOW_PROTOCOL, retaining
  NO_LAZY_FETCH and TERMINAL_PROMPT guards independently. Qualification uses
  local Git 2.52.0 for the complete adapter; a separate native Git 2.45.2
  witness qualifies protocol denial only and establishes no minimum version.
- 2026-12-29 Bound acquisition to 128 distinct ledgers, 1 MiB per object and
  8 MiB total. Callers may tighten, never raise, the total cap. Required
  central lifetime fields are data; no pilot limit is adopted as a default.
- 2026-12-29 Replace planned CmdMox assertions with native Git witnesses under
  controlled argv and environment. Later controlled command faults cover error
  normalization separately; they do not masquerade as real scanner execution.
- 2026-12-29 Owner approves 1450 code lines for review controls. Retain the
  normal merge with b677, static diagnostics and all original
  guards/assertions. Observe successful native completion to prove prompt
  overflow rejection without a fragile wall-clock threshold.

- 2026-12-29 Use an independent finite exhaustive model of the actual public
  typed transaction plus a conditional prefix-sum induction. Bind the harness
  and result to published source e0bcbf8 and explicit port assumptions,
  retaining both in leased evidence. Do not claim arbitrary-size machine proof
  or alter runtime/dependencies to obtain verification.

## Outcomes & retrospective


The normal-merge candidate retains both authority history and typed predecessor
b677. It resolves one commit, admits each index/ledger once, checks typed
cross-document relationships and publishes complete immutable byte evidence or
a static error with its document ordinal. The Git adapter rejects nonregular or
oversized objects, denies transport and drains excess metadata. Source controls
and first/final diagnostic witnesses preserve every prior assertion.

All seven Make gates pass with 258 tests using six workers and tmpfs inputs.
SlipCover measures 2397/2488 lines (96.34%); branch coverage is unverified
because its pytest hook warns. Previously missed command failure handlers now
execute. Owned CodeScene checks score 10.00 and staged delta is clear. The
fresh CPython 3.14.7 wheel passes locked/hash-verified runtime provisioning, uv
pip check, CLI help and native Git snapshot/raw digest/frozen control/ overflow
acceptance outside the checkout. Its SHA-256 and exact receipts are recorded in
the final revision note below.

Independent exhaustive verification adds 112,896 public-transaction model
combinations and 13 boundary probes, with four concrete actual-method mutant
witnesses. These are qualification cases, separate from the 258 ordinary tests.
The conditional proof assumes immutable bounded object reads and admitted
frozen decoder values; it does not claim unbounded machine verification or
prove TOML/native Git behaviour.

Independent transaction replay establishes actual branch movement and missing
final-blob failure on the merged runtime. Native Git 2.45.2 transport denial
also passes independent replay; this establishes no minimum version or full
older-platform release qualification. Hosted checks passed for the prior
cf1454f candidate; the new head still requires hosted qualification and review
equilibrium. Task 3.1.2 owns coherent cache/trust modes. This task changes no
live grants, ratified lifetime limits, scanner coverage or release publication.

Revision note, 2026-12-29. Initial planning draft records the atomic
acquisition contract, verification witnesses and predecessor dependency.
Implementation paths and final budgets remain to be confirmed after task 1.2.1
is available.

Revision note, 2026-12-29. Expert review requires the exact section 5 index,
canonical relative paths, Git object-type checks and bounds before capture. Use
a maximum 1 MiB per object, 8 MiB aggregate and 128 ledgers. Canonical group
membership is sorted unique exact canonical repository identities. The red
command is `uv run pytest -q tests/test_authority.py`.

Revision note, 2026-12-29. Implemented the pure transaction and explicitly
local Git object-store adapter. Remote transport remains unqualified.
Acquisition uses size-preflighted immutable blobs and caller metadata binds
authority identity/index path. Replaced planned CmdMox invocation assertions
with real Git object tests because the fixed executable and replacement
environment exclude PATH shims. This limits command fault injection evidence,
which remains a gap.

Revision note, 2026-12-29. Focused pytest now passes 24 tests, including the
behavioural transaction scenario, real Git branch movement and symlink/size
negative controls. Hypothesis exercises all admitted three-member ordering
permutations without filtering. Focused lint passes through DF12, Skylos,
Vulture, duplication and action validation at
`/tmp/lint-focused-authority-8.out`. Latest focused replay is
`/tmp/jobsworth-authority-green9.out`. Full candidate gates remain pending the
committed task 1.2.1 predecessor. Temporary policy module symlinks are
test-only and must be removed before integration. Current code accounting is
865 Python lines plus five feature lines, below the 900-line ceiling.
Configuration uses 20 net lines and documentation uses 27 net lines, excluding
this ExecPlan.

Revision note, 2026-12-29. The owner explicitly approved a revised code ceiling
of 950 net lines after the raw Git proof primitive and direct object-kind and
limit tests reached 901 lines against the original 900. The added primitive is
a concrete dependency of task 3.1.2's verified cache, and reuses the bounded
object reader. The overrun arose from this approved scope addition. The current
accounting is 896 Python lines plus five feature lines, or 901/950 code lines.
Configuration and documentation ceilings remain independent and unchanged.

Revision note, 2026-12-29. The extracted raw-object reader accepts commit, tree
and blob kinds, enforces the same 1 MiB maximum and validates full object IDs.
Direct commit/tree witnesses and an excessive-limit rejection pass. Shared
reference/object-name validation removes duplicated admission logic. Current
code accounting is 912/950 lines including the feature specification. Focused
lint passes at `/tmp/lint-focused-authority-10.out`; the latest 24-test replay
passes at `/tmp/jobsworth-authority-green11.out`.

Revision note, 2026-12-29. Source implementation is BLOCKED at a numerical
exception. The cohesive CodeScene refactor reached 961 code lines after
formatting, exceeding the approved 950 by 11. Work stopped immediately. The
estimate missed the formatting and structured-docstring growth associated with
extracting request binding, ledger references and bounded metadata operations.
The lead has the request for a revised 1050-line ceiling. Alternatives are to
approve that ceiling or explicitly rescope the task while retaining its safety
contracts. CodeScene now reports 9.38 for each production file, with all method
warnings resolved and only overall complexity remaining. Further feature-based
module separation remains proposed and unimplemented. Ruff and type checking
pass for the refactored production files; behavioural replay remains pending
this exception. The earlier 24-test receipt covers the preceding implementation.

Revision note, 2026-12-29. The owner raised the net code ceiling from 950 to
1,050 lines for CodeScene complexity repairs. Current usage is 961 lines. Other
limits remain unchanged. Resume implementation and requalify the revised
candidate.

Revision note, 2026-12-29. Integrated onto lifecycle dc4fba1 as the immediate
predecessor. Recovery stashes and the original branch are retained. The plan
replay was unchanged against schema149c2f2 before the lifecycle replay.
Temporary schema symlinks are removed. Combined manifest retains Cyclopts and
Cuprum. All five production modules score 10.00 in focused CodeScene.

Revision note, 2026-12-29. The local implementation is complete. Full Make code
gates, audit, Markdown and Mermaid gates passed against lifecycle dc4fba1. All
seven owned Python files score 10.00 in CodeScene; staged delta has no issues.
Additional invalid-index witnesses and specific assertion diagnostics produce
153 passing tests and SlipCover 1550/1611 lines, or 96.21%, above the 96.04%
floor. Retain the known SlipCover branch instrumentation warning. Current
accounting is 1002/1050 code lines, 21/120 configuration and 27/220
documentation lines. Source and wheel built successfully, and a fresh isolated
CPython 3.14 environment installed the wheel with locked runtime dependencies
and imported the authority APIs. Final repeated gates for test/doc edits remain
to be recorded before commit and publication.

Revision note, 2026-12-29. Final publication gates all pass in
`/tmp/authority-publish-*.out`, including make test with 153 tests. All seven
owned Python files score 10.00, and staged CodeScene delta reports no issues.
The coverage receipt remains valid because the final edits affected prose and
the roadmap only. Hosted CI and review remain the publication lead's next
steps. Remote fetching and trust modes remain explicit task 3.1.2 work.

Revision note, 2026-12-29. PR66 identifies parser overflow normalization,
missing document positions and incomplete transaction witnesses. Repairs will
preserve all safety limits and assertions. A genuine standalone central-policy
TOML fixture will replace the inline policy text, following the repository's
external-test-data guidance. This declarative file counts as configuration; all
substitutions and test execution remain counted code. The projected totals are
approximately1035/1050 code and65/120 configuration lines, across14 changed
files including this plan. Exact totals will be checked after formatting.

Revision note, 2026-12-29. PR66 repairs pass every local Make gate with 158
passing tests and SlipCover line-rate 0.9632. The real Git transaction moves
the selected branch after the index read; a concrete test adapter also supplies
the seeded head-relative failure. Missing final reads and real gitlinks reject
publication. Parser depth and huge integer failures become AuthorityError. Its
document field is a safe zero-based ordinal (index 0, then referenced ledgers),
preserving the policy-byte privacy boundary. All seven Python files score 10.00
in CodeScene, and staged delta has no issues. Final accounting is 1050/1050
code and 45/120 configuration lines across 14 files including this plan. Logs
are `/tmp/authority-final2-*.out` and
`/tmp/jobsworth-authority-coverage-final.xml`. Known SlipCover branch warnings
remain explicit. Hosted review remains pending the published repair.

Revision note, 2026-12-29. PR66 pre-merge documentation now names each
authority module's actual relationship and documents the runtime Cuprum pin and
local port/adapter boundary in the developer guide and design. Two real policy
TOML fixtures replace inline constants; they are configuration, and all test
execution stays counted code. Generated group tests now vary actual repository
identities and membership, rather than only fixed permutations. Generated path
witnesses cover canonical names, traversal, aliases and exact byte limits.
Original finite examples and all existing assertions remain. Object admission
already has finite boundary witnesses; an arbitrary in-range limit cannot
promise successful retrieval of an absent or oversized object. That generic
recommendation is therefore inapplicable as written. Current code remains
1050/1050 lines. Reassessment and final qualification are pending.

Revision note, 2026-12-29. The local adapter now denies all Git transport
protocols using GIT_ALLOW_PROTOCOL with an empty value. Denied transports
cannot invoke configured transport commands. Both GIT_TERMINAL_PROMPT=0 and
GIT_NO_LAZY_FETCH remain as independent guards. The requested missing-object
witness and declaration-order/nested-blob qualification wait for the pending
numerical decision; source remains 1050.

Revision note, 2026-12-29. The owner approves a 1200 net-code ceiling for
remaining PR66 controls; configuration and documentation limits remain
unchanged. Previous ceilings 900, 950 and 1050 and their exceptions remain
recorded above. Redundant generic return descriptions now use exact annotated
types, reclaiming space without deleting any contract or test. Missing promisor
objects, nested blobs and generated declaration ordering complete the remaining
qualification. Prior terminal and lazy-fetch guards remain alongside protocol
denial.

Revision note, 2026-12-29. Final review controls qualify with 164 passing tests
and SlipCover 0.9611 (96.11%), above the 96.04% floor. All eight Python files
score 10.00 in CodeScene and staged delta has no issues. Code gates, audit,
documentation and Mermaid gates pass. Missing promisor objects do not invoke
configured transport commands. Nested exact-size blob reads, generated group
declaration ordering, exact path bounds and full integer admission against a
valid empty object are covered. The previously generic in-range recommendation
is now scoped to that valid object witness. Final totals are 1178/1200 code,
58/120 configuration and 41/220 documentation lines across 18 files including
this plan. Wheel SHA-256 is
`739332b054279b7406d7509b1ca066d4a1c8e4646192088983ef68fe4229cbfc`; installed
imports resolve from the isolated wheel environment. Evidence is
`/tmp/authority-ready3-*.out` and
`/tmp/jobsworth-authority-coverage-ready3.xml`.

Revision note, 2026-12-29. Provisional replay onto lifecycle 913d677 retains
recovery refs and stashes. The combined manifest preserves target runtime
packaging/semantic-version dependencies and development Cuprum while adding
locked runtime Cuprum. The raw ledger API import now uses toml_adapter.
Metadata collection uses Cuprum capture=False and strict UTF-8 chunk echo into
a bounded sink. No metadata temporary file remains. The duplicate-tree
regression emits one unterminated stream beyond 8192 bytes and rejects it
during collection. Nonzero missing-object controls remove the lazy-fetch guard
only in tests and observe protocol denial separately from the positive inert
transport marker. Current code is 1198/1200 lines; a standalone declarative Git
config fixture replaces duplicated settings, with executable logic retained in
counted tests. The temporary 1209-line overrun was corrected by removing 11
identical, uninformative Raises descriptions while retaining exception types,
contracts, guards and assertions.

Revision note, 2026-12-29. Final replay now uses published lifecycle
561f5c3c6b129fcb9a26c7de7e437b542830c6b8. Explicit recovery stash
8db1963643ee485b9fe9c94fab475a6c50b36be3 was verified before applying.
Range-diff proves all four provisional authority commits replay identically.
Fresh full gates, including the actual DF12 commands, are required for this
replayed candidate before its leased publication. Native Git witnesses run
against local Git 2.52.0; removing NO_LAZY_FETCH only in the controlled test
models absence of that newer guard without claiming an older-binary run.

Revision note, 2026-12-29. Requalified on published lifecycle 561f5c3 after
verifying explicit recovery stash and unchanged range-diff replay. All Make
gates pass, including 214 tests and actual DF12 commands in
`/tmp/authority-restacked-lint.out`. All eight Python files score 10.00 in
CodeScene and staged delta is clear. Locked coverage-environment sync repaired
the stale environment; SlipCover now passes 214 tests at 96.40% with the known
branch warning retained. Native duplicate-tree and nonzero missing-ID positive
controls pass. Fresh wheel SHA-256 is
`878773cfe313057c9e5462b121e3503dc23c1dcd5ae75238590dfad74c923dba`; locked
runtime installation imports both authority and typed TOML modules from the
isolated wheel environment. Exact base-relative totals are 1198/1200 code,
47/120 configuration and 39/220 documentation lines across 18 non-plan files.
Evidence is `/tmp/authority-restacked-*.out` and
`/tmp/jobsworth-authority-coverage-restacked.xml`.

Revision note, 2026-12-29. Latest assessment reproduced a pipe-drain defect
with 32768 duplicate tree entries: the old sink raised while Git could remain
blocked, eventually returning a timeout diagnostic. The red witness took
15.49s. The sink now retains a sticky overflow flag, drains and discards later
chunks, and reports metadata-limit after completion or the preserved 15-second
deadline. The strengthened witness passes in 0.43s. Published Git guards and
interruption propagation are unchanged. Typed once-only decoding remains a
separate valid review correction awaiting its numerical decision; expert review
confirmed the boundary. This receipt does not claim that architectural
correction is done. The public library usage notes are retained without a
speculative release. Replay onto 1202f4079479d80b08cd481b6ad7e8ba6a24a34e
preserved exact stash 0258b0ea88e15ccf9c6c876a3379408b0524ad62 and all five
commits are identical by range-diff. The source remains 1199/1200 code lines.

Revision note, 2026-12-29. Stream-drain repair on 1202f407 passes every Make
gate with 214 tests and actual DF12 logs. All eight Python files score 10.00 in
CodeScene; staged delta has no issues. A uniform sink lifecycle removed
redundant optional-state branches without changing guards or outputs. SlipCover
passes 214 tests at 96.26% (`/tmp/authority-drain2-coverage.out`). The fresh
wheel SHA-256 is
`dde83396debf919554ef27d72ff94f0fd51941ee186441414ea1eae8a4e1f51f`; its
installed sink retains exactly 8192 bytes and discards subsequent chunks. The
source remains 1198/1200 code lines. The user-guide notes accurately describe
library use without declaring a future release. Typed once-only decoding
remains an explicitly unresolved review correction; this stream receipt does
not claim whole-plan architectural completion.

Revision note, 2026-12-29. A separate read-only reviewer independently built a
fresh native Git repository and replayed valid metadata and 32768
duplicate-tree entries through public authority APIs, without using the
authored test helpers. Both cases captured zero parent stdout and stderr bytes;
valid content was unchanged and oversized metadata rejected with
metadata-limit. The reviewer confirmed that Cuprum routes echo only to the
configured bounded sink and withdrew the terminal-echo concern. Retained
re-encoding is bounded by 8 KiB, and incoming chunks by the pinned 64 KiB read
size (plus decoder tail). This independent receipt supplements the 214-test
suite and source-based routing inspection; it does not claim an older Git
binary or formal proof.

Revision note, 2026-12-29. Hosted CodeScene check 162517504556 reports
GitCommands.run complexity. Exact local delta 1202f407..830c1dd, including
tests, reproduces cc 9 and score 9.68. Prior green summaries incorrectly
treated execution success as absence of warnings; those summaries do not clear
this finding. Output routing is now a cohesive configuration helper, separate
from process lifecycle and failure normalization. No guard, assertion or
timeout is removed. Corrected example docstring formatting preserves the
1199/1200 code ceiling. No rebase is needed for this repair, and descendants
remain scoped.

Revision note, 2026-12-29. Configuration extraction alone left cc 9 unchanged
and was removed. The bounded collector now latches one failure classification,
so process lifecycle propagates that classification without re-evaluating
overflow. This replaces the old boolean plus repeated diagnostic selection,
retaining bounded capture, drain/drop, timeout and interruption semantics. All
47 focused tests, Ruff and type checking pass. Current source is 1191/1200 code
lines. Full CodeScene warnings and complete gates must be clear before
publication; exit status alone is not evidence of code-health clearance.

Revision note, 2026-12-29. The final cohesive repair moves completion
validation into the bounded collector and leaves subprocess lifecycle and
exception normalization in GitCommands.run. This working source was verified
directly through CodeScene stdin and scores 10.00 without warnings. Earlier
configuration/classification alternatives did not clear the threshold and were
discarded. The exception guard uses OSError, which also catches builtin
TimeoutError and pinned Cuprum TimeoutExpired (verified subclass
relationships); the 15-second deadline and interruption propagation remain
unchanged. Examples were clarified while removing duplicate blank lines. Exact
code remains 1198 against the 1200 ceiling. Fresh full gates and exact
post-commit delta remain required before publication.

Revision note, 2026-12-29. Hosted CodeScene remediation now has actual
clearance: every owned Python file scores 10.00, and staged delta explicitly
reports the old complex method as fixed (9.68 to 10.00). All seven Make gates
pass with 214 tests. SlipCover is 96.27% above 96.04%, with the known branch
warning retained. Fresh wheel SHA-256 is
`9763845e6bd77c6603d3e8ea941f3c6cbe2a1e126500229a653bbc0c6806b99f`; its
installed collector rejects overflow at receipt validation. Exact code remains
1198/1200. Logs are `/tmp/authority-finalcandidate-*.out` and
`/tmp/jobsworth-authority-coverage-finalcandidate.xml`. The exact committed
base/head delta will be checked before pushing, without rebasing descendants.

Revision note, 2026-12-29. The owner approves 1325 net code lines for the
remaining typed-boundary and exact-limit review repairs. The previous 1200
ceiling and its corrected overruns remain historical evidence. This change
repairs missed original architecture and non-vacuity obligations, without
adding product scope, dependencies or policy defaults. Public snapshot
construction and acquisition remain stable for cache/composition consumers. The
typed decoder port will admit one frozen AuthorityIndex and policy.Ledger per
original byte document. Domain transaction code will import no TOML/Git
adapter. The current public authority module will own concrete composition.
Distinct 128/129-ledger and exact-total-boundary witnesses will replace the
vacuous duplicate-path limit control, while preserving all original cases and
assertions. Constructor fields and guardrail projection are coordinated with
the composition owner before publication.

Revision note, 2026-12-29. The initial typed-boundary draft reached 1341 net
code lines uncommitted, exceeding 1325. It was contracted immediately to 1316
by replacing repeated empty return/error docstring sections with precise
contracts. Guards, examples and assertions remain. Further edits are measured
before application; no over-budget candidate is committed or published.

Revision note, 2026-12-29. A separate formatted preview consolidates the
concrete decoder as a module implementing the decoder port and replaces a
custom test double with a spec-constrained standard-library mock. The core is a
bound transaction so public methods satisfy the four-parameter limit. This
preview preserves all original cases and adds distinct 128/129 paths with exact
aggregate-boundary acceptance; it remains outside the worktree pending
tolerance resolution. The working draft remains 1316/1325. Expected further
work includes typed import conformance, independent review and complete gates.

Revision note, 2026-12-29. Expert review identified adapter coordination in the
preview: the index codec must not invoke the ledger codec. Corrected preview
wiring keeps the index decoder separate and makes the public composition root
connect both existing codecs through one concrete decoder. The frozen core and
public snapshot API remain unchanged. This formatted Ruff-clean preview totals
1351 net code lines, outside the worktree pending the requested 1400 ceiling.
An isolated module-loaded preview replay passes 45 focused tests. Raising
MAX_LEDGERS from 128 to 129 in memory makes the distinct 129-path test fail as
expected. Logs are `/tmp/authority-preview-tests.out` and
`/tmp/authority-preview-limit-mutation.out`. These are preview evidence only;
final review, complete gates and publication remain pending. Context pack
`pk_qimgezq6` revision 5 records the exact blocker and preserved interfaces.

Revision note, 2026-12-29. The owner approves 1400 net code lines for the
remaining typed-boundary repair and independent controls. The 1325 ceiling and
initial corrected overrun remain historical evidence. The 1351-line formatted
preview is now integrated without rebasing. Final negative cases, expert source
review, complete gates and publication remain required.

Revision note, 2026-12-29. Current exact accounting against 1202f407 is 1363
Python lines plus five feature lines: 1368/1400 code lines, 47/120
configuration lines and 81/220 documentation lines, excluding ExecPlans.
Earlier preview counts omitted the five feature lines; the corrected working
contraction was 1321, still within 1325. This accounting correction does not
change the documented initial overrun. The source now uses typed index/ledger
values with no repeated ledger parse or raw-dictionary traversal. The public
composition root wires the separate codecs; the core receives only ports. All
48 focused tests, Ruff and type checking pass. New controls cover
malformed/invalid-UTF-8 last ledgers, typed decoder failure after a valid
ledger, exact call count, duplicate/group error ordinals, distinct 128/129
paths and exact aggregate acceptance. Final gates and independent source review
remain pending; public acquisition/snapshot signatures remain stable.

Revision note, 2026-12-29. Vulture rejected assignments to the standard mock
configuration attributes as unused. Supplying the same return value and side
effects through Mock constructor arguments removes the false positives without
suppressions or changing assertions. Current code is 1373/1400, configuration
47/120 and documentation 81/220. The initial typed draft's 1341 count was
Python-only: including five feature lines, the actual initial overrun was
1346. Its immediate contraction was 1321, within the then-approved 1325.
These corrected totals supersede the earlier incomplete preview accounting.
Independent frozen-source review found no transaction or architecture defect;
the object port's pre-capture byte bound remains an explicit assumption backed
by the real Git adapter tests. Full qualification restarted after the test
setup-only repair.

Revision note, 2026-12-29. All seven Make gates pass with 220 tests; SlipCover
reports 2187/2275 lines (96.13%). Manual inspection contradicts the verifier's
CodeScene summary: staged delta reports a new cc 10 method in _ledger_records,
scoring 9.68. Exit status zero is not clearance. Separate ledger
authority/namespace validation from per-record ID/group admission; the new pure
helper reuses exactly the old guard. No equivalent pure helper exists in this
transaction, and no new provider abstraction is introduced. Ruff, type checking
and all 48 focused tests pass after extraction. Current code is 1384/1400.
CodeScene now reports 10.00 and no staged issues. Independent source review
confirms the extraction preserves its prior clearance. Fresh complete
qualification and installed-wheel acceptance remain required.

Revision note, 2026-12-29. The typed-boundary repair completes local M4
acceptance. All seven fresh Make gates pass with 220 tests. All ten owned
Python files score 10.00 across unchanged checks plus the repaired transaction
check, and staged CodeScene delta reports no issues. SlipCover measures
2189/2277 lines (96.14%), above 96.04%; the known pytest branch-hook warning
remains, so branch coverage is not qualified. Logs are
`/tmp/authority-typed-csrepair-*.out` and
`/tmp/jobsworth-authority-typed-csrepair-coverage.xml`.

The built wheel SHA-256 is
`b8739956ce6e80044854ac36bae3832a4fbadc2d8b0240605fdd8b8d0c12989e`. It installs
on CPython 3.14.7; `uv pip check` and installed CLI help pass. An
installed-package smoke from outside the checkout acquires a real disposable
Git snapshot, verifies three original documents and digests, frozen index
controls and metadata overflow rejection. It imports from the installed
site-packages directory, not the checkout. The receipt is
`/tmp/authority-installed-acceptance.out`; independent replay passes in
`/tmp/authority-installed-acceptance-independent.out`. The missing pip module
is immaterial because the accepted checker is `uv pip check`, which passed.

Current accounting is 1384/1400 code, 47/120 configuration and 81/220
documentation lines excluding ExecPlans. Public snapshot/acquisition APIs are
unchanged. Composition must project the typed `decode_index` result rather than
read its old dictionary; its owner has the agreed fields. No rebase or PR
mutation is performed. Final document gates, exact committed CodeScene delta
and remote-head verification remain required before publication. Hosted checks
and review equilibrium for the repair remain the lead's next boundary.

Revision note, 2026-12-29. Assessment 8188999616 identifies verification gaps
without a confirmed new runtime defect. Structured sections now reconcile
actual M2-M4 delivery, hosted results for cf1454f, historical decisions and
remaining review controls. Existing revision notes are preserved. The dedicated
index TOML adapter is explicit in its module summary and developer guide; no
parser relocation or hypothetical common wire shape is introduced. No future
release version or migration boundary is invented.

Independent replay proves both transaction cases with real Git and no authored
test helpers: main moves after the index read, yet all three documents/digests
come from the original commit; a missing final blob raises
regular-blob-required with document 2 and no snapshot. Leased evidence is
replay_authority_snapshot.py/.out, script SHA-256
`8cc13a430321e00cbc03b2033be7352e18447eb3921dd3e92fc6d4d326c1e185`, context
pack pk_nrx7zxxs revision 11. Python 3.14.7 and Git 2.52.0 were used.

Cached alpine/git:v2.45.2 supplies native Git 2.45.2, manifest digest
`sha256:22ab341ead80d18c1be6836c16f4263eeb1bd7e87414f4263884c6726761be29`. With
no network, a read-only root and temporary fixture, fixed cat-file argv and
isolated environment invoke an inert SSH marker in the positive arm; empty
GIT_ALLOW_PROTOCOL prevents invocation in the denied arm. Both omit
NO_LAZY_FETCH to isolate protocol denial, without claiming when that guard
appeared. Leased authority-git245-transport.sh/.out records script SHA-256
`e6e75f7c57e3996967c1bfacea9552dc956f4fb1772a19a331a460b2016915b8`. Independent
replay passes in authority-git245-transport-independent.out. This qualifies the
native transport boundary, not the complete installed wheel on that older
image, and establishes no invented minimum Git version.

A formatted test preview totals 1427 code lines, above the current 1400
ceiling; it is not applied. It preserves all cases and assertions while adding
first/final local-ledger rejection, exact error codes, index self-reference and
a deterministic native-completion observation for overflow. The requested 1450
ceiling remains pending; working code stays 1384.

Revision note, 2026-12-29. Integrate published lifecycle predecessor
`b677e20521a0b343f60509d6d581e74f2b7ce43b` by a normal merge, preserving
descendant history. Pending work was saved and restored from explicit stash
`dd0b95a8c06b9ab5f3ac4be00e842eb349ab21ff`; recovery refs, patch and bundle
remain in leased scratch. There were no conflicts. Inherited schema source
files match the predecessor exactly. Its actual decode_document contract still
accepts str, so existing authority UTF-8 conversion and static Unicode mapping
remain correct; the schema owner corrected an erroneous bytes announcement.

All 53 authority tests pass with six workers and temporary inputs on tmpfs;
scoped type checking passes. Full candidate gates remain required. Current code
is 1384/1400 against b677; the 1427-line guard/overflow preview is not
included. New full gates and coverage use six workers and an owner-only tmpfs
temporary-input directory. No minimum Git version or release boundary changes.

Revision note, 2026-12-29. The owner approves 1450 net code lines for the
remaining review controls. The prepared preview is integrated after formatted
premeasurement, together with controlled permission, timeout and malformed
metadata exception tests. These cover actual previously unexecuted command
failure handlers and require static diagnostics without private exception text.
Expected/actual values now give direct assertion diagnostics while preserving
every comparison and property. Coverage acceptance will not rely solely on
added denominator lines.

The typed predecessor now rejects a leading-hyphen host in its shared wire
validator before the index-specific group checks, so that exact negative case
expects invalid-index. No production guard is removed. First/final local
ledgers assert ledger-namespace and ordinals; index self-reference asserts
snapshot-limit-or-cycle before a second read. Native overflow additionally
requires successful command completion before metadata validation, a
deterministic observation that cannot pass via the timeout fallback. All
original cases and assertions remain. Final accounting and fresh qualification
will follow; no over-budget preview is committed.

Revision note, 2026-12-29. The integrated controls pass all seven Make gates
with 258 tests on six workers and tmpfs inputs. SlipCover is 2396/2487 lines
(96.34%). Previously missed GitCommands failure-handler lines 114-118 now all
have positive hits; coverage improvement includes actual permission, timeout
and malformed metadata behaviour, not denominator-only additions. Clear direct
expected/actual assertions retain all comparisons and property invariants.
Scoped CodeScene files score 10.00 and staged delta reports no issues.

The final bundled independent review finds no weakening in local-ledger
ordinals, self-reference, exact codes, native successful-completion observation
or static command-fault diagnostics. Its one precision improvement, index
ordinal 0 per case, is added; all 19 focused transaction tests, Ruff and type
checking pass. Current source is 1448/1450, configuration 47/120 and
documentation 96/220. Full final refresh remains required.

Independent transaction replay on the proposed normal merge is attributed to
the correct authority worktree: HEAD cf1454f, MERGE_HEAD b677 and staged tree
`a58ea36d1dc7e58339d7043a425495442beaae03`. Both required cases pass. Finalized
evidence pack pk_u3obyl7i revision 4 retains exact identities and read-order
results; a prior wrong-worktree run is explicitly uncredited. The subsequent
changes affect only tests/documentation; runtime authority and Git source
remain byte-identical to that successful replay.

Revision note, 2026-12-29. Final normal-merge qualification passes all seven
Make gates with 258 tests on six workers and tmpfs inputs. SlipCover XML
`/tmp/jobsworth-authority-final-ordinal-coverage.xml` reports 2397/2488 lines
(96.34%), above 96.04%; the known branch-hook warning remains unqualified.
Actual command failure-handler lines 114-118 all execute. CodeScene owned
source checks and final changed-test refresh score 10.00; staged delta has no
issues. Logs are `/tmp/authority-final-ordinal-*.out`, with unchanged earlier
owned checks in `/tmp/authority-final-controls-cs-check.out`.

The qualified wheel SHA-256 is
`cd809ffd0630ab8de2ed829622227a9332846688237576116965c9d64b7b1ab1`. Its 15
runtime modules are byte-identical to current source. Fresh CPython 3.14.7
acceptance installs the locked runtime export with hash verification, installs
the wheel without dependency fetching, and passes uv pip check and CLI help.
The exact installed-package smoke passes native Git snapshot acquisition, three
original documents/digests, frozen index controls and metadata overflow from
outside the checkout. Logs are
`/tmp/authority-final-ordinal-installed-{runtime,check,help,python,acceptance}.out`.
The first fresh-env attempt omitted runtime provisioning and failed importing
Cuprum; that incomplete setup is not credited. Explicit locked provisioning
then completes the accepted wheel boundary without development tooling.

Review controls and mutants are recorded in
`/tmp/authority-final-{local,cycle,overflow}-negative.out`: removing local
authority rejection fails both positions, removing the index cycle check fails
the exact diagnostic, and a seeded post-overflow timeout cannot satisfy the
successful native-completion assertion. These minimal in-process mutants run
serially to retain the mutation; normal suites use six workers. Final code is
1448/1450, configuration 47/120 and documentation 96/220, excluding ExecPlans.
No rebase or PR mutation is performed. Final document gates, exact committed
b677/head CodeScene delta and remote-head verification complete publication;
new-head hosted checks and review equilibrium remain lead-owned.

Revision note, 2026-12-29. Assessment 8191151829 clears code and requests
bounded evidence for read ordering, cumulative byte budgets and the named
lemma. The verification section records the prefix-sum induction and planned
finite model before its result. An independent reviewer owns a harness in
leased evidence over the actual public typed transaction, including movement
inside nested reads and real limit endpoints. The product runtime and code
ceiling remain unchanged; actual counts, mutation witnesses and limitations
will be recorded rather than crediting planned checks.

Revision note, 2026-12-29. Independent bounded verification executes the actual
public typed transaction at source `e0bcbf854e40dda6dab1e71e019d825e6951e2c9`,
whose package path and HEAD are verified before/after. It passes 112,896 core
combinations and 13 boundary probes. Both initial source commits are
enumerated, doubling the planned 56,448 core without exceeding the bounded-work
allowance. Core success/failure aggregates were not emitted, so no additional
count is claimed. The boundary phase includes six accepted and seven rejected
checks; one above-maximum input is deliberately checked twice.

Let M=OBJECT_LIMIT (1,048,576 bytes) and T=TOTAL_LIMIT (8,388,608 bytes). The
explicit boundary probes are:

| Document lengths                 | Total limit      | Outcome                                       |
| -------------------------------- | ---------------- | --------------------------------------------- |
| (M-1, 1, 1)                      | M+4              | Accepted                                      |
| (M, 1, 1)                        | M+4              | Accepted                                      |
| (M+1, 1, 1)                      | M+4              | object-limit                                  |
| (2, 1, 1)                        | 5                | Accepted                                      |
| (2, 1, 1)                        | 4, exact sum     | Accepted                                      |
| (2, 1, 1)                        | 3                | snapshot-limit-or-cycle before the third read |
| (2, 2, 2)                        | 6, exact sum     | Accepted                                      |
| (1, 1, 1)                        | T                | Accepted                                      |
| (1, 1, 1)                        | T+1              | invalid-acquisition before resolve/read       |
| Not read; four additional checks | 0, -1, True, T+1 | invalid-acquisition before resolve/read       |

Every core case checks the single resolved commit, requested paths and limits,
first failing position/read prefix, static failure ordinal, original bytes and
atomic outcome. Actual-method mutants yield concrete witnesses: head-relative
re-resolution mixes commit bytes; omitted index accounting publishes four bytes
under a three-byte cap; relaxed object clamping publishes an M+1 index; and
returning from the error handler publishes a two-document prefix after the last
ledger is missing. Mutation compilation or unrelated errors are not credited as
witnesses.

The retained harness is evidence/marathon-5037/model_authority_transaction.py,
SHA-256 `3a6250f8bca1d8dfb48f334241460929bbd15d4afe68b2d4e952336b0fd04606`. Its
output is model_authority_transaction.out, SHA-256
`33d0d3906d882662904cc159a15ca9ae908955adb8a0159ee8e1c6efb4ae7778`. The
source-bound command, compact proof and limitations are also retained in
model_authority_transaction-summary.md and finalized context pack pk_3glenjms
revision 4. Reproduce in a worktree at the stated source commit with its locked
Python 3.14.7 environment:

```sh
TMPDIR=/dev/shm/jobsworth-authority-model \
  .venv/bin/python \
  ../../bare.git.scratch/evidence/marathon-5037/model_authority_transaction.py
```

This is finite exhaustion plus a conditional induction argument, not an
unbounded machine-checked proof. Source reads must honour their pre-capture
bounds and immutable commit identity; decoders must return admitted frozen
values or reject. Opaque model bytes do not prove TOML admission or native Git
correctness. Those remain separate receipts. No new runtime or dependency
accompanies this result. The prior 258 ordinary tests, wheel and native Git
qualification are separate from model-case counts. New documentation gates
remain required before publication; no migration version or policy default is
invented.

## Revision, permanent transaction property

Assessment 8192410597 requests an in-tree property over the cumulative
transaction budget. The existing controls measure 1,448 of 1,450 code lines.
Two remaining lines cannot express generated lengths, failure positions and an
independent oracle. The standing owner instruction doubles this binding ceiling
to 2,900. Keep the 120 configuration and 220 guide limits unchanged. The larger
ceiling is headroom, not a target. Restrict changes to this plan and the
existing transaction tests. Reuse Hypothesis, MemoryAuthority, standard mock
call recording and the existing valid typed fixtures. Avoid a parallel
acquisition implementation, new dependencies or copying the leased model
harness. No changes to Git transport, authority or publication policy.

For lengths L and total T, let P(i) be the sum of lengths before position i.
Until the first failure, exactly P(i) bytes have been admitted. Therefore a
read at i is permitted only with positive remaining capacity, and its limit is
the smaller of one MiB and T minus P(i). An absent object fails before a size
check. A returned object that fits advances the invariant by L(i). No later
request is permitted after the first rejection. On success compare the complete
ordered bytes and resolved commit. On failure require an exact code and ordinal
with no snapshot. Generate lengths and missing positions and include explicit
cases for zero remaining capacity, a short final read, an exact sum and a total
above the object cap. Challenge with disposable mutations before the full
suite. Record measurements after qualification.

On 29 December 2026 UTC, the focused command

```sh
uv run --locked pytest tests/test_authority_transaction.py -k transaction_prefix --hypothesis-show-statistics -q
```

passed 100 generated cases without invalid draws and six explicit examples. The
property uses the public acquisition entry point and real TOML decoding. A mock
wrapping the existing in-memory source records the complete call list. The
three document lengths vary independently through harmless trailing whitespace.
Generated missing-object positions and exhausted or insufficient budgets
compete for the first failure. Both commit widths are exercised.

In five independent disposable copies, the focused test detected omitting the
remaining-byte debit, requesting another commit, ignoring the per-object cap,
replacing the failure ordinal with zero and publishing only a prefix. Each copy
changed one expression and verified its own import origin. Logs and the numstat
receipt are retained under the leased transaction-property evidence directory.

All Make gates passed including 259 tests with two workers. The staged
CodeScene delta was clear. SlipCover 1.1.0 reported 2,451 of 2,543 lines
(96.38%). The pytest branch hook warning remains. No runtime or dependencies
changed. The new property uses 78 additional test lines. Against b677e205 the
counts are 1,526 of 2,900 code lines, 47 of 120 configuration lines and 96 of
220 documentation lines excluding plans.

## Local authority boundary review repair

The review of `f0cc38bbb8cbc7c4b666b255b42b032355cb9f4d` identified repeated
construction of Git commands, global process wiring, hidden capture and an
underspecified public module contract. Keep the existing object port and public
acquisition call. Bind one trusted runner per local authority, with immutable
executable, environment and deadline settings. Preserve Cuprum catalogue
enforcement, transport denial and the complete metadata sink. Separate pure
reference and tree interpretation. The process adapter owns private temporary
capture and checks exact byte counts before returning. No new provider,
transport or runtime dependency is needed.

Verify that acquisition leaves refs, object counts and working tree unchanged.
Use injected execution faults and a recording seam around real metadata
collection instead of patching globals. Replay the focused authority tests, all
sequential gates, the coverage receipt and a downstream cache witness. Revert
only this repair on failure. Existing line ceilings remain unchanged.

The recording runner test initially failed because the old command port lacked
capture. All 68 focused tests passed after the repair. Staged CodeScene and all
local Make gates passed, including 262 tests with two workers. SlipCover
measured 2,531 of 2,626 lines (96.38%). The pytest branch hook warning prevents
a branch coverage claim. Against b677e205 the counts are 1,732 of 2,900 code
lines, 47 of 120 configuration lines and 103 of 220 guide lines.

The locally built wheel has SHA-256
`e3b30485394234c7d91fe7b9213526adfda06075b26e17dcd34d1db781f1109a`. All 15
Python modules matched the source, archive and fresh CPython 3.14.7
installation byte for byte. Locked runtime installation, dependency checks and
installed help passed. Overlaying the three changed modules on cache revision
`26503c71fb5ff83957f7e4a1f6e67dac28f16c36` passed all 82 cache and authority
mode tests in an isolated copy. Hosted checks remain pending.

## Revision 6: fail closed on private capture errors

Review of 9ac840d identified a missing translation outside the command runner.
The capture adapter must redact filesystem errors before the transaction
attaches its current document ordinal. Exercise a missing capture on the first
ledger and verify that no later read occurs. Reuse the transaction fixture and
assert both requested and published paths for a nested index. Retain the
existing size mismatch and execution error codes. Run focused tests before and
after the change, then all gates. Revert this revision alone on failure.

The focused regression first exposed a raw FileNotFoundError containing a
temporary path. A missing capture now produces the static execution error at
position one and stops before the second ledger. An in-memory mutation dropping
the index parent failed the new nested test with missing-blob. The real Git
replacement control reads the substituted bytes through ordinary Git and the
original bytes through the adapter. Explicit command-environment checks
distinguish global configuration exclusion from lazy-fetch denial. The injected
metadata fixture now answers by operation instead of call order. Index, path
and behavioural errors have exact diagnostic expectations.

The initial mixed gate logs were discarded. Ruff required a raw regular
expression and Vulture prompted constructing the mock with its callback. After
the duplication gate identified two copies of Git repository setup, the
replacement witness joined the existing query-preservation test. This also
verifies that the replacement ref remains unchanged. No deadline or suppression
changed. The package initializer is byte-identical to the predecessor and
remains outside this adapter repair.

All nine Make gates passed with one worker, including 265 tests. Staged
CodeScene passed. SlipCover 1.1.0 reran all 265 tests and measured 2,574 of
2,673 lines (96.30 percent) on the historical scope. Branch coverage remains
unverified. The locked CPython 3.14.7 installation passed dependency checks and
help. All 15 modules matched wheel and source bytes. Wheel SHA-256 was
`79461a761df6d408b935e8e684d33beb16b9ee60f9e0ebe3eb2839376f485db3`. Against
b677e20 the revision adds 1,806 net code and feature lines of 2,900. The
previous configuration and guide counts remain unchanged. Hosted assessment of
this revision is pending.

## Revision 7, permanent transition model

Merge lifecycle revision fad4c04 into aa5c4e0 by ordinary merge. Preserve both
heads in a verified bundle and compare the staged merge with the predicted Git
tree before editing. Port the leased exhaustive oracle into the transaction
suite, retaining the existing generated property. Reuse its budget oracle and
keep all simulated state in tests. Require a separate positive and negative
count in every movement slice. Verify the model detects a fresh ref lookup and
a missing index debit, then run all gates. Recover from the saved heads if
integration fails.

The verified recovery bundle and predicted tree b45a00bf are retained in leased
evidence under `authority-m7`. The first lint sweep found a repeated fixture
assertion and a duplicate decoder call. Recording the full reference trace and
sharing typed document admission removed both. Each of the 18 slices checked
6,272 cases with exactly 448 publications. In-memory changes that resolved the
branch again or omitted the index debit failed the resolution trace and
first-error ordinal respectively. Hypothesis still exercises the original
ranges and shares the independent prefix oracle.

All nine Make gates and staged CodeScene passed, with 367 passing tests on one
worker. SlipCover 1.1.0 measured 2,853 of 2,954 lines (96.58 percent) after
excluding the virtual environment. A separate local replay with the hosted
branch option and no exclusions included 464 environment files and measured
44,600 of 87,036 lines (51.24 percent). Its tracked-file subset matched the
first run exactly, including 947 of 967 runtime lines. This replay used one
worker. The pytest branch hook warning prevents a branch coverage claim. Actual
hosted results remain separate.

The locked CPython 3.14.7 installation matched all 15 wheel and source modules,
passed dependency checks and displayed installed help. Wheel SHA-256 is
`b9aba25cbd74a77e1650e9cec4e951fb3688a2b7aeee237e45f83b75baa6183f`. Against
fad4c04 there are 1,993 net code and feature lines, 47 configuration lines and
103 guide lines. No runtime implementation changed in the model repair.


## Revision 8, qualification checklist

Assessment 8208449751 identified missing progress entries. Reconcile the
checklist with the dated implementation, model, wheel and hosted receipts
without changing code. No release has been selected, and the repository has no
published releases or tags at this review. A migration guide naming 0.1.0 and
0.2.0 would imply an unverified release boundary. Revisit the guide when the
release and its predecessor are known.

## Revision 9 — authority boundaries and Git request guards

Assessment 8208634787 identified two terse module descriptions. Explain the
relationship between the TOML decoder, the object port, the transaction and its
immutable result. No runtime logic changes.

- [x] Check existing coverage. The real Git branch movement test rejects a
  malformed ref with a generic authority error and checks an excessive object
  limit. It does not assert the exact name error or the runner call sequence.
- [x] Reuse the injected Git runner fixture pattern to check malformed names,
  a parent path, a negative blob budget and a tag object. The first four
  requests must make zero calls. A tag must stop after the type query. The
  focused test passed with 26 deselected.
- [x] Verify local and hosted checks for 187d464. Review remains pending.

The change adds 37 net code lines in existing files. It introduces no adapter,
dependency or command helper. Earlier wheel receipts identify their original
candidate and do not qualify the revised module bytes.

### Revision 9 qualification

Assessment 8209155171 requested the receipts for
`187d464088a19af33d00ca3cd57e2437ce2b532d` against
`fad4c041017b43303079cbd1d744b57cfafe555f`. Formatting, lint, type checking,
368 tests, dependency audit, Markdown, Mermaid, staged CodeScene and the
release build passed. Local SlipCover recorded 2,873 of 2,974 project lines in
`jobsworth`, `tests` and `scripts`. The unfiltered XML also included 464
virtual environment files.

The candidate wheel SHA-256 was
`17b3108ed8961a936eb557b6f605ffff24c926ec0fc6210e30e4f1a39304d808`. A fresh
CPython 3.14.7 environment installed locked runtime dependencies and the wheel.
Dependency checks and CLI help succeeded. All 15 installed Python modules
matched both archive and source bytes. Hosted checks passed.

- [Lint and tests](https://github.com/leynos/jobsworth/actions/runs/52672229910)
- [Validation](https://github.com/leynos/jobsworth/actions/runs/52672229865)
- [CodeScene](https://codescene.io/projects/89744/delta/results/9116990)

The saved module documentation assessment still named `e92fff2`. It cannot
establish review equilibrium for the revised modules.

## Revision 10 — integrate the qualified lifecycle parent

Preserve `187d464` in a verified recovery bundle. Merge
`64d0d8ba795407aa0e140c1ceb4f960fdcac16d3` by ordinary merge. The staged tree
matched the trial merge `37fe68f988631928bfe0279cb862347f2a1ff54f`. Only this
plan changes after qualification. The package and test trees are
`4a3edbab902f1f7a263ee69bdeb556611cf6a375` and
`e40fc65289ac09da50206ec1cb1104338a8df9bc` respectively.

- [x] Run formatting, format checks, lint, type checking, tests, audit,
  Markdown, Mermaid, staged CodeScene and the release build. All passed,
  including 380 tests. The local SlipCover replay also passed 380 tests. It
  covered 2,895 of 2,997 project lines in the same three directories. The raw
  report also measured 464 virtual environment files.
- [x] Install the candidate wheel with SHA-256
  `6e5e51e7d6f804feba7377af49e8b027b45571c300979c3aa440dfdffb531a9c` and locked
  runtime dependencies in a fresh CPython 3.14.7 environment. Dependency checks
  and installed CLI help passed. All 15 modules matched the wheel and source
  bytes.
- [x] Verify hosted checks and request renewed review on the published merge.

The bounded model simulates ports. It cannot prove native Git or TOML
behaviour. The pytest branch hook warning prevents a branch coverage claim.
Remote transport and the minimum supported Git version remain unqualified.

## Landed lifecycle integration, 30 December 2026

After #65 landed at `1cf17324fa4b77d03fe0967a6b795f9baab8c9dd`, the target tree
matched ca91b93 exactly. The integration used the explicit shared base 64d0d8b
to preserve the original review delta across the squash. The resulting tree
`55728c94605ae882f755ae950cf41198f9d29c7d` differs from af643e2 only in
inherited tests and documentation. Compared with main it adds 2,030 Python and
feature lines across twelve files.

All nine Make gates and staged CodeScene passed. Both runs passed 472 tests.
SlipCover measured 3,010 of 3,119 lines in tracked measured files including
tests. The vendored gate was absent and branch coverage remains unverified. The
rebuilt wheel reproduced SHA-256
`6e5e51e7d6f804feba7377af49e8b027b45571c300979c3aa440dfdffb531a9c`. A fresh
offline installation with hashed runtime dependencies on CPython 3.14.7 passed
dependency checks and CLI help. All 15 modules matched. Only this receipt and
the opening status changed after the full run.

## Review repairs, 30 December 2026

At 2259fef three review requests concerned port documentation, shared fixture
ownership and ambient Git settings. Document parameter, return and failure
contracts at the object, decoder and command boundaries. Move the shared
authority fixture to tests/conftest.py. Keep its immutable inputs, test double
and Git helpers together in tests/authority_support.py so consumers do not
import a collected module to request a fixture.

The new signing regression gave only the disposable fixture process a temporary
home requiring signed commits with an inert failing signer. The original helper
failed during commit. Use the existing Cuprum catalogue and replace the
environment with GitSettings values. The first repair also disabled the
ordinary Git replacement witness. Remove only the replacement restriction for
that explicit comparison call. The production adapter and every other fixture
command retain the restriction. No host configuration changed. All 91 authority
tests then passed.

A disposable archive added the five scope-specific source and test files from
child PR #67 at 0c886c1 to the candidate. All 63 scope cases passed. That child
still uses the index constant through the authority tests, without depending on
the removed fixture import. This is a compatibility check, not hosted
qualification. Revert the test and documentation repair together to recover the
prior fixture layout.

The duplication gate identified repeated Git initialization and policy commits.
Share one initialized repository, reader and committed policy via pytest. Seed
that commit from the same in-memory policy as the transaction tests. The
signing test still makes its own commit under the temporary home. Use explicit
pytest failures in non-test support code. Focused Ruff and the duplication gate
passed without exceptions. The child scope replay repeated successfully after
this consolidation.

All nine local Make gates passed after consolidation. Both runs passed 473
tests. Staged CodeScene reported no issues. SlipCover measured 3,033 of 3,152
tracked lines including tests. It did not measure the vendored
`scripts/uv_gate.py`. Branch coverage remains unverified.

## Multibyte path and branch controls, 30 December 2026

The lead qualified the wheel from fbdc670 on CPython 3.14.7. Its SHA-256 was
`c9efbf63c9ff39512af0e488d7d311ed6bb07f6438a317e0051dd550380f3027`. All 15
modules matched and 91 tests passed. The following test changes leave those
modules unchanged.

The review identified an ASCII-only boundary witness. Two-byte characters and
mixed-width relative paths now exercise the inclusive 4,096-byte limit. Every
witness has fewer than 4,096 characters. Replacing the encoded byte length with
a character count in an isolated interpreter failed the 4,097 and 4,098 byte
cases while both exact-limit cases still passed. A fresh interpreter passed all
95 authority tests.

The moving branch writes malformed TOML into the second ledger. Require
`invalid-toml` and document position two for the deliberately head-relative
reader. The pinned reader still succeeds. Move the independent prefix oracle
and its one MiB bound into the shared support module so the exhaustive and
generated tests no longer import each other. No production changes or new
dependencies were needed.

Both runs passed 477 cases. All nine Make gates and staged CodeScene passed.
SlipCover measured 3,045 of 3,164 tracked lines including tests, excluding the
unmeasured vendored script. Branch coverage remains unverified. The runtime,
manifest and lock match fbdc670. All 95 authority tests passed against that
installed wheel. Isolated Python initially omitted the archived tests from its
import path. Adding only the tests archive root resolved this collection error
without exposing checkout modules.

## Git observability, 30 December 2026

At bf3969d the observability warning identified an actionable loss of detail.
Cuprum 0.2.0b2 raises a TimeoutError subclass on an immediate deadline and
reports the executable filename on a failed spawn. A non-zero exit returns an
unsuccessful result. Preserve the existing non-zero, size mismatch and
unrelated I/O categories. Distinguish the timeout and missing executable before
the generic I/O fallback. A missing capture file is not evidence that Git
itself was missing.

Keep one opt-in debug event per failure. Use a fixed operation vocabulary, the
static diagnostic, elapsed monotonic time and configured timeout. Avoid a
second telemetry library, handlers, raw Cuprum events and operand logging. The
caller owns snapshot-level instrumentation. Preserve existing metadata overflow
priority and the static public error contract for normal Git exits.

Five focused tests failed before implementation. The real Cuprum controls
exercise a zero-second deadline, absent executable and non-zero Git exit. The
remaining tests verify omitted output, mismatched size, an unrelated missing
file, private diagnostics and silent application defaults. Reuse the existing
short-capture witness. All 101 focused cases, pinned Ruff and the duplication
check passed. The previous installed wheel predates this runtime change.
Requalify it before claiming installed behaviour.

The first lint run requested a structural match for operating system errors.
After that correction all nine Make gates passed. Both runs passed 483 tests.
Staged CodeScene reported no issues. SlipCover measured 3,133 of 3,255 tracked
lines including tests, excluding the unmeasured vendored script. Branch
coverage remains unverified.

An offline CPython 3.14.7 installation of the wheel built from a2e0cf7 matched
all 15 production modules. The wheel SHA-256 was
`bafb491e71ec0a9d51a03adbdfb7df7d5bf0a5ef33429624a88378cf072053a9`. CLI help,
dependency compatibility and all 101 archived authority and diagnostic cases
passed outside the checkout.

## Local lifetime and commit admission, 30 December 2026

The review of e3ab02f identified missing independent witnesses for local limits
and the resolved object type. Extend the existing invalid-index table. Boolean
and zero local lifetimes must fail with guardrail-lifetime. An omitted local
lifetime must fail with invalid-index. In each case only the index may have
been read. An injected runner that returns a tag for a peeled commit must fail
with commit-required after exactly two metadata queries. Tighten aggregate
exhaustion to snapshot-limit-or-cycle at document two, and the real Git size
and reference checks to object-limit and invalid-git-name respectively.

In separate interpreters, omitting the local field from lifetime validation
failed the Boolean and zero controls. Treating the field as optional failed the
missing-key control with a leaked KeyError. Removing the object type guard
failed the tag control. A fresh interpreter passed all 105 authority and Git
diagnostic cases. Focused Ruff and duplication checks passed. Only tests and
this plan changed. The previous wheel remains the runtime witness, with its
earlier 101 installed cases recorded separately.

Name both expected commands and configure the mock through its public API. This
preserves the exact ordered assertion and resolves the snapshot and unused
attribute lint findings. All nine Make gates and staged CodeScene passed. Both
runs passed 487 cases. SlipCover measured 3,152 of 3,275 tracked lines
including tests, excluding the unmeasured vendored script. Branch coverage
remains unverified. All 105 archived authority and diagnostic tests passed
against the unchanged e3ab02f wheel.

## Acquisition coordinates and document digests, 30 December 2026

Review of 797cf79 identified two public boundary checks. Supply traversal,
absolute and empty-segment index paths to acquire_snapshot with the existing
memory witness. Require invalid-acquisition, zero ref resolutions and zero blob
reads. Compare each published document and its SHA-256 digest with the original
index and ledger bytes in order. A comment and CRLF terminator make the second
ledger distinct without changing its policy.

An isolated extra ref resolution before validation failed all three invalid
path cases despite preserving the diagnostic. Stripping only the last ledger's
trailing whitespace before hashing failed the digest control. All four cases
passed in a fresh interpreter. Focused Ruff and duplication checks passed. Only
the authority test and this plan changed.

Both full runs passed 490 cases. All nine Make gates and staged CodeScene
passed. SlipCover measured 3,161 of 3,284 tracked lines including tests,
excluding the unmeasured vendored script. Branch coverage remains unverified.
The runtime, manifest and lock are unchanged from the installed wheel check.

## Domain admission at the decoder boundary, 30 December 2026

At 58e876f, 19 invalid inputs passed construction and bypassed early
transaction rejection through an injected decoder. All 38 corresponding tests
failed before repair. The frozen index now enforces the count bound, canonical
and distinct ledger paths, immutable group shape, exact repository membership,
unique names, namespace and typed guardrails. Ledger order survives admission.
The shared repository validator already checks DNS labels and lengths, so
remove the adapter's duplicate hostname expression. The domain retains the Git
suffix rule. Existing TOML error codes remain observable at the public boundary.

Skylos could not trace validation through implicit dataclass construction.
Share the explicit validated_contents method between construction and the
transaction. Returning only immutable namespace, path and group values rechecks
a value that skipped construction and isolates the transaction from subsequent
changes to the decoder's instance. Reject an absent index or missing slots at
position zero. A valid object is still insufficient to establish the decoder's
fidelity to its source. No generic decoder framework or additional dependency
is needed.

All 40 boundary cases passed. Omitting the transaction check in an isolated
interpreter failed all 19 injected corruptions. The 148 focused authority and
Git cases passed, as did 63 downstream scope cases using the five scope files
from 0c886c1 in a disposable archive. Focused Ruff, type, DF12 and duplication
checks passed. The previous installed wheel predates the constructor change.
Rebuild before claiming installed behaviour.

The explicit method passed the pinned Skylos gate without suppressions.
Repeating the transaction bypass with an unchecked tuple failed all 19 injected
cases. The restored 148 focused cases passed.

Both full runs on the explicit admission candidate passed 530 cases. CodeScene
then identified four complex functions and high mean complexity in
authority_types. Share immutable sequence and uniqueness checks between ledger
paths and group members. Keep uniqueness after string validation so invalid
entries cannot cause hashing failures. Separate guardrail checks from group
pair admission. Staged CodeScene, Ruff, Skylos, duplication and 70 focused
index and transaction tests passed after the repair. Requalify the revised tree
before publication.

The revised candidate passed all nine Make targets and staged CodeScene. Both
pytest runs passed 530 cases. SlipCover measured 3257 of 3382 tracked lines
including tests, excluding scripts/uv_gate.py. Branch coverage remains
unverified. A fresh CPython 3.14.7 installation matched all 15 package modules
and passed 148 authority and Git cases. The wheel SHA-256 was
`9fb1922347c4df4ae427bf6337891c884c71c38e71491f8064253e7847f20a61`.

## Accounting after the lifecycle squash

The immediate predecessor #65 landed at
`1cf17324fa4b77d03fe0967a6b795f9baab8c9dd`. This is the merge base of 8beceb6
and main. Comparing against the earlier b677e205 checkpoint also counts
lifecycle work incorporated by #65. The task budget follows the immediate
predecessor and its limits are unchanged.

The output of `git diff --numstat 1cf17324 8beceb6` gives 2,758 net Python and
feature lines plus 44 test fixture lines, or 2,802 net code lines. The manifest
and lockfile add three lines. The guides and design add 134 lines and the
roadmap has no net change. The ExecPlan is excluded. This clarification changes
only the plan and leaves all tested inputs unchanged.

## Separate Git metadata queries from private writes

The metadata query accepts arguments only. Capture creates its own private
destination. Both paths reuse the existing invocation record, executor and
bounded sink. A private invocation helper translates failures and calls a
shared logging function. The sink only buffers and tracks overflow. Monotonic
time measures diagnostic duration only and never enters policy evaluation.

The descriptor capture test detected explicit inheritance of Git stderr in a
disposable archive. Removing the stderr setting alone did not reproduce that
leak with the installed Cuprum defaults, even under capfd. A second check
requires explicit discard for metadata and raw capture. It failed when the
setting was deleted. Both tests passed on the restored tree, with all 149
focused authority and Git tests passing. The repair reuses existing records
without a new port. Against 1cf17324 the 20 source and test files account for
2,830 lines, within the 2,900 limit.

The command repair passed all ten Make gates including build-release, plus
staged CodeScene. Both test runs passed 531 cases with private temporary
storage. SlipCover measured 3,262 of 3,386 tracked lines including tests,
excluding scripts/uv_gate.py. Branch coverage remains unverified. A fresh
CPython 3.14.7 installation matched all 15 package modules and passed 149
authority and Git tests. The wheel SHA-256 was
`14bdeaf4821e7a801eec09facee807a078b60519bc48d0910c24e71d8aca6138`.

## Published examples review repair


Review 8217340283 confirmed that this additive API needs no release migration.
It identified a missing executable contract for the guide. The remaining 70
code lines cannot accommodate both the shared loader and integration controls.
Apply the owner's doubling rule from 2,900 to 5,800 net code lines. Retain the
configuration and documentation limits. Use the already locked Markdown parser
as a direct development dependency instead of writing a fence parser. Reuse the
committed Git fixture, installed wheel, bounded runner and offline archive
double. Exercise Make variable propagation in a disposable target to avoid
recursive tests or starting workflows. Check rejection of malformed fences and
missing or repeated identifiers before repeating the full gates. Revert this
repair together if its guide and loader cease to agree.

Before adding the markers, the workflow scenario and refresh preview failed at
the first unmarked fence. The nine focused checks then passed. Nested Make
initially added directory messages, so the runner now excludes inherited Make
settings. The installed Python example printed the exact disposable commit.
Separate marker and delimiter validation removed the complexity finding. Tree
f39c649 passed the sequential Make gates including release build, staged
CodeScene and 539 tests twice. SlipCover recorded 3,337 of 3,463 tracked lines
with the existing rewrite warning and missing vendored gate. Against 1cf17324
the totals are 2,977 code and fixture lines, six configuration lines and 156
guide and design lines. Hosted qualification and renewed review remain open.

## Closing fence correction

Review 5097062354 identified valid longer closers rejected by exact equality.
The red run also exposed a false close on an indented code line. Retain the
parser's token boundaries. Check the last line for up to three leading spaces,
the complete opening delimiter, optional repetitions of its character and
optional horizontal whitespace. Two longer examples and the indented
counterexample failed before this change. Preserve rejection of mismatched
characters, short closers and missing terminators.

All eleven focused loader cases passed. Tree a698f621 passed the sequential
Make gates including release build, staged CodeScene and 544 tests twice.
SlipCover measured 3,345 of 3,471 tracked lines with the existing rewrite
warning and unmeasured vendored gate. Against 1cf17324 the totals are 2,989
code and fixture lines, six configuration lines and 157 documentation lines.

## Unknown index fields

Assessment 8218468298 requested separate unknown-key checks without removing
any required field. Reuse the valid two-ledger index. Add a key before the
first table or inside the final guardrails table. Both cases report
`invalid-index` at document zero and read no ledger. In isolated copies,
allowing the extra key at only one boundary failed exactly the corresponding
test. The other boundary still rejected it. No decoder change was required. The
extra 13 test lines bring the code and fixture total to 3,002.

Tree a6a65355 passed the sequential Make gates including release build, staged
CodeScene and 546 tests twice. SlipCover measured 3,354 of 3,480 tracked lines
with the existing exclusions and rewrite warning. Only this receipt follows the
formatted test tree.

## Verification follow-up on 30 December 2026

Assessment 8218766641 identified two weak controls. Reuse the valid policy
configuration fixture in both slots of the existing ledger rejection matrix.
Each position must raise `ledger-namespace` with its document ordinal before
returning a snapshot. Replace the disposable Makefile with a dry run of the
repository recipe. Only the published opt-in may set `RUN_ACT_VALIDATION=1` on
the pytest invocation. Neither expansion launches a workflow.

All 15 focused cases passed. In an isolated archive removing the ledger type
guard caused both configuration cases to raise an attribute error. Changing the
Make assignment to zero failed the workflow scenario. The other 12 cases
passed. Reusing the matrix and the existing command runner adds 15 net code
lines and no dependency or fixture.

A direct probe of `execute_git` with the locked Cuprum 0.2.0b2 and
`git --version` sent all 19 bytes to the metadata sink with echo enabled. With
a file destination the sink stayed empty and the file matched those bytes
exactly. This checks both output modes on the installed version.

Tree `46b269f8ed8e40f34b0d06f1541af998c20cf02b` passed the sequential Make
gates, release build and staged CodeScene. Both runs passed 548 tests.
SlipCover measured 3,361 of 3,486 tracked lines with the existing rewrite
warning. This receipt corrects the net count above to include the six lines of
return documentation required by lint.

Hosted act-validation job 163222882939 on `7e5275b` failed the default control.
The parent Make exported its opt-in. Setting both workflow flags to one
reproduced the observed pair of true results locally. Exclude both flags only
from the isolated child command environment alongside the existing Make
variables. With the same parent environment the published command now opts in
and its flag-free control stays off. The outer workflow is unchanged.

## Revision on 30 December 2026, index wire types

At `7d9df75ba778222f4b55d7dbacfbb4db9cc2e48e` the local gates, release build
and staged CodeScene passed. SlipCover measured 3,362 of 3,487 tracked lines
with the existing rewrite warning. Hosted act-validation job 163225778423,
lint-test job 163225778561 and CodeScene result 9122748 passed. The review
request and the plan assessment are separate from approval.

Reuse the unknown-key matrix to reject a Boolean version, integer namespace,
integer ledger path and Boolean group member at document zero. Require the
specific error and only the index read. All six cases passed. Removing only the
exact version type check failed the Boolean case because Python compares true
equal to one. The other five passed. No runtime rule changed.

Review 6559393112 extended the matrix to include the string version and an
integer group member. The mixed ledger array now has a valid first element. All
eight cases passed. The same mutation failed only the Boolean version. The ten
requested test module descriptions now identify their boundaries, fixtures and
consumers. The testing and documentation review requests remain open until
reassessed.

Tree `342b1657b700d0860bc5cba75d01e5b84b21ce3d` passed the sequential local
gates, release build and staged CodeScene. Both runs passed 554 tests.
SlipCover measured 3,377 of 3,501 tracked lines with the existing rewrite
warning. Rewrapping five module descriptions then reduced the cumulative change
outside docs from 3,112 to 3,109 net lines.
