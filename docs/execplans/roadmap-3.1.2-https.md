# Retrieve bounded Git evidence over HTTPS (3.1.2)

Status LOCALLY QUALIFIED for the loose-object HTTPS profile. Branch
`roadmap-3.1.2-https` starts at `6984277` on PR #73. This continues its
[cache plan](roadmap-3.1.2.md).

## Purpose / big picture

A protected runner must be able to resolve live policy directly at a trusted
named Git origin. This change qualifies the first HTTPS profile for origins
serving authoritative loose branches and loose Git objects. A loose object is
one compressed Git object addressed by its identifier. The origin must serve
current branch files directly, without stale replicas or redirects. No operator
should expose an entire repository metadata directory. GitHub smart HTTP
requires separate pack transfer and expansion qualification.

## Constraints

Keep ADR 0001, CPython 3.14 and the existing snapshot and membership checks.
Use a trusted named host, repository and certificate trust store. Never infer
the trusted authority from proposed source. Do not follow redirects, forward
credentials, use environment proxies or install dependencies in a consumer.
Preserve the uncached live lookup and explicit offline pin semantics. No
network access on local-only requests. Do not change production policy.

## Tolerances (exception triggers)

Allow 1,600 net code and test lines, 100 configuration lines and 140 guide
lines across 16 non-plan files. Record any doubling and the reuse decisions
that constrained growth. Escalate a new trust assumption or ADR change.

## Risks

A short pack or an advertised length cannot establish transfer or expansion
bounds. Debit every received HTTP byte, including framing, before parsing. Use
a separate expanded object budget and reject concatenated streams. A host that
serves an old branch as current violates the trust assumption. Do not consult a
secondary directory of advertised references on failure. Static addresses, TLS
peers and test keys must stay outside public evidence.

Use exactly the configured canonical host, owner and repository, TCP port 443
and repository suffix `.git`. Bind before even a warm pinned cache lookup. Test
a mismatch with zero port calls. Only an exact 200 response with a single
content length, no transfer coding and no content coding is eligible. Cap
cumulative HTTP response bytes at 32 MiB, each compressed body at 2 MiB,
expanded payloads at 1 MiB per object and 16 MiB across 512 objects. Test exact
and one-byte-over cases across requests. Use one 30-second monotonic deadline
across connections, TLS negotiation, headers and bodies. Use a trusted
pre-resolved numeric address for connection, while the named host remains
mandatory for TLS verification and HTTP routing. This keeps DNS resolution
outside the timed acquisition and avoids implicit host lookup.

## Progress

- [x] Survey source, proof, cache and selection contracts. Review the design.
- [x] EP-M1 implement bounded HTTPS response and loose object admission.
- [x] EP-M2 exercise selection, real TLS, failure and wheel replay.
- [x] EP-M3 publish receipts and record unsupported profiles.

## Surprises & discoveries

CodeGraph showed that cold admission reads documents before proof collection.
Reuse the existing proof reader to obtain each document. Keep one bounded
object map per acquisition to avoid repeated transfers during collection.

## Decision log

The owner selected direct HTTPS with transfer and storage limits. The design
review rejected recreating signed commit bytes from structured web responses.
Use the standard TLS and compression libraries and the wheel-installable `h11`
HTTP parser. Reuse the existing Git proof verifier, cache, error and mode
machinery. Keep any later smart HTTP negotiation separate from this profile.
The design review required binding the origin before pinned hits, checking
deadlines during reads and a negative test for stale live policy.

## Outcomes & retrospective

Direct loose-object HTTPS passed on loopback. Smart HTTP and public host
qualification remain open. No consumer parity or release claims follow from
these tests.

## Context and orientation

Start with `docs/contents.md`, `docs/jobsworth-design.md` section 5 and
`docs/roadmap.md` task 3.1.2. The layout guide is absent at this parent.
`jobsworth/authority_wiring.py` composes the command. The source supplies
`resolve`, `read_blob` and `read_object`. The latter retains original bytes for
`jobsworth/git_membership.py`. Only verified snapshots can be published.

## Conformance basis

Follow terms of reference G2 to G4 and the accepted scanner and policy
boundary. A transport failure is incomplete evidence. No grant repairs it.

## Verification plan

### Abstract model

State consists of a trusted authority, one selected commit, remaining HTTP
bytes, remaining expanded bytes and a map of verified objects. A new selection
has fresh budgets. A failed operation yields no usable snapshot.

### Invariants and lemmas

Admission precedes connection and cache access. Only the live lookup reads a
mutable branch. Subsequent reads use full object identifiers. A bounded read
decreases the remaining allowance by the bytes consumed. A bounded inflater may
inspect one excess byte to reject overflow. Only a complete stream with the
expected type, size and digest enters the object map. Induction over insertions
bounds retained object bytes. Replaying membership against the original commit
excludes substitution across revisions.

### Axioms (trusted, not verified here)

Trust the protected configuration, resolver, certificate roots, operating
system, standard TLS implementation and the origin's freshness contract. The
transfer ceiling covers HTTP bytes delivered by TLS. It excludes TCP and TLS
framing. Storage bounds cover retained payloads, with separate bounded parser
buffers and the existing cache envelope ceiling.

### Methods per obligation

Run focused pytest and generated boundary tests for arbitrary fragmentation,
malformed bodies, excessive response sizes, altered object bytes and truncated
or trailing compressed data. Check failure before publication and a fresh
budget per acquisition. Use real Git and TLS for independent integration.

### Formal verification decision

Use executable invariants and the existing Git membership oracle. A separate
Rust proof would not establish TLS or decompressor behaviour.

### Suggested BDD features

A live branch moves after resolution. The first selection keeps its commit, the
second observes removal, an outage refuses the warm cache, and an explicit
cached pin records delayed revocation.

## Plan of work

### EP-M1. Retrieve bounded original bytes

Add a transport adapter under `jobsworth/` and tests under `tests/`. Use fixed
origin-relative requests. Reject unsafe paths, wrong host, bad certificate,
timeout, non-success status and incomplete response framing. Decode only
canonical bounded commit, tree and blob records.

### EP-M2. Bind and replay

Call the existing command through an explicit HTTPS entry point. Compare with
local Git objects on disposable repositories. Replay on a fresh wheel.

### EP-M3. Document limits and receipts

Update the design and both guides. Record revision, module comparison, negative
controls and limitations. Keep other transports explicit.

## Milestones and plateaus

Commit this checkpoint before implementation. Publish the scoped change as a
child of #73 after the executable and documentation gates pass.

## Concrete steps

From the branch root run `uv lock`, `make fmt`, `make check-fmt`, `make lint`,
`make typecheck`, `make test`, `make audit`, `make markdownlint`,
`make spelling`, `make nixie` and `make build-release` sequentially. Run staged
CodeScene and a single-worker SlipCover replay. Capture logs outside the source
tree.

## Validation and acceptance

Require verified peer identity, bounded HTTP and expanded storage, exact object
bytes, honest failure diagnostics and unchanged cache after rejection. Record
actual TLS results separately from unit and hosted checks.

## Idempotence and recovery

Use a fresh disposable origin per replay. Never mutate the authoritative store
during recovery. Revert this branch to return to the local Git adapter.

## Artefacts and notes

Keep transcripts and digests under the leased marathon evidence directory.
Exclude private credentials, generated test keys and policy contents.

## Interfaces and dependencies

The HTTPS boundary takes a trusted origin, an authority request and the
existing snapshot cache. It returns an authority selection. The pure domain
does not import the HTTP parser.

## Revision note

Initial review incorporated the origin, freshness and cumulative budget
challenges. The owner has authorized implementation and review.

## Revision note for TLS qualification

The dependency probe in leased scratch added 155 lockfile lines for the test
certificate fixture and its transitive dependencies. Under the owner's standing
instruction double the configuration allowance from 100 to 200 lines. Use the
existing Git fixture helpers and the standard TLS server. Use `trustme` only in
development to issue disposable test certificates. This avoids writing
certificate generation code, adding a separate external command contract or
committing a key. The only new runtime package is the pure Python HTTP parser.
Verify the runtime installation independently of test tooling.

## EP-M1 and EP-M2 progress

Checkpoint `bd43cb8` preceded implementation. The object and command tests
first failed to import their respective missing adapters. The initial focused
suite then passed 71 tests. A real loopback TLS origin produced matching
snapshots for two fresh Git revisions. The branch moved between acquisitions.
An outage refused a live read, a pin replayed without network access and a
different hostname failed before any HTTP request. The behavioural conversion
first failed because a step annotation was unavailable at runtime. Both TLS
cases then passed after correcting the imports. The test substitutes only the
ephemeral listener port. No public Git provider or production policy was used.

## EP-M3. Qualification and limits

Independent review identified an unused invalid peer affecting local-only
requests. The regression failed before lazy construction and passed after. The
response parser now rejects bare line endings and requires EOF after the body,
including a one-byte probe for overflow. Five negative cases first failed, then
passed. A fresh acquisition receives an independent budget. The exact-cap test
uses two warm live selections with allowance for only one response at a time.

The first complete candidate passed 862 tests twice but staged CodeScene
reported eight complex functions and high overall transfer complexity. Share
the fixed proof rejection boundary across framing and object checks and reuse
the existing hostname validator. The final implementation uses 1,223 net code
and feature lines, 167 configuration lines and 15 non-plan files. No new
suppressions were introduced.

Tree `8f3333504a82ce05d8b34b2b625e74751f4909ad` passed the sequential Make
gates, staged CodeScene and release build. Both runs passed 862 tests.
SlipCover measured 6,429 of 6,648 tracked lines with the existing rewrite
warning. Branch coverage remains unverified. The CPython 3.14.7 wheel digest was
`cec149fb743cfdde87b5f330fa3c3668e08bc4585c55b2d2638bae6bfdfb8130`. A fresh
runtime-only installation imported the HTTPS adapter without `trustme`. A
separate installation matched all 33 modules and passed 119 tests, including
the TLS behaviour and Git cache controls. The guide example passed separately
against the installed package with a disposable origin and private cache
substituted for the documented configuration. Only the example marker and
documentation receipts followed qualification.

The test listener uses an ephemeral loopback port. No external host, smart HTTP
pack negotiation, production authentication or consumer adoption is claimed.
The general roadmap box stays open.

## PR #109 review and integration

Integrate #73 at `bba9be4`. Reuse the parent guide reader and exercise the
published example with disposable TLS and cache configuration. Generate
response partitions for valid, truncated and excessive replies with the same
peer double. Move the branch when the first object is requested and remove a
ledger reference. Compare both selections against independent local reads of
the immutable revisions and require one branch lookup per selection.

The duplication gate identified the same import sequence in both guide tests.
Double the 16 non-plan file ceiling to 32 under the standing owner instruction.
Only 17 are needed. Move the runner beside the existing marker reader and
convert both callers. Reuse the standard import machinery and existing Markdown
parser, with no second interpreter, dependency or lint exception. Only trusted
documentation tests may call this runner.

Tree `6845347923a4db44ef6f3ce5677157a11fba024e` passed the Make gates, release
build and staged CodeScene. The combined patch uses 1,342 net code and feature
lines. Both test runs passed 898 cases. SlipCover reported the existing rewrite
warning and covered 6,639 of 6,866 reported tracked lines. The rebuilt wheel
retained the EP-M3 digest. All 33 installed modules matched and 335 installed
tests passed, including generated partitions, removal during acquisition and
both published programs. The guide helper raises `ImportError` on loader
failure even when Python assertions are disabled.
