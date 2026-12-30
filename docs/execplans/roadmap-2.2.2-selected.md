# Retain a selected package decision (2.2.2)

## Goal and scope

Approved under the roadmap mandate. Base this follow-up on #100 and integrate
PR 102 at 650f6fa after the current #98 and #100 dispatcher updates. Tasks
2.1.3, 3.2.2 and 2.2.2 provide the supplied occurrence, selection and replay
contracts. Follow ADR 0001 and the design sections on policy and evidence. G1
to G4 require the operator to recover the decision made at one instant. No
scanner, audit command, consumer change, live transport, policy defaults, new
dependencies or public artefacts. Do not mark the roadmap complete.

## Design and proof sketch

Wyvern traced the two evaluators and the retained record publisher. Review
identified that a commit alone cannot identify mode or local policy. Use a
versioned fingerprint over the selected mode and commit, ordered document paths
and digests, groups, local repository and admitted local ledger values. Keep
the central commit visible in the reference. Cache hits do not change policy
identity. The caller supplies verified acquisition results and keeps the source
documents and receipt key private. The reference binds effective values, not
comments in local TOML or the truth of upstream acquisition.

Derive the receipt reference before retention and recompute it on publication.
Call the selected evaluator once with the occurrence, selection, local ledger
context and explicit instant. A withheld result returns the original trace
without reading or writing storage. For an admitted decision require an exact
policy reference in the verified receipt before writing supporting objects. The
existing publisher already binds report digest, pointer and time, and writes
the index last. Share that path and the decision projection with the original
publisher. Do not accept caller-supplied decisions or sidecars. Leave existing
unselected receipts and replay compatible. Retry identical inputs on storage
failure. Revert this feature to restore separate calls.

## Milestones

- [x] Record the design challenge and checkpoint the plan.
- [x] Integrate the current publication and selection branches. Compare the
  merged evaluator with the independently verified preview.
- [x] Implement the bridge and verify replay, refusal and provenance.
- [x] Verify a fresh wheel and document limits for the draft on #100.

Allow 650 net code and feature lines in eight files and 120 guide lines in
three files beyond the integrated parents. Exclude this plan. Reuse existing
fixtures and codecs. Escalate a change in trust assumptions.

## Validation

Test local-only, central live and historical pin, failed acquisition and
pending publication. Compare a recovered decision with direct projection. Check
rejection at exact expiry, one microsecond time drift, report mismatch, local
changes, different central documents and identical commits in different modes.
Assert zero writes on binding errors and no access on withholding. Exercise
installed historical explanation. Mutate the policy comparison in isolation and
require failure. Record any coverage limitations.

Run make fmt, check-fmt, lint, typecheck, test, audit, markdownlint, spelling,
nixie and build-release sequentially. Run staged CodeScene and SlipCover. Use
the formatting, Markdown, spelling and diagram gates for prose checkpoints.
Record actual hosted results separately.

## Review refinements

Use compact sorted JSON with explicit versioning and an independently specified
test vector. Require the reference helper to reject pending and incomplete
selections. Vary local repository, group, commit and mode one at a time.
Changing cache hit status alone must preserve the reference. Only the trusted
selected publisher establishes this binding. An opaque receipt from the legacy
interface cannot attest how it was produced. Document and test that trust
boundary without changing older records.

## Integration evidence

Merge #102 at 650f6fa over #100 at 7ef9014. The merged evaluator matched the
independently checked ad014363 preview byte for byte. Preserve both guide
sections and the predecessor's deferred cache import. Use the existing
canonical encoder, digest helper, consistency predicate and publication path.
The first test run failed on the missing selected publisher. The new legacy
test demonstrated that the unselected path could publish a contradictory
decision for a selected receipt. Reserve the prefix for new writes while
preserving historical replay. The 119 focused publication and retention cases
passed. Disabling the initial reference check caused the local and central
identity tests to fail.

## Candidate qualification

The bridge adds 449 net lines across five production and test files beyond the
integrated predecessor. Reuse the receipt read and the canonical encoder. Keep
the reference comparison pure and validate the report coordinates before
deriving the identifier so type narrowing survives. The first CodeScene report
flagged the selection check despite its successful exit. Extracting the full
commit comparison cleared the finding. Removing reference matching before this
refactor broke three cases covering local identity, authority and withdrawal.

Tree `af27ec5407c939e096ac156a7fa25de3ba85a4ac` passed the sequential Make
gates above and staged CodeScene. Both test runs passed 1,078 cases and two
snapshots. SlipCover measured 9,973 of 10,323 tracked lines including tests.
The vendored gate was absent from the report. The pytest rewrite warning
remains and branch coverage is unverified.

The fresh CPython 3.14 wheel had SHA-256
`991624c152495fba14e896448ef73848188823b7c897f496ab1429ca36c7ec83`. It passed
536 installed checks including one snapshot. A separate installed console probe
used disposable Git history with a named withdrawal. The CLI matched the direct
projection before expiry, at expiry and when replaying the first decision. Only
the exact expiry case denied acceptance. This evidence covers a local
candidate. Hosted checks and review are tracked on the PR.

## Review follow-up

Assessment 8216357017 requested historical prefix evidence. Run the actual
publisher from #100 at 7ef9014 with the synthetic widget report and the opaque
policy value `selected-v1:historical`. Preserve its six objects verbatim as
UTF-8 strings in a JSON fixture. Replaying record
`sha256:9c39629ee0c0473bb10388a31d6d7a6cf1592a4f516e4628544b3f6445c488b5`
returned the original acceptance without mutating storage. Do not regenerate
this fixture with the current publisher. New writes remain prohibited.

Only this plan differed between af27ec54 and 3d36997. The evaluator blob in
both that commit and preview ad014363 was
`54cea8fc55fe50b5db188dca8c0f5dfa6b351f6a`. Repeating the reference mutation on
an archive of 3d36997 failed the same three cases. Added incomplete and
oversized support checks. Coverage.py 7.18.1 with branch recording passed 355
focused tests at d26eadd7. Measured branches were 9/10 for publication, 13/14
for selected policy, 13/14 for retained decisions, 21/22 for report files,
24/24 for report storage and 2/2 for the record codec. This is a targeted
measurement. The suite-wide branch hook remains unverified.
