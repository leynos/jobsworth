# Verify cached policy and explicit authority modes (3.1.2)

Status is COMPLETE for the qualified local-transport implementation and review
repairs. Remote transport and downstream integration remain unqualified. Branch
is `roadmap-3.1.2`, based on composition task 3.2.2 at
`5c663b5ac46f0684d6ce8ec531664c6e2ed75a48`. The tracked plan is
`docs/execplans/roadmap-3.1.2.md`.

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
Approved ceilings are 1,750 net code lines, 100 net configuration lines and 220
net documentation lines across 12 non-plan files. ExecPlan files are excluded.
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
accounting is 1750 net code lines, 92 net documentation lines, zero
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
object framing and membership representation, not remote transport or native
SHA-256 authority acquisition. The committed real-Git mode witness uses the
normal local repository profile.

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
They still require replay on this command/result API; their older receipts are
not current acceptance. The roadmap checkbox remains lead-owned at the stack's
acceptance boundary.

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
and disposable fault receipts therefore remain applicable. Final test repair
publication still requires its exact committed delta to be clear.
