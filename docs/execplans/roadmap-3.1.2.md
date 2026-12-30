# Verify cached policy and explicit authority modes (3.1.2)

Status is PARTIAL. M16 integrated the composition parent. M17 clarified module
responsibilities. M18 qualified observation of completed acquisitions and M19
checks a failed cold collection. M20 isolates the observation adapter. M21
integrates the composition parent. M22 isolates envelope checks. Remote live
transport is unqualified and the roadmap remains unchecked. Branch
`roadmap-3.1.2` builds on `2d0b4409f604d2fcf5ce65b11c58b3b6d07de44a`. The
tracked plan is `docs/execplans/roadmap-3.1.2.md`.

## Purpose and big picture

A caller chooses live, pinned or local-only authority mode explicitly. Live
mode must resolve the requested authority on every invocation. Pinned mode uses
one specified immutable commit and reports that revocation state since the pin
has not been checked. It does not claim that a later revocation exists.
Local-only mode performs no authority or cache access. Corrupt, mixed or
unavailable evidence produces a structured incomplete result and no usable
central grants. Cache availability never changes the chosen mode.

## Conformance basis

Roadmap task 3.1.2 follows 3.1.1. Design revision 0.3 sections 2 and 5 and
terms-of-reference goals G2, G3 and G4 govern the work. Accepted ADR 0001
remains unchanged. The baseline main is
`560fa5531d3811a729c886aab216474a6fc1c8cc`. Record the exact 3.1.1 predecessor
and schema revisions before implementation. This task does not implement scope
matching, scanner execution, grant creation, remote policy changes or migration.

## Context and orientation

The main baseline is a scaffold. Task 1.2.1 introduces document validation.
Task 3.1.1 introduces a pure atomic snapshot constructor and local Git adapter.
The authority plan explicitly retains a remote-fetch gap. The expected API is
`acquire_snapshot(source, ref, index_path, *, total_limit=8MiB)`, returning an
immutable commit, raw policy documents and sorted groups. `AuthorityObjects`
supplies `resolve(ref)` and `read_blob(commit, path, limit)`. Confirm these
through CodeGraph after the predecessor is frozen. The predecessor caps each
blob at 1 MiB, total snapshot bytes at 8 MiB and the ledger count at 128. Cache
encoding and Git membership metadata need separate explicit limits in M1. This
draft cannot claim live network authority qualification from local Git
fixtures. No comparable cache ExecPlan or tolerance revision history exists on
the baseline.

Implementation must retain the predecessor's canonical authority identity,
index path, full commit, complete document set and original bytes. A checksum
manifest alone does not establish that documents belong to a Git commit. Choose
a bounded cache representation which verifies membership against the commit's
Git objects, or explicitly retain the implementation blocker. Do not substitute
self-reported digests for commit membership.

## Constraints

The domain owns mode orchestration and cache/source ports. Filesystem and Git
adapters do not call each other. No ambient ref or implicit fallback is
permitted. Live resolution occurs once before a cache hit can be selected.
Pinned requires a full immutable commit identifier. Local-only requires no
central ref and returns explicit provenance. Policy structural validation is
replayed before any cached snapshot becomes usable. Every document belongs to
the same commit, authority and index path. Namespace, groups and all ledgers
must validate atomically. No lifetime ceilings are adopted.

Cache writes use a private sibling staging location and atomic publication.
Partial writes and interrupted validation do not expose usable snapshots. Use
immutable entry files and unique staging names in one private directory.
Publication atomically replaces one entry while open readers retain their
complete original inode. Admission of an existing cache directory must check
owner, permissions and symlink races rather than assume a safe path. Reject
symlinks, path traversal, unexpected files and excessive object/total size
before unbounded capture. Directory permissions and concurrency rules must be
explicit. Cache keys include canonical authority identity, full commit, index
path, cache format version. Format one admits policy schema one only. Do not
cache secrets or put evidence under the scanned tree. Retention and deletion
stay separate from correctness. No network transport is silently inferred from
local tests.

## Tolerances (exception triggers)

Before implementation, survey predecessor callers, tests, configuration and
guides through CodeGraph. Count source and tests as code, manifest/lock hunks
as configuration and guides as documentation against the immediate predecessor.
Approved ceilings are 4,700 net code lines, 100 net configuration lines and 220
net documentation lines across 48 non-plan files. ExecPlan files are excluded.
Confirm these budgets after the API and cache representation survey. A new
trust assumption, unsupported transport, unbounded object transfer or changed
accepted ADR requires escalation with alternatives. Owner standing execution
authorization covers the completed reviewed plan.

## Milestones

M1 freezes the predecessor API, proves the chosen authority source behaviour,
verifies the cache representation and records review findings, exact paths,
size ceilings and counting commands. Commit the reviewed plan after sequential
Markdown gates, then push a checkpoint.

M2 adds failing mode/cache tests before implementation. Implement the pure mode
coordinator and bounded cache adapter. Test a genuine local Git authority
through the public application boundary. Preserve raw bytes and deterministic
provenance. Finish with full local gates and installed-wheel qualification.
Only claim remote transport support if actual bounded fetch evidence exists.

Recovery uses new corrective commits. A failed staged write is ignored and
retained only according to the cache retention policy. Never delete existing
unique evidence or alter live policy to recover.

## Verification plan

Invariant C1 requires live success only after successful authority resolution.
A warm verified cache plus an unavailable source must produce incomplete.
Record source-call counts to show the cache does not bypass resolution. Move
the authority branch between calls and verify the later call reports the new
commit. Move it during one acquisition and verify all documents retain the
first resolved commit. A seeded fallback fault must fail these tests.

Invariant C2 requires pinned output to retain the selected commit and a delayed
revocation diagnostic. Populate cache at A, publish revocation at B, and prove
pinned A remains A while live sees B. A missing or malformed pin must fail. The
witness must contain a nonempty synthetic draft ledger so an empty result
cannot hide an acquisition omission. No actual grant is created.

Invariant C3 requires complete, validated cache contents with Git membership.
Mutate one document byte, omit a ledger, substitute another authority/index,
change schema/version, edit a sidecar object ID or recompute sidecar checksums.
Reject the edited entry against commit tree membership, including the index
path and every ledger path. Each must invalidate the cache through its public
read operation. Use real Git fixtures to test the membership boundary and an
independent Git verification command as oracle. Bind authority identity and
index path to the configured request. The full requested commit is the root of
membership verification. Specify commit/tree/blob hashing, tree-path traversal
and all retained proof objects before choosing the format. The precise command
and representation await M1. If this representation cannot be bounded with the
predecessor's API, stop affected implementation and record the missing
prerequisite.

Invariant C4 requires atomic publication and cache isolation. Inject failures
before and after each staging step. Readers observe the previous complete entry
or the new complete entry, never a partial one. Test concurrent writers,
symlink paths, separate authority identities and excessive file/aggregate size.
Set explicit finite bounds in M1 before implementing this contract.

Invariant C5 requires local-only to perform zero source/cache calls. Poisoned
ports which raise on access prove this outcome. Property tests generate mode
and availability partitions against a small independent transition table.
Classify successful live, successful pinned, local-only and incomplete cases.
No rejected-case filtering may remove a material partition.

Git object format and filesystem atomic replacement on the supported platform
are external interface axioms. Tests exercise owned orchestration against those
interfaces. No formal proof is claimed. Native scanner coverage and hosted CI
remain separate evidence.

Named pytest regressions and real Git scenarios deliver the planned behavioural
cases through the public application boundary. They replace the proposed
separate pytest-bdd feature: existing fixtures exercise the complete transition
without a second step-binding layer. The C5 Hypothesis test generates mode,
availability and cache-state partitions against an independent outcome table
without rejected-case filtering. Poisoned local-only ports raise on any read;
explicit counters verify zero source and cache access.

Exact focused commands and expected red import or contract failure will be
filled after the predecessor API survey. A scrutineer exclusively runs
`make fmt`, `make check-fmt`, `make lint`, `make typecheck`, `make test`,
`make audit`, `make markdownlint` and `make nixie` sequentially with logs in
`/tmp`. Installed-wheel tests use fresh Python 3.14 environments and replay the
same authority, documents and mode for deterministic output.

## Risks

The predecessor currently supports local Git object stores. Remote live policy
cannot be advertised without a bounded transport. Git membership verification
may require a prerequisite API extension. Cache concurrency and atomic rename
need a concrete platform contract. These uncertainties are M1 decision gates,
not implied implementation permission to weaken verification.

## Progress

- [x] 2026-12-29 reconciled task 3.1.2 against design and authority draft.
- [x] Expert review and predecessor API reconciliation.
- [x] M1 reviewed plan checkpoint pushed at `8b7ca557`.
- [x] M2 implementation and local acceptance evidence.
- [x] M2 commit and SSH publication, with the exact receipt in the leased
      ledger.

- [x] M3 review repairs at `c04ceee` with receipts in `cache-m3`.
- [x] M4 reassessment at `4ab2826` with receipts in `cache-m4`.
- [x] M5 composition defaults at `26503c7` with receipts in `cache-m5`.
- [x] M6 isolate application wiring and consolidate the envelope codec.
- [x] M7 retain descriptor ownership across stream construction.
- [x] M8 isolate the Git adapter and remove the command re-export.
- [x] M9 protect directory ownership and preserve the first publication error.
- [x] M10 integrate revised composition admission and authority validation.
- [x] M11 exercise generated envelope identities and exact byte limits.
- [x] M12 integrate updated authority, scope and composition controls.
- [x] M13 discriminate pin rejections and isolate Linux cache storage.
- [x] M14 isolate request admission and replay current C4 stream faults.
- [x] M15 integrate typed composition admission and its usage example.
- [x] M16 integrate the revised composition parent and replay revocation.
- [x] M17 document module responsibilities and replay downstream tests.
- [x] M18 observe completed acquisitions and verify logging isolation.
- [x] M19 verify a failed cold collection and align counter guidance.
- [x] M20 isolate observation and inject the elapsed clock.
- [x] M21 integrate landed authority and composition changes.
- [x] M22 isolate duplicate and unexpected cache fields.
- [ ] Qualify bounded remote live transport.

## Surprises & discoveries

The authority task retains remote fetching as a gap. Cache provenance needs Git
membership evidence in addition to raw-byte digests.

## Decision log

2026-12-29 drafted modes and verification before selecting a cache format. The
chosen format must establish coherent commit membership. Exact APIs and bounds
await predecessor reconciliation.

## Outcomes & retrospective

The local-transport cache and mode implementation is qualified. Remote
transport remains outside the qualified profile. The final accounting and
receipts below supersede historical draft states.

Historical planning state follows. The reviewed plan checkpoint is pushed.
Implementation is uncommitted in the isolated worktree pending predecessor
integration and full gates.

Revision note. The initial draft makes cache authenticity, transport limits and
non-vacuity explicit before implementation begins.

Revision note. Recorded the authority API and current size bounds, and
incorporated expert review on commit membership, cache metadata limits and
precise pinned-mode revocation wording. M1 representation remains open.

Revision note. The second reviewer confirms the source-transport decision is a
prerequisite to a complete live-mode claim. M1 must demonstrate that boundary
before implementation. Public cache-read mutations and private generation
publication semantics are now explicit.

Revision note. Standing execution authorization now applies to the isolated
worktree based on checkpoint `53fc910`. M1 selects a bounded JSON envelope with
raw Git commit/tree/blob objects encoded in base 64. Pure verification hashes
every object and traverses exact regular-file paths from the requested commit.
The configured authority identity and index path form the cache key alongside
the commit. The envelope is capped at 32 MiB, at most 512 objects of 1 MiB
each, with decoded aggregate capped at 16 MiB. Snapshot limits remain 8 MiB.
Each cache generation is an immutable file with owner-only permissions under a
private owner-only directory. Unique temporary files are atomically replaced at
one cache-key path, so concurrent readers retain either complete version. Local
Git stores are the supported live source. Remote fetch remains an explicit
unsupported transport. This is a local live-mode qualification only. No CLI
surface is added by this task.

Revision note. Implementation previously paused at the code-size tolerance. The
current seven new code/test files total 1003 lines against the provisional
900-line ceiling. Required documentation and structural lint repairs, real Git
branch-movement qualification and generated object membership checks account
for the additional size. The lead has been asked to approve a 1200-line code
ceiling or split delivery. Configuration and documentation ceilings remain
unchanged. No implementation commit or milestone pass is claimed.

Revision note, 2026-12-29. The owner raised the net code ceiling from 900 to
1,200 lines for Git membership tests and lint repairs. Current usage is 1,003
lines. Other limits remain unchanged. Resume implementation and requalify the
revised candidate.

Revision note. Focused red evidence recorded a missing policy_cache module in
`/tmp/jobsworth-cache-red.log`. The exact membership witness then passed.
Current focused tests include real local Git branch movement, cached pin replay
with an absent source, a warm-cache live outage, concurrent writers, symlink
rejection and generated SHA-1/SHA-256 object membership mutations. These tests
have used predecessor modules via a temporary import-path bootstrap. They do
not replace qualification of the final integrated candidate.

Revision note. The owner approved a 1500 net code-line ceiling after the
1285-line overrun of the earlier 1200 ceiling. Count three new production
modules and five test modules against immediate predecessor `06898db`,
including required docstrings. Exclude guides and this plan. Configuration 100
and documentation 220 ceilings remain unchanged. Forecast Ruff formatting
before approaching 1500. Resume integration and negative-case qualification.

Revision note. Integrated the authority witness commit
`68e0c4f088a38c20f5b552a147e3c606cd82a6a4`. The own-plan replay is unchanged
under range-diff, and recovery stashes remain retained. Latest default-scope
SlipCover run passes 219 tests and measures 95.40% lines against the 96.04%
requirement. Its branch metric remains unqualified because of the recorded
pytest branch-hook warning. Reports are `/tmp/jobsworth-cache-coverage-4.xml`
and `/tmp/jobsworth-cache-coverage-4.out`. There are no scope exclusions.

Current exact accounting is 1488 new code lines against the 1500 ceiling,
including the three new production modules and six test modules. Guides use 44
documentation lines and configuration remains unchanged. CodeScene reports 8.49
for policy_cache.py, 8.74 for cache_files.py and 9.68 for authority_modes.py,
with complexity warnings recorded in `/tmp/cache-codescene-check.out`. These
warnings remain unresolved.

The actual built wheel installed and replayed a cache proof successfully in a
fresh Python 3.14.7 environment outside the source tree. Its SHA-256 is
`5b6a1a9ea3b13b91d6d46b3d7834fa4d17e2f5d67d54bc1e995ae3c67e2ba477`. The wheel
retains runtime Cyclopts 4.25.2 and Cuprum 0.2.0b2. This receipt does not
establish readiness while coverage and CodeScene gaps remain. No implementation
commit has been made. Remote transport remains unsupported.

Revision note. The owner authorized budget-neutral simplification within the
1500-line ceiling. Git object framing and bounded collection are now in
`jobsworth/git_proof_codec.py`, strict JSON decoding in
`jobsworth/cache_codec.py`, membership values in `jobsworth/policy_cache.py`,
filesystem publication in `jobsworth/cache_files.py`, and mode coordination in
`jobsworth/authority_modes.py`. Public runtime call signatures are unchanged.
The interruption test remains in `tests/test_cache_rejections.py`; its former
standalone file was consolidated. Independent test-side Git construction now
supports both SHA-1 and SHA-256 for the unchanged generated negative control.

All five source modules scored 10.00 without warnings in scoped CodeScene. The
latest full code gates pass, including 219 tests and dependency audit. Reports
use `/tmp/*jobsworth-cache-5037-roadmap-3.1.2*.out`. Earlier complexity and
coverage receipts remain historical evidence only. Renewed default-scope
coverage and a rebuilt installed wheel are still required before completion.

Historical accounting against `68e0c4f` was 1493 added Python source/test lines
across five production and five test files. The two modified guides bring the
non-plan file count to twelve. Configuration is unchanged. This ExecPlan
remains excluded. Count with `wc -l` on those ten new Python files, then
reconcile against staged `git diff --numstat 68e0c4f` before committing. No
implementation commit has yet been made. Remote transport remains unsupported,
and the supported live source is an authoritative local Git store.

Revision note. The owner approved a 1750 net code-line ceiling for task 3.1.2
on 2026-12-29 after the real composition rebase remained below the existing
coverage threshold. Earlier ceilings were 900, 1200 and 1500 lines. The revised
allowance funds meaningful filesystem mutation and contradictory-input
controls, not threshold changes or scope exclusions. Other category and
file-count limits remain unchanged. The immediate base is composition
`5c663b5ac46f0684d6ce8ec531664c6e2ed75a48`. All new source/test lines,
including fixture data and docstrings, remain code. That historical count was
below 1500; final accounting follows.

Revision note. Final qualification uses composition
`5c663b5ac46f0684d6ce8ec531664c6e2ed75a48`. All nine new Python files are
staged. Initial implementation accounting was 1548 code lines across five
production modules and four test modules, 44 guide lines, zero configuration
lines and eleven non-plan files. Ceilings remain 1750 code, 100 configuration,
220 documentation and twelve files. This plan is excluded. Historical counts
above describe their revisions. The review accounting below supersedes this
historical count.

The initial estimate omitted strict lint documentation and fault-injection
costs. Approved ceilings changed from 900 through 1200 and 1500 to 1750. An
intermediate extraction briefly reached 1505 lines before planned consolidation
restored the approved bound, before any implementation commit. Estimate codec
boundaries and failure controls together in future work.

The initial SlipCover 1.1.0 run on Python 3.14.7 passed 365 tests and measured
3514/3650 executable lines, or 96.27%, above the unchanged 96.04% threshold. No
scope exclusions were used. The branch metric is 96.14%, with qualification
limited by the recorded pytest rewrite-hook warning. Receipts are
`/tmp/jobsworth-cache-coverage-13.xml` and
`/tmp/jobsworth-cache-coverage-13.out`. All five scoped CodeScene scores are
10.00 without warnings. All sequential Make gates pass, including DF12 and
duplication. Final logs end in `/tmp/*jobsworth-cache-5037-roadmap-3.1.2-*.out`.

The initial wheel passed installation, CLI help and cache replay from outside
the checkout in a fresh Python 3.14.7 environment. Its SHA-256 is
`c93e534e5bb0d85614ae1ea1e2731cb9dd69dba01d86f8330f82020d45e6a2f2`. Runtime
metadata requires Cuprum 0.2.0b2, Cyclopts 4.25.2, packaging 26.3 or newer and
semantic-version 2.10.0 or newer. These dependencies are locked in the
inherited project lockfile. Earlier wheel and coverage receipts are historical.
Supported transport is an explicitly selected authoritative local Git store.
Remote fetching and published-release qualification are not claimed.

Final revision. The local-transport implementation is complete. All code,
documentation, coverage, CodeScene and installed-wheel acceptance checks are
clear. Exact publication identity is retained in the leased execution ledger;
Git history supplies the implementation commit. The whole-roadmap lifecycle,
review, merge, consumer migration and release qualification remain lead-owned.
The supported live source is an authoritative local Git store. This completion
does not claim remote transport, a published package, branch coverage without
its documented limitation, or a migrated consumer.

Publication repair. Review of the exact implementation diff against PR 72 base
`5c663b5ac46f0684d6ce8ec531664c6e2ed75a48` found five literal stash-table rows
introduced during replay: three in the developers’ guide and two in the users’
guide. Remove those rows only. No table separator residue was present. Every
predecessor line and every cache explanation remains intact; guide accounting
is corrected from 49 to 44 added lines. Documentation gates qualify this repair
separately; runtime source and existing acceptance receipts are unchanged.

Review repair. Reconcile stale status and design/guide statements with the
local profile and record the JSON envelope decision in design section 5. The
roadmap remains unchecked until the lead reconciles the stack at its acceptance
boundary. Local authoritative Git stores are qualified; remote transport is an
explicit gap. No roadmap completion is inferred from this repair.

Add the promised C5 Hypothesis oracle across four modes, two availability
states and three cache states. Valid cached pins remain eligible during an
outage; invalid cache entries fail. Preserve named regressions and strengthen
local-only poisoning and live revocation provenance. E2E confirms its real Git
outage wrappers do not depend on the corrected in-memory fixture.

Assessment requires structured incomplete selections for expected evidence and
filesystem errors, with absent snapshot, stable diagnostic, document position
and known commit. Interruption and programming failures remain visible. Public
cache reads now require a complete validated policy snapshot; nonblocking entry
admission rejects FIFOs. Requalify all affected callers and verification before
publication. Final review receipts and revised accounting follow gates.

Architecture review names the application command `acquire_authority`, with
private replay/query logic and an explicit cache publication port. No parallel
public cache-only live query is introduced. `ProofCache` construction performs
no filesystem effects; `store` creates the private directory and absent-root
reads are cold misses. E2E is notified of the unreleased internal API rename. A
formatter forecast briefly reached 1754 code lines; stop before further gates
and consolidate redundant fixture documentation without removing assertions.

## Review plateau qualification

The final review repair is qualified on composition predecessor
`5c663b5ac46f0684d6ce8ec531664c6e2ed75a48`, without a rebase. Current
accounting is 1750 net code lines, 93 net documentation lines, zero
configuration lines and twelve non-plan files. The approved ceilings are 1750,
220, 100 and twelve respectively. Code includes fixture data and docstrings.
Review formatting/documentation forecasts briefly reached 1758 lines before
consolidation; no over-limit implementation was committed or published.

`acquire_authority` reports expected evidence and filesystem failures as an
immutable incomplete selection: absent snapshot, stable diagnostic, available
document ordinal and known commit. Filesystem diagnostics omit raw paths.
Interruption and programming failures propagate. Replay queries and publication
remain separate port methods; there is no public cache-only live query.
`ProofCache` construction performs no I/O. Both public reads and publication
validate complete policy membership; nonblocking admission rejects FIFOs.
Guides and design describe these implemented contracts and the bounded format.
Owned module documentation findings are fixed in `authority_modes.py` and
`policy_cache.py`; inherited module findings remain with their owners.

No GitHub releases were listed by the authenticated release API; no published
v1 callers are known. This makes no claim about untracked external callers. The
internal command rename and structured result contract were sent to the E2E
owner and captured in context pack `pk_mp2ihq2a`, revision 4.

### Contract argument and negative controls

Assume typed request fields, immutable Git object contents at an admitted
commit, trusted adapters and the documented Linux filesystem semantics. A
central complete selection contains one fully validated snapshot; an incomplete
selection contains none. Commit provenance is assigned after admitting its full
identifier. Mode admission precedes cache access; live resolution precedes
every cache lookup. A warm cache cannot convert a failed live lookup into a
successful selection. The independent 24-partition Hypothesis table checks
modes, source availability and cold, valid-warm or invalid cache states.
Poisoned local-only ports prove zero source and cache calls.

A disposable experiment ran the named warm-outage regression successfully, then
injected silent fallback to a valid cached pin. Its exact `Refuse outage`
assertion rejected the mutation. The in-memory reference was restored and
tracked bytes stayed unchanged. Receipt: `/tmp/cache-seeded-fallback.out`. This
establishes non-vacuity, not a formal proof against arbitrary changes.

Public reads reject missing index/ledger blobs and a replacement blob with its
own recomputed ID while the original commit/tree remain selected. Native Git
2.52.0 independently matched all four retained objects in each SHA-1/SHA-256
synthetic proof: commit, tree and two blobs. Exact command:
`git --git-dir=<store>/.git hash-object --literally -t KIND --stdin`. The
initial harness used the worktree directory instead of `.git`; its failed
receipt is preserved separately. Logs are
`/tmp/cache-review-proof-git-oracle.out` and
`/tmp/cache-review-proof-git-oracle-harness-path-failure.out`. This qualifies
object framing only. The later native-path witness below separately verifies
commit-to-path membership. Neither claims remote transport or full native
SHA-256 policy authority acquisition. The committed real-Git mode witness uses
the normal local repository profile.

Atomic replacement partitions failures before staging creation, during
prepublication writing and at/after publication. Committed cases inject
`mkstemp`, file-sync and replace failures, plus interruption after replacement.
Before publication the original entry remains unchanged and temporary files are
removed. After replacement readers may see the new complete inode. A separate
disposable harness injected write and flush errors through real staging streams
with normal context-manager ownership. Both retained old entry bytes, left only
the original entry, closed the real stream and made `fstat` return `EBADF` for
the staging descriptor. Receipt: `/tmp/cache-write-flush-fault.out`. These are
independently replayed harness cases, not additional committed unit tests.
Standard-library ownership and Linux atomic replacement remain explicit
interface assumptions.

Cache-local Git tests establish branch movement and old-pin retention. Actual
active-grant revocation and movement during acquisition require dependent 3.2.3
replay. Its `test_branch_movement_and_pin_have_distinct_policy_evidence` cases
retain FIRST/SECOND at A, delete FIRST at B and compare live B with pinned A.
Resolution-outage and object-outage witnesses use actual local Git adapters.
The immutable dependent replay below now supplies current witnesses on this
command/result API. Earlier prototype receipts remain historical. The roadmap
checkbox remains lead-owned at the stack's acceptance boundary.

### Final receipts and limitations

Fresh sequential `make fmt`, `make check-fmt`, `make lint`, `make typecheck`,
`make test`, `make audit`, `make markdownlint` and `make nixie` pass. The full
suite passes 375 tests. Lint includes DF12, duplication and workflows. Scoped
CodeScene reports no issues. The fresh test log is
`/tmp/test-jobsworth-cache-5037-roadmap-3.1.2-25.out`; other gate logs use the
same candidate prefix under `/tmp`.

Default-scope SlipCover passes 375 tests and measures 3668/3795 executable
lines (96.65%), above the unchanged 96.04% threshold, without exclusions. The
reported branch value is 96.14%, but the pytest rewrite-hook warning prevents
claiming full branch qualification. Receipts:
`/tmp/jobsworth-cache-coverage-oracle-final.xml` and
`/tmp/jobsworth-cache-coverage-oracle-final.out`.

The rebuilt wheel passes fresh Python 3.14 installation, CLI help and installed
authority-mode checks outside the checkout; imports resolve to site-packages.
Synthetic SHA-1/SHA-256 cases cover cold live acquisition, cached pin during
outage, local-only and structured live outage without a snapshot. Wheel SHA-256:
`68683f95642e6f1394cdb49844a9df492794e6493d176f2beaf9f7c69550bd6d`. Metadata
requires Python 3.14+, Cuprum 0.2.0b2, Cyclopts 4.25.2, packaging 26.3+ and
semantic-version 2.10.0+, all locked runtime dependencies. Receipts:
`/tmp/cache-review-{build,install,cli,authority}.out`.

Source and test bytes stayed unchanged across qualification. The nine-file
source manifest SHA-256 is
`f07b4d41102d4f242c973d69dd9659415b61156d5451a015f4d9b9bbfa32f780`. The
canonical manifest is retained in the leased execution evidence area.
Publication records final commit and remote readback separately to avoid
self-referential commit identifiers here. No remote authority fetch, published
package, consumer migration or release qualification is claimed.

Committed delta review caught one test method at complexity 10 against its
warning boundary of 9. Express the full successful/one-load/cold model state as
one tuple equality. This preserves all 24 partitions and assertions while
reducing the method's branching. Requalify the test and final committed delta
before publication; the prior commit remains unpublished.

The first simplification reached complexity 9, which still emitted a warning at
the boundary. The full joint-state equality preserves the same three facts and
targets complexity 8 without an extra helper or a dropped partition.

The final joint-state predicate passes all 375 tests and CodeScene reports
10.00 without warnings for the property test. Fresh full Make gates pass and
the final default-scope coverage remains 3668/3795 (96.65%). The packaged
modules are byte-identical to the installed-wheel qualification; the manifest
records only the test file changing after that qualification. Wheel, native Git
and disposable fault receipts therefore remain applicable. The final test
repair was published as `e712f4bdbfbdeac946b6677f1daa65ab00e7c17a`; its exact
committed delta is clear and the remote readback matches.

## Follow-up verification receipt (assessment 8190527603)

The assessment confirms structured incomplete results, complete policy evidence
at public cache boundaries and nonblocking FIFO admission. This follow-up
changes documentation only. The developer guide now distinguishes cache-port
exceptions from the application's incomplete result. Runtime/test source
manifest remains
`f07b4d41102d4f242c973d69dd9659415b61156d5451a015f4d9b9bbfa32f780`. The Git
hash-object receipt above is explicitly limited to object identity; the
native-path comparison below is the separate membership oracle.

### Immutable dependent C1/C2 witnesses

[PR #74](https://github.com/leynos/jobsworth/pull/74) published
`260e6c8e61bcdee081acc26c2926ca48cab24569` directly against this cache's
`e712f4bdbfbdeac946b6677f1daa65ab00e7c17a`. These are implemented and tested
witnesses rather than an open design proposal. The owner reports 30 focused and
405 full cases passing, all Make gates, line coverage 4162/4317 (96.41%) and
exact hosted CI green. Branch instrumentation remains unverified. Context pack
`pk_ow3rajey`, revision 20, and leased
`e2e-draft/structured-receipts/manifest.json` retain the source/log identities.

- [Both branch timings](https://github.com/leynos/jobsworth/blob/260e6c8e61bcdee081acc26c2926ca48cab24569/tests/test_policy_interactions.py#L51-L83)
  exercise movement between requests and during acquisition through
  `acquire_authority`. The
  [during-read source wrapper](https://github.com/leynos/jobsworth/blob/260e6c8e61bcdee081acc26c2926ca48cab24569/tests/test_policy_interaction_support.py#L234-L264)
  moves the branch to B before reading A's immutable objects.
- [Active-grant revocation](https://github.com/leynos/jobsworth/blob/260e6c8e61bcdee081acc26c2926ca48cab24569/tests/test_policy_interactions.py#L90-L99)
  removes FIRST while retaining SECOND at B; the explicit pin at A retains
  both. These disposable fixtures create no consumer or production grant.
- [Warm live outage](https://github.com/leynos/jobsworth/blob/260e6c8e61bcdee081acc26c2926ca48cab24569/tests/test_policy_interactions.py#L103-L126)
  returns incomplete with no snapshot/commit while the explicit cached pin is
  complete. The
  [object outage](https://github.com/leynos/jobsworth/blob/260e6c8e61bcdee081acc26c2926ca48cab24569/tests/test_policy_interactions.py#L178-L198)
  retains the resolved commit and index ordinal 0, without a usable snapshot.
- [Malformed new ledger](https://github.com/leynos/jobsworth/blob/260e6c8e61bcdee081acc26c2926ca48cab24569/tests/test_policy_evidence_failures.py#L121-L136)
  retains the new commit and document ordinal 1 despite a warm older cache.

These receipts establish the local mode-level C1/C2 cases at the exact
specified descendant. They do not imply remote transport, scanner coverage,
consumer migration or whole-roadmap completion.

### Sanitized C4 write/flush receipt

Both disposable cases used an existing valid cached generation and an updated
proof whose encoded bytes would differ. An in-memory `fdopen` proxy wrapped a
real staging stream, injected `OSError` at the named operation, and delegated
normal context-manager exit to the real stream. The exact postconditions were:

```python
cache_files.os.fdopen = wrapped_fdopen
try:
    try:
        cache.store("authority", "index.toml", updated)
    except OSError as error:
        assert error.errno == errno.EIO
        assert error.strerror == f"injected-{site}"
    else:
        raise AssertionError(f"{site} injection did not fail")
finally:
    cache_files.os.fdopen = original_fdopen
assert entry.read_bytes() == old_bytes, "Original bytes changed"
assert list(cache.root.iterdir()) == [entry], "Staging file survived"
assert captured["stream"].closed, "Underlying file remains open"
try:
    os.fstat(captured["fd"])
except OSError as error:
    assert error.errno == errno.EBADF
else:
    raise AssertionError("Staging descriptor remains valid")
```

| Injected operation | Injected error observed | Previous bytes identical | Only original entry remains | Real stream closed | Descriptor check |
| ------------------ | ----------------------- | ------------------------ | --------------------------- | ------------------ | ---------------- |
| `write`            | yes                     | yes                      | yes                         | `True`             | `EBADF`          |
| `flush`            | yes                     | yes                      | yes                         | `True`             | `EBADF`          |

For each operation, the harness created a fresh temporary directory, stored
`Source().proof` unpatched and retained the sole entry and its bytes. The
updated proof kept the same commit and required policy objects plus one
additional correctly hashed blob. The `fdopen` wrapper affected `wb` mode only,
retained the real stream/descriptor and delegated normal entry/exit. Its
selected method raised `OSError(errno.EIO, f"injected-{site}")`. The original
wrapper was restored in `finally`. The two errno/string checks above express
the original executed conjunction without strengthening its condition.

The source diff digest before and after the disposable run matched
`fcdf24e7dd88abcc5c33f139b1d350766c56e45617fd1415bcca4ff8ba9545e4`. The receipt
deliberately claims these observed postconditions, not every possible
filesystem failure. Complementary
[committed failure cases](https://github.com/leynos/jobsworth/blob/e712f4bdbfbdeac946b6677f1daa65ab00e7c17a/tests/test_cache_rejections.py#L293)
cover staging creation, file sync and replacement; the
[post-replacement interruption case](https://github.com/leynos/jobsworth/blob/e712f4bdbfbdeac946b6677f1daa65ab00e7c17a/tests/test_cache_rejections.py#L233)
proves the fully published generation remains readable and interruption is
preserved. Raw bounded logs are retained in leased `cache-qualified-repair`;
this sanitized table makes the essential receipt available in the repository.

## Native Git commit-to-path witness

This disposable witness used the installed wheel at source candidate
`e712f4bdbfbdeac946b6677f1daa65ab00e7c17a`, Git 2.52.0 and CPython 3.14.7.
Assertions were enabled (`sys.flags.optimize == 0`). It compared owned
`GitProof.read_blob` with native `git cat-file blob COMMIT:PATH` and
`git rev-parse --verify COMMIT:PATH`, not merely two object-hash commands. The
fixture contains inert bytes rather than policy grants. No remote, scanner or
production policy was used. Source/test manifest remained
`f07b4d41102d4f242c973d69dd9659415b61156d5451a015f4d9b9bbfa32f780`.

Fixture author and committer are `Fixture <fixture@example.invalid>`. Commit A
uses `2026-01-01T00:00:00Z`; B uses `2026-01-02T00:00:00Z`. Paths and payloads
are `one/same.toml` = `first tree\n`, `two/same.toml` = `second tree\n`, and
`nested/deep.toml` = `deep tree\n`. B changes only the last payload to
`changed deep tree\n`. The replacement negative uses `replacement\n`.

### Native path results

- sha1: A `30831b8de6b486d719e8e7545e67b8a073467222`; B
  `939cd80bf786d3bfae404f902a72b72187ebc181`.
- sha256: A `9ca7d1272fd3ce3652d8f682c0369922ed443f2a1d5078b5d0fa44afbd47978c`;
  B `cc3c75d6da32cd1fc89a3177f748a5c90313d4f0f63a8f0fd6d790d687412bef`.

| Git format | Canonical path at A | Native blob ID                                                     | Content SHA-256                                                    | Native/proof/fixture equality |
| ---------- | ------------------- | ------------------------------------------------------------------ | ------------------------------------------------------------------ | ----------------------------- |
| sha1       | `one/same.toml`     | `7cbe69fca1b9cecc0985ad25e66388b61ce4073b`                         | `d49250bf0384451f09fad670d8303801fcaf6b32b3d55ba4c546f339b457d500` | match                         |
| sha1       | `two/same.toml`     | `25368ecec1428f7e7098a0ec0f3926a83c1c62af`                         | `eb411a29d40f4470e33a580b47b95c7c9b0335aa9cfd748e7b080933d3847d27` | match                         |
| sha1       | `nested/deep.toml`  | `94be0898f1070e35f519d98477abd12d6fd0cd4b`                         | `4ee74f6fb256e6987d46b742e44496d1ae4c767432e43158b048a8b0a1dcb22d` | match                         |
| sha256     | `one/same.toml`     | `369f1aadcdd1328b37eb69a2b085546c2759e22dacb69e41d50c55e9c1d58a4d` | `d49250bf0384451f09fad670d8303801fcaf6b32b3d55ba4c546f339b457d500` | match                         |
| sha256     | `two/same.toml`     | `f025f9adcf50a6da0c37f53bdeb80862ea7c73e0b7e55ad13c9363cd44caa9fc` | `eb411a29d40f4470e33a580b47b95c7c9b0335aa9cfd748e7b080933d3847d27` | match                         |
| sha256     | `nested/deep.toml`  | `ab430781c65d325ccb9b4c663de4062dee2ead88c8c8d66f5142aa92047053ef` | `4ee74f6fb256e6987d46b742e44496d1ae4c767432e43158b048a8b0a1dcb22d` | match                         |

For both formats, the same basename in different directories has different blob
IDs and bytes. Native Git and the proof reject `missing.toml`; the proof
diagnostic is `missing-path`. Removing the required original blob and inserting
a replacement with its recomputed native blob ID, while retaining A and its
tree, yields `missing-object`. Native A:path remains the original bytes. After
B, proof B matches native B:path, proof A still matches native A:path, and
requesting B through proof A yields `pin-mismatch`. These checks passed for
both formats. No symlink/submodule claim is made by this fixture.

### Native path reproduction

Install the qualified wheel in a fresh Python 3.14 environment. Run this code
from outside the checkout with that environment's Python and no source-tree
`PYTHONPATH`. Every Git call uses argv, a 15-second deadline and captured
output. The fixture disables hooks/signing only in its disposable repositories
and sets fixed fixture identities/dates. It does not change global Git
settings. The full result JSON is retained as
`cache-native-path-membership-final.json`. The earlier setup-recipe failure is
preserved separately and is not acceptance evidence. Formatting this driver
preserved its complete Python AST.

```python
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

for key in list(os.environ):
    if key.startswith("GIT_CONFIG_") or key in {
        "GH_TOKEN",
        "GITHUB_TOKEN",
        "BASH_ENV",
        "GIT_SSH",
        "GIT_SSH_COMMAND",
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
    }:
        os.environ.pop(key)
lody = str(Path.home() / ".lody")
os.environ["PATH"] = os.pathsep.join(
    part
    for part in os.environ.get("PATH", "").split(os.pathsep)
    if part != lody and not part.startswith(lody + os.sep)
)
os.environ["GIT_SSH_COMMAND"] = "/usr/bin/ssh"
os.environ.update(
    GIT_AUTHOR_NAME="Fixture",
    GIT_AUTHOR_EMAIL="fixture@example.invalid",
    GIT_COMMITTER_NAME="Fixture",
    GIT_COMMITTER_EMAIL="fixture@example.invalid",
    GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
    GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
)

import jobsworth
from jobsworth.git_authority import LocalGitAuthority
from jobsworth.policy_cache import GitProof, ProofError, collect_proof

assert "site-packages" in Path(jobsworth.__file__).parts
FIXTURES = {
    "one/same.toml": b"first tree\n",
    "two/same.toml": b"second tree\n",
    "nested/deep.toml": b"deep tree\n",
}


def git(repo, *args, data=None, check=True):
    argv = [
        "/usr/bin/git",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "commit.gpgSign=false",
        "-c",
        "core.autocrlf=false",
        "-C",
        str(repo),
        *args,
    ]
    return subprocess.run(
        argv, input=data, capture_output=True, timeout=15, check=check
    )


results = []
for algorithm in ("sha1", "sha256"):
    with tempfile.TemporaryDirectory(prefix="jobsworth-membership-") as directory:
        repo = Path(directory)
        git(repo, "init", "-q", "-b", "main", "--object-format=" + algorithm)
        for path, data in FIXTURES.items():
            target = repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        git(repo, "add", "--", ".")
        git(repo, "commit", "-qm", "Fixture A")
        commit_a = git(repo, "rev-parse", "--verify", "HEAD").stdout.decode().strip()
        proof_a = collect_proof(
            LocalGitAuthority(repo / ".git"), commit_a, tuple(FIXTURES)
        )
        rows = []
        for path, expected in FIXTURES.items():
            native = git(repo, "cat-file", "blob", commit_a + ":" + path).stdout
            actual = proof_a.read_blob(commit_a, path, 1048576)
            assert actual == native == expected
            oid = (
                git(repo, "rev-parse", "--verify", commit_a + ":" + path)
                .stdout.decode()
                .strip()
            )
            rows.append({
                "path": path,
                "blob": oid,
                "sha256": hashlib.sha256(actual).hexdigest(),
                "outcome": "native=proof=fixture",
            })
        assert (
            rows[0]["blob"] != rows[1]["blob"]
            and rows[0]["sha256"] != rows[1]["sha256"]
        )
        assert (
            git(
                repo, "cat-file", "blob", commit_a + ":missing.toml", check=False
            ).returncode
            != 0
        )
        try:
            proof_a.read_blob(commit_a, "missing.toml", 1048576)
        except ProofError as error:
            missing = str(error)
        else:
            raise AssertionError("missing path admitted")
        replacement = b"replacement\n"
        replacement_oid = (
            git(repo, "hash-object", "-t", "blob", "--stdin", data=replacement)
            .stdout.decode()
            .strip()
        )
        changed_objects = dict(proof_a.objects)
        del changed_objects[rows[0]["blob"]]
        changed_objects[replacement_oid] = ("blob", replacement)
        changed_proof = GitProof(commit_a, changed_objects)
        try:
            changed_proof.read_blob(commit_a, rows[0]["path"], 1048576)
        except ProofError as error:
            replacement_rejection = str(error)
        else:
            raise AssertionError("replacement inherited old tree membership")
        assert (
            git(repo, "cat-file", "blob", commit_a + ":" + rows[0]["path"]).stdout
            == FIXTURES[rows[0]["path"]]
        )
        changed_path = "nested/deep.toml"
        updated = b"changed deep tree\n"
        (repo / changed_path).write_bytes(updated)
        os.environ.update(
            GIT_AUTHOR_DATE="2026-01-02T00:00:00Z",
            GIT_COMMITTER_DATE="2026-01-02T00:00:00Z",
        )
        git(repo, "add", "--", changed_path)
        git(repo, "commit", "-qm", "Fixture B")
        commit_b = git(repo, "rev-parse", "--verify", "HEAD").stdout.decode().strip()
        proof_b = collect_proof(
            LocalGitAuthority(repo / ".git"), commit_b, tuple(FIXTURES)
        )
        assert (
            proof_b.read_blob(commit_b, changed_path, 1048576)
            == git(repo, "cat-file", "blob", commit_b + ":" + changed_path).stdout
            == updated
        )
        assert (
            proof_a.read_blob(commit_a, changed_path, 1048576)
            == git(repo, "cat-file", "blob", commit_a + ":" + changed_path).stdout
            == FIXTURES[changed_path]
        )
        try:
            proof_a.read_blob(commit_b, changed_path, 1048576)
        except ProofError as error:
            pin_rejection = str(error)
        else:
            raise AssertionError("A proof accepted B pin")
        results.append({
            "format": algorithm,
            "A": commit_a,
            "B": commit_b,
            "paths": rows,
            "missing": missing,
            "replacement": replacement_rejection,
            "wrong_pin": pin_rejection,
            "old_A_retained": True,
            "new_B_matches": True,
        })
        os.environ.update(
            GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
            GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
        )
print(
    json.dumps(
        {
            "git": subprocess
            .run(
                ["/usr/bin/git", "--version"],
                capture_output=True,
                timeout=15,
                check=True,
            )
            .stdout.decode()
            .strip(),
            "fixture_payloads": {
                path: data.decode() for path, data in FIXTURES.items()
            },
            "results": results,
        },
        indent=2,
    )
)
```

## Separate C2 draft-removal witness (assessment 8191299370)

The approved nonempty synthetic draft-ledger condition is retained,
independently of PR #74's active-grant witness. No plan waiver or active-grant
substitution is used. A separate public `acquire_authority` run used an actual
local Git repository and a sibling private cache in the renewed leased scratch
area. The original rationale-change regression remains unchanged.

At A, the ledger contains exactly `DRAFT_REVOKE` and `DRAFT_RETAIN`, both
`state = "draft"`. At B, only `DRAFT_REVOKE` is removed; the retained draft
keeps B's ledger nonempty too. Every selection parses the original validated
ledger bytes and asserts that its record list is nonempty and all records
remain draft. No record is activated, no consumer grant is invented and no live
policy changes. The authority identity is the inert
`github.com/example/draft-policy` fixture.

The run uses the installed qualified wheel's unchanged package bytes at source
candidate `345b44c1d5005a79c4071d947eb1df360887970b`. Assertions are enabled.
Every Git call is argv-based with a 15-second deadline. Git fixture identities
and UTC dates are fixed. Cache bytes stay outside the Git tree. Pinned replay
deliberately uses an absent source path after B, proving that its retained A is
explicit cached pin behaviour rather than an accidental live lookup. All three
statuses are `complete`, diagnostics are absent, and snapshot commit fields
match the recorded commits.

| Public selection                      | Snapshot/selected commit                   | Original validated draft IDs   | Revocation unchecked | Raw ledger SHA-256                                                 |
| ------------------------------------- | ------------------------------------------ | ------------------------------ | -------------------- | ------------------------------------------------------------------ |
| live A before removal                 | `f1e1def332b83faa16333aca341cc947870bec01` | `DRAFT_RETAIN`, `DRAFT_REVOKE` | `False`              | `eb601b9581e437c97a3b6557ea667bc6ca1a5626cbf503189c62149c8cee9cba` |
| live B after removal                  | `2942d2b108904a0503e0a4f2e8dacf6679a70b6b` | `DRAFT_RETAIN`                 | `False`              | `ba52d5d6bdded550ba4f7c706a3a3b534ccd95a5daee75269e58df253e85187d` |
| pinned A after removal, source absent | `f1e1def332b83faa16333aca341cc947870bec01` | `DRAFT_RETAIN`, `DRAFT_REVOKE` | `True`               | `eb601b9581e437c97a3b6557ea667bc6ca1a5626cbf503189c62149c8cee9cba` |

Live B's bytes equal native `git cat-file blob B:ledger.toml`, contain only the
retained ID and differ from A. Pinned A's entire snapshot equals the earlier
live A snapshot, retains both IDs and exactly the same raw ledger bytes, and
reports `revocation_unchecked = True`. This is the specified draft-record
removal/revocation witness; it does not claim that a draft ever authorized a
finding. The independent active-grant effect remains covered by PR #74.

The first fixture attempt inherited a setgid directory bit from the shared
scratch parent. The product correctly returned `unsafe-cache-directory`. The
private fixture root was then explicitly configured with mode 0700 before
creating children. No product permission check was altered or suppressed. The
failed setup receipt is preserved separately. The successful raw receipt is
leased `cache-draft-revocation.json`, with the exact driver below retained as
`cache-draft-revocation.py`. Its fixture Git store and both raw cache
generations remain in the same leased area. Runtime/test source hashes still
match `f07b4d41102d4f242c973d69dd9659415b61156d5451a015f4d9b9bbfa32f780`.

To reproduce, use the qualified installed-wheel Python and pass a private
leased scratch directory as the sole argument. Formatting the driver preserved
its complete Python AST. This is separate witness evidence, not an added unit
test or a change to the 1750-line source allowance.

```python
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

for key in list(os.environ):
    if key.startswith("GIT_CONFIG_") or key in {
        "GH_TOKEN",
        "GITHUB_TOKEN",
        "BASH_ENV",
        "GIT_SSH",
        "GIT_SSH_COMMAND",
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
    }:
        os.environ.pop(key)
lody = str(Path.home() / ".lody")
os.environ["PATH"] = os.pathsep.join(
    part
    for part in os.environ.get("PATH", "").split(os.pathsep)
    if part != lody and not part.startswith(lody + os.sep)
)
os.environ["GIT_SSH_COMMAND"] = "/usr/bin/ssh"
os.environ.update(
    GIT_AUTHOR_NAME="Fixture",
    GIT_AUTHOR_EMAIL="fixture@example.invalid",
    GIT_COMMITTER_NAME="Fixture",
    GIT_COMMITTER_EMAIL="fixture@example.invalid",
    GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
    GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
)

from jobsworth.authority_modes import AuthorityRequest, acquire_authority
from jobsworth.cache_files import ProofCache
from jobsworth.git_authority import LocalGitAuthority

if sys.flags.optimize:
    raise SystemExit("assertions must be enabled")
lease = Path(sys.argv[1]).resolve()
work = Path(tempfile.mkdtemp(prefix="draft-revocation-", dir=lease))
work.chmod(0o700)
repo = work / "authority"
repo.mkdir()


def git(*args):
    argv = [
        "/usr/bin/git",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "commit.gpgSign=false",
        "-c",
        "core.autocrlf=false",
        "-C",
        str(repo),
        *args,
    ]
    return subprocess.run(argv, capture_output=True, timeout=15, check=True).stdout


INDEX = b"""schema_version = 1
namespace = "central"
exception_files = ["ledger.toml"]
[groups]
[guardrails]
allow_local_exceptions = false
max_exception_days = 7
max_local_exception_days = 7
"""
HEADER = """schema_version = 1
document_type = "central-exceptions"
namespace = "central"
"""


def draft(identifier):
    return f'''[[exceptions]]
id = "{identifier}"
state = "draft"
category = "misconfiguration"
owner = "team:fixture"
reviewed_by = "team:fixture"
issue = "https://example.invalid/fixture"
rationale = "Synthetic draft removal witness"
removal_criteria = "Never activated; remove after witness"
created_at = "2026-01-01T00:00:00Z"
reviewed_at = "2026-01-01T00:00:00Z"
expires_at = "2026-01-02T00:00:00Z"
[exceptions.scope]
kind = "global"
[exceptions.match]
identifier = "checkov:CKV_GHA_2"
[exceptions.match.subject]
type = "file"
path = "ci.yml"
content_digest = "sha256:{"0" * 64}"
'''


def record_ids(selection):
    assert selection.status == "complete" and selection.snapshot is not None
    document = next(
        item for item in selection.snapshot.documents if item.path == "ledger.toml"
    )
    records = tomllib.loads(document.content.decode())["exceptions"]
    assert records and all(item["state"] == "draft" for item in records)
    return sorted(item["id"] for item in records), document.content


ledger_a = (HEADER + draft("DRAFT_REVOKE") + draft("DRAFT_RETAIN")).encode()
ledger_b = (HEADER + draft("DRAFT_RETAIN")).encode()
git("init", "-q", "-b", "main", "--object-format=sha1")
(repo / "index.toml").write_bytes(INDEX)
(repo / "ledger.toml").write_bytes(ledger_a)
git("add", "--", "index.toml", "ledger.toml")
git("commit", "-qm", "Draft fixture A")
commit_a = git("rev-parse", "--verify", "HEAD").decode().strip()
authority = "github.com/example/draft-policy"
cache = ProofCache(work / "cache")
source = LocalGitAuthority(repo / ".git")
request = AuthorityRequest("live", authority, "main", "index.toml")
live_a = acquire_authority(request, source, cache)
ids_a, bytes_a = record_ids(live_a)
assert ids_a == ["DRAFT_RETAIN", "DRAFT_REVOKE"]
assert live_a.commit == live_a.snapshot.commit == commit_a
assert bytes_a == ledger_a == git("cat-file", "blob", commit_a + ":ledger.toml")
assert not live_a.revocation_unchecked and live_a.diagnostic is None
(repo / "ledger.toml").write_bytes(ledger_b)
os.environ.update(
    GIT_AUTHOR_DATE="2026-01-02T00:00:00Z", GIT_COMMITTER_DATE="2026-01-02T00:00:00Z"
)
git("add", "--", "ledger.toml")
git("commit", "-qm", "Remove only the synthetic draft")
commit_b = git("rev-parse", "--verify", "HEAD").decode().strip()
assert commit_a != commit_b
live_b = acquire_authority(request, source, cache)
ids_b, bytes_b = record_ids(live_b)
assert ids_b == ["DRAFT_RETAIN"]
assert live_b.commit == live_b.snapshot.commit == commit_b
assert bytes_b == ledger_b == git("cat-file", "blob", commit_b + ":ledger.toml")
assert bytes_b != bytes_a and not live_b.revocation_unchecked
pinned = acquire_authority(
    AuthorityRequest("pinned", authority, commit_a, "index.toml"),
    LocalGitAuthority(work / "absent-source"),
    cache,
)
ids_pin, bytes_pin = record_ids(pinned)
assert pinned.commit == pinned.snapshot.commit == commit_a
assert ids_pin == ids_a and bytes_pin == bytes_a
assert pinned.revocation_unchecked and pinned.diagnostic is None
assert pinned.snapshot == live_a.snapshot
rows = [
    {
        "selection": "live A before removal",
        "mode": live_a.mode,
        "commit": live_a.commit,
        "ids": ids_a,
        "revocation_unchecked": live_a.revocation_unchecked,
        "ledger_sha256": hashlib.sha256(bytes_a).hexdigest(),
    },
    {
        "selection": "live B after removal",
        "mode": live_b.mode,
        "commit": live_b.commit,
        "ids": ids_b,
        "revocation_unchecked": live_b.revocation_unchecked,
        "ledger_sha256": hashlib.sha256(bytes_b).hexdigest(),
    },
    {
        "selection": "pinned A after removal, source absent",
        "mode": pinned.mode,
        "commit": pinned.commit,
        "ids": ids_pin,
        "revocation_unchecked": pinned.revocation_unchecked,
        "ledger_sha256": hashlib.sha256(bytes_pin).hexdigest(),
    },
]
print(
    json.dumps(
        {
            "candidate": "345b44c1d5005a79c4071d947eb1df360887970b",
            "status": "PASS",
            "nonempty_draft_only_at_A_and_B": True,
            "removed_id": "DRAFT_REVOKE",
            "retained_id": "DRAFT_RETAIN",
            "A": commit_a,
            "B": commit_b,
            "selections": rows,
            "fixture_directory": work.name,
            "live_policy_changes": False,
            "source_files_modified": False,
        },
        indent=2,
    )
)
```

## Normal-merge integration with the qualified composition predecessor

The owner authorized ordinary merging of published PR #72 head
`6200642eac58c5321a60f16e62f72f8e7a5074a0`, preserving both histories. The
cache side is gated checkpoint `984493e8bdd6df339eb0aeb9ef4019745ea181b9`,
which includes the separate C2 draft-removal receipt above. Recovery ref
`refs/recovery/cache-5037-before-72-normal-merge` and verified leased bundle
`cache-before-72-normal-merge-984493e.bundle` retain that exact state.

Only the developer guide conflicted. Keep the incoming frozen AuthorityIndex
projection explanation and the complete cache section; replace the obsolete
raw-dictionary codec paragraph. Both user-guide and design changes merge
without conflict. No cache source/test edits are made to resolve integration.
The immediate predecessor for new task accounting is now PR #72's published
head, while the older 5c663b5 receipts describe their actual former base.

Requalify the actual merged working tree through sequential Make gates, raw
DF12 and complete CodeScene delta. Use six pytest workers and a fresh private
0700 tmpfs base directory for test data; retain the existing Hypothesis
deadlines and all tests. Build outputs remain outside tmpfs. Replay the C2
public-API fixture against the integrated source and qualify a newly built
installed wheel before publishing the merge. No prior dependency qualification
is substituted for these integrated results. Final merge identity, counts and
receipts follow after verification.

### Actual integrated qualification receipts

The normal-merge working tree passes all sequential Make gates after one
Markdown table-format repair. `make test` passes 419 tests with six workers and
private mode-0700 tmpfs test data. Lint retains the full raw DF12 invocation
covering all merged modules and runs duplication checks. Audit reports no known
vulnerabilities. Strict staged CodeScene delta from predecessor
`6200642eac58c5321a60f16e62f72f8e7a5074a0` reports no warnings; all nine cache
task Python files score 10.00. The cache's nine-file source/test manifest
remains unchanged. The task delta against the new predecessor is exactly 1750
code lines, 93 counted documentation lines, zero configuration lines and 12
non-plan files. ExecPlans remain excluded.

The exact default-scope coverage run on private tmpfs passes 419 tests and
measures 3991/4130 executable lines (96.63%), above the unchanged 96.04% floor.
No test, scope or deadline is weakened. Branch instrumentation remains
unverified despite its reported 94.03%, because the pytest hook warning
persists. An earlier coverage command misread a pointer file and used disk;
that receipt is auxiliary only, and the required tmpfs run was repeated with
the literal directory path. Qualifying receipts are
`/tmp/jobsworth-cache-coverage-integrated-tmpfs.out` and
`/tmp/jobsworth-cache-coverage-integrated-tmpfs.xml`.

The separate C2 draft-removal driver passes again against the actual merged
source. It is also replayed through a newly built installed wheel, not an old
prototype. Live A contains both drafts; live B contains only DRAFT_RETAIN;
offline pinned A preserves both exact records/bytes and reports unchecked
revocation. The native policy commits and raw digests match the earlier
reproducible receipt, confirming the fixture itself is unchanged.

An initially supplied artefact receipt reused the old wheel and resolved
packaging 26.4 outside the lock. Direct ZIP inspection rejected it: the new
typed modules were missing and authority source bytes differed. That receipt is
not credited. A real `make build-release` then built the integrated tree with
disk-backed build output. Runtime requirements were exported from `uv.lock` with
`--locked --no-default-groups --no-emit-project`, installed with
`--require-hashes` into a fresh environment, and the actual wheel installed with
`--no-deps`. Packaging is exactly the locked 26.3, alongside Cuprum 0.2.0b2,
Cyclopts 4.25.2 and semantic-version 2.10.0. All 23 packaged Python modules are
byte-identical to the merged working tree; the new authority transaction and
policy-match modules are present.

The actual integrated wheel SHA-256 is
`67db2590f75268882da669c729899ae2d4c2f6d4a66676093b46b11200064ebb`.
Outside-checkout imports resolve to site-packages, both new typed modules
import, CLI help succeeds and the complete C2 draft-removal driver passes. The
installed-wheel C2 receipt is leased
`cache-draft-revocation-actual-wheel.json`; build/locked install logs use
`/tmp/cache-actual-integration-*.out`. Earlier wheel SHA 68683f9 is historical
and is not the integrated artefact. Package manifest SHA-256 follows:
`e1b5f768110e49485e54ae3403184a2e3d43ca6d8daadbeb6df197ea54a1c30f`.

Final normal-merge commit identity and remote readback follow local receipts.
Both original parent histories remain intact. No remote authority transport,
published release, consumer migration or full branch proof is claimed.

An independent verifier confirms the actual integrated wheel's 23 package
modules match both the merged source and installed site-packages byte for byte.
The fresh environment's locked versions match the exported requirements;
`uv pip check` reports 12 packages compatible. Receipt:
`/tmp/cache-actual-integration-independent.out`. The stale old-wheel receipt is
explicitly rejected, not silently relabelled. PR #74's active-grant integration
will replay on this newly published cache merge under the lead's sequencing;
its earlier immutable receipt retains its original e712f4b base.

## Review repair milestone M3

- [x] Record the owner's revised code allowance. Keep all other tolerances.
- [x] Challenge the design and publish the gated checkpoint.
- [x] Separate read and publication, qualify both and replay the built wheel.
- [ ] Remote live transport remains outside this local milestone.

Use the reviewed base above. Keep the existing acquisition command as an
explicitly named orchestration edge for the dependent end-to-end tests, with a
separate read-only query and publication command. A cold selection may yield
pending publication. A hit, rejection, bypass or failed source cannot. Validate
the supplied proof against the exact selected commit and index before
publication. Neither missed validation nor a failed publication can yield
usable grants. Preserve validation for direct cache clients by keeping a
verified facade over envelope storage. Inject snapshot admission into the mode
path. Keep Git proof details inside the adapter. The predecessor owns timestamp
types and local Git runner construction.

Record bounded cache outcomes and separate load, publication and source
filesystem diagnostics. Document host counter mapping without identities. Use
the three existing guides for module boundaries and remote-live limits. Stay
within twelve files. No telemetry service or runtime dependency.

Run pytest on tests/test_authority_modes.py and tests/test_cache_rejections.py
first. Prove a cold query makes zero writes, explicit publication writes once,
altered proofs cannot publish, source outage never reads stale data and
callbacks cannot expose raw filesystem paths. Exercise failed loads and writes
separately. Run the existing sequential gates, installed wheel replay, coverage
and CodeScene against the integrated base. Revert M3 alone if qualification
fails. Preserve all earlier evidence as historical receipts.

The read-only query `query_authority(request, source, cache)` returns a
selection or pending publication. Pending evidence is not a selection and
cannot authorize. The `publish_proof(pending, cache)` command validates the
same proof, commit and index without resolving again, then returns a selection.
The public `acquire_authority(request, source, cache)` orchestration command
composes these for existing callers. Retain mode, commit, revocation status,
document ordinal and static diagnostics. Full paths, authority, proofs and
envelope version are not metric labels. Cache outcomes distinguish bypass,
miss, hit, rejection, successful publication and publication failure. The
embedding application owns metrics. No callback runs inside publication.

Run `uv run --locked pytest tests/test_authority_modes.py` and expect green
after first observing failed controls. Count stores independently. Inspect the
temporary directory after injected failures and interruption. Preserve existing
concurrent old-or-new inode witnesses. Compare the public acquisition call with
the dependent 3.2.3 tests. The dependent suite requires separate integration
qualification after this milestone.

ProofCache becomes a verified facade with injected snapshot admission over
private envelope storage. The storage adapter handles file bytes, permissions,
bounds and atomic replacement only. Git proof collection remains an adapter
operation. The mode service consumes verified policy documents. Follow up
runner injection and typed timestamps on their owning predecessor branches.

### M3 results

The checkpoint is `5e965eeb0945a772cf27a7a0bbad11c999dfeed9`. The initial
focused test could not import the new interface. During implementation, two
failure injections caught the loss of the source diagnostic. Both passed after
restoring the static fallback. Dead-code analysis could not resolve temporary
adapter method calls. Direct storage functions and the injectable
`EnvelopeStorage` interface now separate opaque persistence from
`VerifiedCache` admission. The compatibility constructor `ProofCache` wires the
file functions. The cache protocol is generic over document sources. Generation
keys bind authority, index, format and commit. A cold read yields a pending
record only. Replayed membership must match before the store call.

All nine Make gates passed including 427 tests with two workers. Raw DF12 and
staged CodeScene passed after extracting repeated cold read setup and combining
related publication checks. SlipCover 1.1.0 XML measured 4,135 of 4,280 lines
(96.61%) overall. The branch hook warning remains. Code totals 2,040 net lines
and guides 124, across 24 non-plan files. No configuration changed.

The built wheel SHA-256 is
`32a97d7810761eb48d904e36f35c300813affd75e48ce62a00d93078a4e00e66`. The lock
export with required hashes installed into an isolated environment. All 23
modules matched between source, wheel and installed package. The CLI help,
dependency check and installed draft-removal replay passed. The 30 dependent
tests exported from `cb6e7451bf81f221c3c962051f18688f820de011` passed against
this source. This is a compatibility replay, not hosted qualification of a
child merge. Receipts are in the leased marathon-5037 evidence directory under
cache-m3 and in `/tmp/*-jobsworth-cache-m3-r3.out`. No remote-live claim is
made.

### M4 reassessment repairs

Following the review of `c04ceee1253fbd7d3552f98449ee16209762ba27`, the mode
query now receives document-only authority sources and an injectable
`MembershipServices` value. The default collector in the Git adapter alone
requires raw objects. An independent document-only fixture proves that the
query can use an injected collector without raw reads and that Git storage
rejects an unsupported witness without writing. The developers' guide links to
the cache labels.

Pending-proof tests changed commit bytes and separately changed the expected
snapshot. Both withheld grants and made zero stores. Generated trees with one
to six entries exercise complete framing, truncation, missing terminators and
repeated entries at both supported identifier widths. No new runtime defect is
claimed. CodeScene flagged aggregate complexity on the first pass. Extracting
the proof size and count guard cleared the staged delta.

The final candidate passed all nine Make gates with 431 tests. SlipCover XML
records 4,199 of 4,347 lines overall (96.60%). Branch instrumentation remains
unverified. Total change against the composition parent is 2,153 net code lines
and 129 guide lines in 12 non-plan files. No configuration changed. The wheel
SHA-256 is `b3adc0680f22d5931505992fdf399034392a98a6d462c0699eb80910a02d1931`.
The hash-locked installation matched all 23 modules, passed the dependency
check and CLI help, and replayed the draft-removal case. All 30 additional
tests from `b3b72c43c5b6b54a62912d0decd8fe5317706a9e` passed against this
source. The leased evidence subdirectory is `cache-m4`. Remote transport is
still unqualified.

### M5 composition defaults follow-up

After reassessment of `4ab282675413101f6aaf9d6311c13e7a526b41a1`, the
application wiring selects concrete services and translates filesystem errors
at adapter calls. The mode service no longer imports the concrete collector or
TOML decoder, or catches operating system exceptions. Existing callers can
still supply an admission callable. The public command also accepts the same
service pair as the query. A document-only invocation failed with TypeError
before this change. The injected collector now publishes one verified envelope
with no raw reads from the supplied source.

All nine Make gates and staged CodeScene passed with 431 tests. The historical
SlipCover scope excluding the virtual environment measured 4,216 of 4,364 lines
(96.61%). A separate explicit package source run included additional statements
and measured 1,570 of 1,692 (92.79%). Branch coverage is unverified. Total
change against the composition parent is 2,202 net code lines, 132 guide lines
and 12 non-plan files.

Wheel SHA-256
`a24153fd8ef7cf4a443727e1f604eaa5b3b8109e3c230b27b9c33cd13b6a9d32` matched all
23 modules in source and the isolated hash-locked installation. Help, package
consistency, installed draft removal and 30 dependent tests from
`9aa455ab465bbfcdacb3f20c608754878040e49a` passed. The leased evidence
subdirectory is `cache-m5`. Remote live transport remains unqualified.

### M6 application boundary and envelope ownership

The M5 candidate used all 12 non-plan files. Under the owner's standing
direction, double that ceiling to 24 for the reviewed module boundaries, module
descriptions and roadmap correction. The original M6 code limit was 2,350.
Reuse the existing admission and collection ports, proof verifier, envelope
storage, standard library context managers and negative fixtures. Move the
encoder intact beside the decoder and use one version for keys and envelopes.
Avoid parallel codecs, alternate stores, additional formats or new services.
Keep file fault injection local to an adapter instance. Recheck the public
application call against the downstream interaction suite and installed wheel.
Remote transport remains outside this repair.

Ruff formatting took the candidate to 2,352 net code lines. Apply the same
standing doubling rule to 4,700 lines before further changes. Restrict new work
to import isolation, fault propagation, verification and repair of the existing
API. Reuse the same service factory and file operations for tests, with no
copied fixtures, new dependencies or parallel admission logic.

### M6 qualification receipt

The candidate tree before this receipt was
`52ca9cc31b06a877353281f3b129d2e586e1a75b`. All nine Make gates and staged
CodeScene passed. The automatic 24-worker test run exceeded the existing 200 ms
documentation refresh deadline. Two workers with private memory-backed test
inputs passed 432 cases without changing that deadline. The separate SlipCover
XML run passed 432 cases and measured 4,293 of 4,452 lines (96.43%) including
tests. Branch coverage remains unverified.

Tests now import the byte-only cache directly. A standard mock replaces a
duplicate rejection helper and checks a single call, with an explicit assertion
that failed admission cannot leave publication pending. The total against the
composition parent is 2,394 net code lines, 142 guide lines and 18 non-plan
files. No configuration or dependency changes were needed.

Wheel SHA-256
`cf2ad4a5e986ed55a350cd0dae2e0f2c3b76355a4397deae103229d9b321832c` matched all
25 modules across the source tree, archive and offline hash-locked
installation. Package consistency, help and installed draft revocation replay
passed. The downstream fixture initially lacked its test package import root.
After adding that root, all 30 interaction tests from `f035f50` passed. The six
test modules and feature file matched that commit byte for byte. The leased
evidence directory is `cache-m6`. No remote live claim follows.

## M7. Descriptor ownership during stream construction

The
[M6 review](https://github.com/leynos/jobsworth/pull/73#issuecomment-8207873714)
identified the interval between opening a file and wrapping its descriptor. If
stream construction fails there, cleanup must still release the descriptor
once. Keep one owner throughout. The stream borrows the descriptor with
`closefd=False`. A single `finally` closes the descriptor after the stream
context exits, even if construction raises. This avoids retrying a close on a
descriptor number that another thread may already have reused. A failed write
must also leave only the previous generation and preserve its bytes.

Reuse the per-cache operations seam to inject a failure at both wrappers.
Before the fix, both descriptors still accepted `fstat`. After the fix, both
report `EBADF`. The tests verify non-owning construction, the retained
generation and the absence of unpublished files. No process-wide monkeypatch,
new dependency or alternate storage implementation is needed. The subsequent
module-boundary repair remains a separate change.

### M7 qualification

The duplication gate identified a shared generation witness. One table now
covers the two new stream failures and all three existing publication faults
using the same previous generation and a distinct replacement. All five focused
cases, all nine Make gates, staged CodeScene and 434 tests passed. SlipCover
1.1.0 replayed 434 tests with 4,316 of 4,475 lines covered (96.45%) including
tests. Branch coverage remains unverified.

An initial byte check correctly rejected the old M6 wheel before rebuilding.
The rebuilt wheel SHA-256 was
`98014cbc6a64b9c38e0979d48a4b241f127b3ec91740d7436610abbfe628d3d4`. All 25
installed modules matched and the local policy replay passed. After including
the fixture root on the import path, all 30 downstream interaction tests
passed. The seven fixture files matched `29829df`. The branch uses 2,438 net
code lines. Hosted verification is pending.

## M8. Separate membership adapters from mode selection

Move the Git proof implementation to `git_membership` without changing the
bounded object checks. Keep the existing object port and rejection type in
`policy_cache`. Git framing and envelope codecs raise the same port error
directly. Reuse that error instead of wrapping one identical exception in
another. Expose the cache codec's three operations directly and preserve the
single format version.

Remove the command re-export from the mode service. The command keeps its
signature at the application edge. Coordinate direct imports with the 3.2.3
owner. Prove import isolation by making wiring, raw Git, Git membership and
framing, file cache and TOML authority modules unavailable during an injected
query. Recheck installed draft revocation, every mode and the downstream
interaction suite against an exact revision. Retain the M7 receipt as the
recovery boundary. Do not change wire formats or allow remote transport.

### M8 qualification

Moving Git membership exposed a CodeScene complexity finding. Extracting the
independent replay of the completed witness preserves collection order and
avoids a second implementation. The focused cache and mode suite passed 85
cases. After the extraction all nine Make gates, staged CodeScene and 434 tests
passed. The separate SlipCover replay passed 434 tests and measured 4,328 of
4,488 lines (96.43%) including tests. Branch coverage is unverified.

The new wheel SHA-256 was
`6bb29d618c4f428fcda2593690cc5d5e89728af4590141410830460a25eee770`. The fresh
locked installation matched all 26 modules and passed draft revocation replay.
The downstream owner migrated the command imports in `b571fdf`. Its seven
archived test and feature files matched that commit and all 31 interaction
tests passed. The branch now uses 2,464 net code lines and 19 non-plan files.
Hosted assessment is pending.

## M9. Directory admission and staging cleanup

[Review 8208788686](https://github.com/leynos/jobsworth/pull/73#issuecomment-8208788686)
identified two unprotected cleanup paths. Four cases failed before repair. On
both read and write, a failing directory metadata operation left a live
descriptor. A failed unlink replaced either the initial I/O failure or an
interruption. Retain the five earlier generation controls and share their
fixture and descriptor checks in a single test module.

Own each open descriptor before fallible processing. Keep the stream a
borrower. Check the directory under ownership and distinguish absence at open
from a metadata error. Close once on normal return and once on an exceptional
path. Never retry a close or let an unlink error displace the original
exception. If removal is refused, leave the prior keyed generation intact and
report the primary failure. The private transient file can remain. Verify both
descriptors with `fstat` and compare the raised object by identity.

### M9 qualification

All nine descriptor cases passed after repair. A shared generation helper
reuses the existing policy fixtures and removes duplicate setup. The staged
CodeScene check and all nine Make gates passed, including 438 tests. SlipCover
replayed 438 tests with one assertion rewrite warning for the already loaded
plugin. It measured 4,360 of 4,521 lines (96.44%) including tests. Branch
coverage remains unverified.

The fresh installation matched all 26 modules in the wheel with SHA-256
`ab616c76554792d8c144f945ba4246cfa89b646d5ce9679d6f140bb3e675e4a8`. Draft
revocation replay and 31 archived interaction tests from `672699c` passed. The
branch uses 2,525 net code lines and 20 non-plan files against `6200642`. These
results exclude the newer predecessor `fd9fcd9` and hosted assessment.

## M10. Integrate composition and authority changes

The ordinary merge of `afdeb86` and `f82d60c` produced the predicted tree
`82fc261875625d233e1609e43083390ca4aa0332` before this receipt. The recovery
ref retains the first parent. All 16 non-document files changed on the cache
side and all 26 on the incoming side matched their respective parent blobs.
Both branches already contained identical authority module documentation.
Against the new parent this task uses 2,516 net code lines and 19 non-plan
files.

All nine Make gates, staged CodeScene, nine descriptor cases and 571 tests
passed. SlipCover replayed 571 tests and measured 4,945 of 5,124 lines (96.51%)
including tests. Branch coverage remains unverified. A fresh installation
matched all 27 modules in the wheel with SHA-256
`04d0fafe889195ba56e075c0627f27489f3f051582be075c5f545e0381defbdc`. Draft
revocation replay and 31 interaction cases using the seven archived files from
`672699c` passed. Hosted checks remain separate.

## M11. Cache envelope properties

The property assessment on `e0df119` identified missing generated codec
evidence. Preserve every named malformed example and the original 64 cache and
rejection tests. Reuse the tree builder for both Git object widths. Assume a
well-formed proof and an explicit authority, commit and index. The decoder must
reproduce the original object map and pin. Changing exactly one requested
coordinate cannot satisfy the stored tuple. Check each coordinate independently
and require the public rejection diagnostic.

Derive the encoded width from standard base64 and the documented 1 MiB object
bound. A byte above the decoded bound can share the same encoded width. Check
both cases separately. For the 16 MiB aggregate, reserve space for the actual
tree and commit bytes before filling the final distinct blob. The object IDs
keep fixed widths when its contents change. Verify the total independently. Pad
valid JSON with whitespace to exercise the exact 32 MiB storage boundary. Each
boundary must accept equality and reject one step past it. Use no altered
production limits. Only tests and this plan change.

### M11 qualification

Four early cases expected internal error codes. The public decoder normalizes
all `ValueError` instances, including `ProofError`, to `invalid-cache`. Check
that public code and the specific internal size errors separately. Retain two
resolvable commits in every generated object set so a missing object cannot
hide an unchecked commit substitution.

Tree `0899a8f87a2bb5793212df1179822b5428c06e5a` passed the 70 focused tests,
staged CodeScene, all nine Make gates and 577 tests. SlipCover replayed 577
tests and measured 5,027 of 5,207 lines (96.54%) including tests. Branch
coverage remains unverified. Only the test module and this plan changed. The
M10 wheel and downstream receipts still apply to unchanged runtime code. Against
`f82d60c` this task uses 2,629 net code lines in 20 non-plan files. Hosted
results remain separate.

## M12. Integrate the revised policy stack

The ordinary merge of `d1283fd` and `30c1bb5` matched predicted tree
`926e893246b646a50090c26a3e77d43155920227` before this receipt. The verified
bundle in leased `cache-m12` preserves both parents. All 16 non-document files
changed on the cache branch and all 12 changed on the incoming branch matched
their respective parent blobs. The user guide retains the updated policy error
diagnostics alongside cache guidance. The task still uses 2,629 net code lines
in 20 non-plan files.

Staged CodeScene, 70 focused cases, all nine Make gates and 590 tests passed.
SlipCover replayed 590 tests and measured 5,084 of 5,264 lines (96.58%)
including tests. Branch coverage remains unverified. The fresh installation
matched all 27 modules of the wheel with SHA-256
`6fc65140f777811648cd15e3341fccbcc011308ac71b6501fb6d8a6c4741eefd`. Draft
revocation replay and 31 interaction tests passed with the seven archived files
verified against `0a8d8e0`. Hosted checks remain separate.

## M13. Pin admission and injected file operations

[Review 8210653983](https://github.com/leynos/jobsworth/pull/73#issuecomment-8210653983)
identified two missing controls. A malformed pin must fail with
`full-commit-required` before any source or cache operation. A changed
full-width publication pin must fail specifically at the resolved commit check
before any store. Reuse the authority substitution witness, valid source and
counting cache. Exercise each new test against a separate omitted check,
preserving every existing rejection and successful publication.

Entry metadata must follow the same injected operation as directory metadata.
Reject an unexpected owner independently at each level. Exercise directory
creation, opens and descriptor-relative staging with the actual Linux adapter.
Keep the existing cache constructor for downstream callers while moving policy
selection out of the byte storage adapter. Preserve query and command
separation. Run focused tests before and after repair, then the full gates,
wheel replay and archived interaction suite. Recovery starts at `ac83495`.

### M13 qualification

Isolated copies of `ac83495` omitted one guard at a time. Removing the
full-commit check made both malformed pins fail the new assertion with
`pin-mismatch`. Omitting the publication guard produced
`publication-request-mismatch`. The unmodified implementation passed both
controls. Before repair the injected second metadata failure never fired, and
the two owner controls lacked an injection point. Both descriptors now close on
an entry metadata failure. Renaming a real directory during staging keeps the
generation in the original directory.

Reuse the existing `EnvelopeStorage` callbacks and `FileOperations` for the
Linux adapter in `cache_storage`. Keep `cache_files` as a compatibility import
for existing callers. The authority composition root now binds `ProofCache` to
admission. The task uses 2,777 net code lines in 21 non-plan files against
`30c1bb5`. No ceiling changed.

Tree `b5cf40122bb0b1a149b326dbf63772756a9c08db` passed staged CodeScene, 94
focused tests (88 before the change), all nine Make gates and 596 tests.
SlipCover replayed 596 tests and measured 5,161 of 5,344 lines (96.58%)
including tests. Branch coverage remains unverified. The fresh installation
matched all 28 modules of wheel SHA-256
`50fa9f1d665c180d25ee54693f7476693aedb0de97984dbb3fc1b5d46d539eff`. Draft
revocation replay and 31 interaction cases using the seven archived files from
`1daeff6` passed. Hosted checks remain separate.

## M14. Separate request validation from replay failure

On `4d4ea37` the saved testing assessment identified a real discrimination gap.
A temporary copy with only the query validation call omitted still passed all
four original invalid-request examples. The valid live request and changed
ledger belong in a separate replay test. For both live and pinned requests,
change only the authority identity or index path. Use a valid source and
counting cache. Require `invalid-authority-mode` and zero reads, resolutions,
loads and stores. Preserve distinct diagnostics for contradictory local-only
fields and malformed pins. Replay the omitted call and check the specific
failed assertions before qualifying the clean candidate. No runtime or consumer
change is intended.

### C4 replay on the current adapter

[Assessment 8211250408](https://github.com/leynos/jobsworth/pull/73#issuecomment-8211250408)
correctly distinguished the earlier module patch from the current injection
point. The M13 replay used CPython 3.14.7 and archived `jobsworth` and `tests`
from `4d4ea3701be0b979ff1db3fb3eca959026acf8b2`. The storage blob was
`07bc82bdeb826289871d6487f8b037ee19fbba5a`. The initial scratch parent
propagated its set-group-ID bit. The adapter correctly refused that directory.
Create a disposable cache with exact mode 0700 before replay.

Use `make_central_authority_proof()` and retain an additional blob containing
`b"distinct retained object"` under its Git ID for the replacement proof. Use
authority `github.com/example/policy`, index `index.toml` and the same commit.
Successfully publish and reload the distinct replacement, then restore the
original and record its inode and bytes. Inject through
`ProofCache(directory, operations=FileOperations(...))`. The `fdopen` callback
wraps a real binary stream with `closefd=False`. Write half the candidate and
raise `EIO`, or complete the write and raise `EIO` at flush. Delegate context
exit to the real stream. Repeat both cases with a denied unlink.

| Staging fault | Unlink  | Remaining entries            | Previous generation | Closed descriptors |
| ------------- | ------- | ---------------------------- | ------------------- | ------------------ |
| Partial write | Success | Original only                | Intact              | Both               |
| Flush         | Success | Original only                | Intact              | Both               |
| Partial write | EACCES  | Original and private staging | Intact              | Both               |
| Flush         | EACCES  | Original and private staging | Intact              | Both               |

All four cases preserved the original exception object, inode, bytes and
verified reload. Replacement calls were zero. There was one unlink attempt. The
stream closed and the staging and directory descriptors each closed once. Both
failed subsequent `fstat` with `EBADF`. With unlink denied the staging file had
mode 0600 and contained only the expected partial or complete bytes. The
temporary directory removed it after observation.

Repeated runs produced identical receipts. Leased `c4-4d4ea37/replay.py` has
SHA-256 `db0465a0e2a1d0c1ed814406c440e156de49c74e82b0cbcf85a86bf9ba4ad626`. Its
four-record `replay.jsonl` has SHA-256
`434a2821de2482f94026be1e2b10e647cc95d4bf40619637f0a6d673a1e5c101`.

### M14 qualification

The existing rejection module had 395 lines. Move the request cases and the
publication witness together to `tests/test_authority_requests.py`. Share the
counting source and cache from the mode suite and assert exact refusal and zero
port calls in one helper. This keeps the original malformed pins, contradictory
local request and publication substitutions. The valid live request now changes
only the ledger bytes. It reaches the source and rejects publication with
`proof-snapshot-mismatch`.

In a disposable copy remove only the call to `_validate_central_request` inside
`query_authority`. All 18 live and pinned identity and path cases now fail at
the intended assertion. Twelve malformed identities returned complete and six
malformed paths returned `invalid-acquisition` instead of the early
`invalid-authority-mode` diagnostic. The other six controls passed. Leased
`cache-m14` retains both omission logs.

Tree `e8c63a443a52741b5ab38bcb9c988490562ec990` passed the 87 focused cases,
staged CodeScene, all nine Make gates and 613 tests. SlipCover replayed 613
tests and measured 5,187 of 5,370 lines (96.59%) including tests. Branch
coverage remains unverified. Only the tests and plan changed, so the M13 wheel
and downstream receipts still apply to this runtime. Against `30c1bb5` the task
uses 2,800 net code lines in 22 non-plan files. The newer predecessor `ed35cde`
and hosted checks are outside this receipt.

## M15. Integrate typed composition admission

The verified bundle in leased `cache-m15` preserves `a2d4e17` and `4f9b26e`.
The ordinary merge conflicted only at the end of the user guide. Retain the
complete composition example immediately after the composition semantics,
followed by authority trust modes and cache outcomes. Compare the merged
non-document changes against each parent. All 18 cache-side paths and five
incoming paths matched, including removal of the earlier admission module and
the incoming typed interval preparation. This task still uses 2,800 net code
lines in 22 non-plan files.

Tree `79b11a0fd3ccb6b23697e9c8df273e0c8828ecb0` passed staged CodeScene, 78
focused tests, all nine Make gates and 615 tests. SlipCover replayed 615 tests
and measured 5,224 of 5,408 lines (96.60%) including tests. Branch coverage
remains unverified. The four C4 stream faults reproduced the M14 receipt byte
for byte on this tree. The fresh installation matched all 28 modules in wheel
SHA-256 `b43a92c07a703e04863d42a8e1c7890497198acaa8d29b24b5b0e65a888af691`.
Draft revocation replay and 31 interaction cases using the seven archived files
from `1daeff6` passed. Only this plan changed after qualification. Hosted
checks remain separate.

## M16. Integrate authority and composition checks

Preserve both parents in a verified bundle. Merge `95751d5` into `c35b4cd`. Tree
`fdc78da333afe93e2514829d75120ba6d7c21b92` matched the preview. Comparing the
code and tests changed on each side with the corresponding parent showed no
differences. Qualify the combined tree and replay the interaction files from
`ab52251`. Recheck publication failures and installed revocation behaviour
against the previous observations. Retain the live transport limitation.

The users' guide now names the application function that returns cache
outcomes. The existing policy check invocation and stored policy are unchanged.
GitHub has no published release at this checkpoint. The scaffold version alone
cannot establish a migration source or destination. Keep the operating guidance
with the API until a release boundary exists.

Tree `3daf1079891d9c21fcb378b45dbf7c3618b09ac9` passed the sequential Make
gates, release build and staged CodeScene. Both runs passed 767 tests.
SlipCover measured 5,618 of 5,826 tracked lines with the existing rewrite
warning. All 28 modules matched the installed wheel with SHA-256
`fefe38e5ad87b60717a9fbf58ed21940ce404a1626b053b9d80a255eefaa52f6`. The four
stream-failure records matched M15 byte for byte. The installed revocation
replay matched after excluding only the candidate label and temporary
directory. The change uses 2,800 net code lines and 166 net documentation lines
across 22 non-plan files.

The archived child initially passed 29 cases and failed two. Its generic
timeout expectation missed `git-timeout`. Its mock intercepted metadata queries
but no longer intercepted object capture. Updating only those child tests in a
disposable copy to use the specific diagnostic and the typed execution port
passed all 31 against the same installation. Preserve both logs in `cache-m16`.
Task 3.2.3 must integrate that change before claiming parity.

## M17. Explain the proof decoder boundary

Assessment 8219756999 verified the M16 receipt and identified a documentation
gap. Describe how the membership verifier checks objects without trusting
storage. Its imports are internal helpers. The cache types supply the object
source and failure category. Reuse the two authority fixture descriptions from
`6cbf0ff` and document the composition witnesses. No executable statement or
policy rule changes. Hosted lint-test, act-validation and CodeScene passed for
`d7518d0`. The updated child `82081a9` passed 34 cases against that wheel.

The three requested fixture descriptions bring the count to 25 non-plan files.
Under the owner's standing instruction double the file ceiling from 24 to 48.
All three are existing support modules. Copy the two reviewed docstring changes
exactly to avoid conflicting guidance across branches. Keep the third
description beside its fixture, with no new helper, module, dependency or
configuration. The totals are 2,826 net code lines and 166 net documentation
lines relative to `95751d5`.

Tree `e7592035788397c56b878685e8ccad7110827b3d` passed the local gates, release
build and staged CodeScene. Both runs passed 767 tests. SlipCover measured
5,618 of 5,826 tracked lines with the existing rewrite warning. All 28 modules
matched the installed wheel with SHA-256
`612ec5d697b964b715550e57ab782b276d0ff78de2586a9e88f20df5a9181d5d`. The four
stream-failure records matched M16 byte for byte. The revocation replay matched
after excluding only the fixture directory and label. All 34 interaction and
property tests from `82081a9` passed on this wheel.

## M18. Observe completed acquisitions

The observability review requests outcome counts, elapsed times and safe
diagnostics. CodeGraph located one final application boundary in
`acquire_authority`. The read-only query may return pending evidence and the
store has no request mode. Counting either would double-count a cold
publication or mislabel the outcome. The design review confirmed that a
returned failure can contain arbitrary exception text. Use closed labels, a
short commit fingerprint and no raw inputs. Only the logging call may suppress
handler exceptions. Interruptions propagate.

An acquisition returning one selection must attempt one final event, after
publication if required. The observer must neither change the selection nor
call a policy port. Count only mode and cache outcome. Retain the existing Git
timing boundary and distinguish successful execution from admission of captured
bytes. Do not introduce fallback, a telemetry service or callbacks inside
publication. Check red and green cases for failure, privacy, pinned reuse, cold
publication, broken handlers and Git command timing. Requalify the wheel and
replay downstream tests. Reverting the observation changes must leave the
underlying commands and selections unchanged.

Nine cases failed before implementation. The duplication gate identified four
overlapping test families. Parameterizing the existing Git cases and sharing
the cold selection setup removed those overlaps without suppressions. Tree
`91128e745c45d60c8318ed46d29d64ee5aef7ddf` passed the sequential gates, release
build and staged CodeScene. Both runs passed 777 tests. SlipCover measured
5,734 of 5,942 tracked lines with the existing rewrite warning. The wheel
SHA-256 was `1282100ddc7113e7d829bd29df58af990fd50d642bf68321126881c05da9b2d3`.
All 28 installed modules matched. Revocation decisions and four cache failure
records remained stable. All 34 downstream cases from `82081a9` passed.

The owner selected direct retrieval by Jobsworth from a named HTTPS Git host
with enforced transfer and storage limits. The local Git store remains a
fixture for this milestone. Live transport qualification still requires
evidence that both limits apply during retrieval and before publication.

## M19. Complete the acquisition event matrix

Assessment 8220290777 requested a failed cold collection witness and consistent
counter labels. Reuse the final event table with an unavailable pinned source
and empty cache. Require one warning with the selected commit fingerprint,
`miss` and no private data. The focused case passed. The transport decision
remains separate. No runtime, packaging or policy changes are required.

Tree `0e55d0ff06dc3a0b23d05a3fc81cc48288b301c2` passed the sequential gates and
staged CodeScene. Both runs passed 778 tests. SlipCover measured 5,734 of 5,942
tracked lines with the existing rewrite warning. The release build produced a
byte-identical M18 wheel, so its installation evidence still applies.

## M20. Isolate acquisition observation

Assessment 8220634964 identifies the command clock and logger as coupled. Keep
the existing command import and logger name. Move the bounded projection into
its own adapter and the existing filesystem translation next to storage. Use
standard callables instead of a new telemetry or clock framework. The storage
descriptor table remains one unit because directory ownership crosses staging,
inspection and cleanup.

A returning acquisition must invoke its supplied observer once with the final
selection and the difference between two clock samples. The default handler is
replaced, so custom observation cannot double-count. No timing data enters the
decision. The new test failed on the old signature. All 24 focused cases then
passed. Verify the wheel and replay the installed downstream cases before
closing the milestone. Revert the adapter extraction together with its wiring
if the command or event contract changes.

Adding two command parameters would exceed the four-parameter limit. Bind the
clock, observer and admission once on an immutable `Acquisition` command. The
existing function delegates to that command. Its signature is unchanged.

Tree `18556c9d71e4ecb050ebb636ed1a5f7431cb1e75` passed the sequential gates,
release build and staged CodeScene. Both runs passed 779 tests. SlipCover
measured 5,756 of 5,965 tracked lines with the existing rewrite warning. The
wheel SHA-256 was
`fd31186d8d3a01e4415606feca0a96037479db54fd2a24c5af06763d4280b9b1`. All 29
installed modules matched. The 34 archived downstream interaction and property
tests passed on this installation. The revocation decisions and all four stream
failure records matched M18.

## M21. Integrate the landed authority and scope changes

Restack on #72 at `2d0b440`. The two fixture module descriptions in
`tests/authority_support.py` and `tests/conftest.py` already landed upstream.
Removing those two diffs and ignoring hunk offsets and blob identifiers leaves
the original patch unchanged. Exercise the combined guide checks, cache
verification and transaction tests before publication. Keep the bounded HTTPS
profile in child #109. Recover the pre-merge state at `6984277` if integration
changes the local trust contract.

Tree `96c04a37f8fd89e8ad6a1e035bdf9ba327870f25` passed the sequential Make
gates and release build. CodeScene found no issues. Both runs passed 812 tests.
SlipCover reported the existing rewrite warning and covered 5,903 of 6,113
reported tracked lines. A fresh CPython 3.14.7 installation matched all 29
modules and passed 249 cache, composition, scope and lifecycle cases. The wheel
SHA-256 was `fd31186d8d3a01e4415606feca0a96037479db54fd2a24c5af06763d4280b9b1`.

## M22. Isolate strict envelope admission

Accept the original encoded proof before inserting one extra field. Repeat the
version with its correct value so ordinary JSON decoding would silently accept
it. Insert a new field with the same value to exercise the exact field count
independently. Preserve the public `invalid-cache` diagnostic. Remove one guard
at a time in disposable copies to check that each case discriminates.

Both controls passed on the candidate. Removing the JSON pairs hook failed only
the repeated version case. Removing the exact member count failed only the
unexpected field case. Both failures were missing rejections. Neither mutation
touched the candidate checkout.
