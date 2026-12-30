# Publish package evaluations for historical explanation (2.2.2)

## Purpose and constraints

An operator needs to explain a retained decision without building a sidecar by
hand. Build on #98 at e035ef2, the evaluator from #75 and the private store
from #97. Follow ADR 0001, the design's evidence and explanation contracts and
goals G1, G3 and G4. Roadmap 2.1.3 remains incomplete. This step consumes
normalized facts supplied by a trusted caller. It neither discovers findings
nor establishes the truth of a supplied mapping, coverage or authority. Keep
the roadmap open.

## Design and proof sketch

A trusted caller supplies an immutable package occurrence and policy, an aware
evaluation instant, receipt key, private store and original coverage and
diagnostic bytes. The new application function calls
`package_evaluation.evaluate_package` once. Project that same decision with
`explanation.encode_decision`. Derive the occurrence identifier from its
coordinates with the existing codec. Pass these bytes and identifiers to
`retained_decision.publish_record`. Return the decision, occurrence identifier
and record digest together only on success. Never accept caller sidecar bytes
or a second clock. Leave existing CLI modes intact.

Assume collision-resistant digests and a caller that protects the returned key.
The evaluator preserves grant order and reasons. The projection preserves the
trace and the existing publisher checks report, pointer and exact receipt time
before writing the index last. The stored sidecar must equal the direct
projection. Replay must equal explain_record on that projection and the
original report. Rendering adds accepted and complete flags. An expired or
rejected decision is still publishable. A bad binding cannot create a usable
new index. A failed sync can leave objects visible, so retry identical inputs
without deleting data.

## Milestones and acceptance

- [ ] Commit this plan after independent challenge and documentation gates.
- [ ] Add a typed bridge and tests. Reuse existing policy and storage
      fixtures. Exercise an active grant and exact expiry, missing evidence,
      overlapping grants, mismatched digest, pointer and instant. Compare
      verified rendering with retained CLI output. Change one binding at a
      time. Prove retry stability and no sidecar injection.
- [ ] Document the trusted caller in the developer guide and design, qualify
      the wheel and publish a draft against roadmap-2.2.2-retained.

From the worktree root run make fmt, check-fmt, lint, typecheck, test, audit,
markdownlint, spelling and nixie in order, then cs delta --staged. Run the
installed wheel on CPython 3.14 with fixed inert inputs in a private store.
Record the digest and comparison, plus any untested boundary. Revert this
additive bridge independently to recover. No store migration is required.

## Tolerances and risks

Allow 700 net code lines in eight non-plan files, 100 prose lines and no
dependency changes. Reuse codecs, the publisher and the evaluator. Avoid a
second policy implementation, store or coverage interpretation. A record key is
private evidence and never an authorization token.

## Progress and decisions

Wyvern traced the missing call chain on e035ef2. Use the existing publisher for
validation and storage so that failures and retry behaviour stay shared.

Policy and storage reviewers corrected the replay oracle. Check accepted and
complete independently. Missing source is a publishable gap. Missing
coordinates fail before writes. An unresolved pointer fails binding while
another valid pointer changes identity and remains the caller's mapping
responsibility. Equivalent offsets must agree. Reject naive time and a
microsecond mismatch. Across expiry keep the occurrence identifier stable,
change the record key and recheck the original replay. Vary coverage and
diagnostics independently to change only the key. Inject a failed write and
require a successful deterministic retry without assuming rollback.
