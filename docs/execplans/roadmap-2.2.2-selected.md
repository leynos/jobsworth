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
- [ ] Integrate the current publication and selection branches. Compare the
  merged evaluator with the independently verified preview.
- [ ] Implement the bridge and verify replay, refusal and provenance.
- [ ] Verify a fresh wheel, document limits and publish a draft on #100.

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
