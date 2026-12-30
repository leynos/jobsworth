# Retain original report bytes for replay (2.1.1)

Status: Approved for implementation under the roadmap mandate.

## Purpose / big picture

A reviewer must be able to reproduce a decision using the original bytes even
after a subsequent audit. Save a supplied report outside the source tree,
retrieve it with an independently retained receipt digest and replay the
existing explanation. A different capture of identical bytes must retain its
own provenance. Neither storage nor replay establishes coverage.

## Conformance basis

Follow terms G1 and G4, design sections 2 and 7, ADR 0001 and roadmap 2.1.1.
Start from #85 at `0966f05754b578c5858a81c026f4a8538d2c0fd9` for the
explanation reader and existing private file conventions. The roadmap task
still requires 1.1.1 and actual bounded collection. This independent storage
milestone accepts already supplied bytes only. Leave 2.1.1 unchecked.

## Constraints

Use CPython 3.14 and Linux. Add no dependency, policy, command, report parser
or scanner. Preserve every byte including malformed data. Keep evidence
private. Do not infer success, freshness, or completeness from storage.
Recording an empty report or a fragment cannot make it a complete scan. Do not
select a retention period or automate deletion.

## Tolerances (exception triggers)

Allow 950 net Python and feature lines, ten non-plan files and 130 prose lines.
Record any doubled limit with the duplication and reuse measures before using
it. Escalate a change in trust assumptions or an upstream schema change.

## Risks

Trust the supplied private directory, its ancestors and the source directory to
remain fixed. Exclude hostile same-account writers and bind mount aliases.
Check resolved containment, ownership and mode. Never take a filename from
report text. A stored digest cannot authenticate its own writer. Require
callers to retain the receipt digest separately in trusted storage.

## Progress

- [x] 2026-12-30 04:29 UTC. Compare explanation, cache and file contracts.
- [ ] Challenge and gate this checkpoint.
- [ ] Demonstrate the missing store, implement it and replay an explanation.
- [ ] Qualify the installed wheel and publish the evidence.

## Surprises & discoveries

The policy proof cache replaces generations. Report storage needs creation
without replacement. Retain the digest and strict JSON helpers already used by
the explanation adapter.

## Decision log

Keep the domain record independent of I/O. Use a narrow Python storage port
with separate publication and retrieval operations. The file adapter accepts an
existing private directory and existing source root. Store raw bytes first
under their SHA-256 name. Publish a canonical versioned receipt last under its
own SHA-256 name. Include the report digest, scanner identity and version,
document and feed revisions, source digest, exact named input digests, policy
revision and explicit UTC instant. A verified receipt is the commit point. The
caller supplies provenance and separately preserves original diagnostics,
coverage and decision pointers. Do not infer them from the report.

## Verification plan

Assume SHA-256 collision resistance, honest local filesystem semantics and
trusted receipt identity. A reader verifies both digests before returning
bytes. A successful write makes a complete receipt and identical report
available. Exclusive publication cannot replace an earlier object. A retry may
reuse only identical bytes. Sync files before linking and directories before
reporting success. Failure can leave an unreferenced private object or a
complete publication, never a successful partial read. Enforce the existing 32
MiB report limit and a 1 MiB receipt limit before publication and on read.

Use pytest, Hypothesis and a behaviour scenario for arbitrary bytes, repeated
publication, input permutations, mismatched provenance, missing and corrupt
objects, oversize, unsafe roots and entries, write and sync failures, and
concurrent writers. Reuse an existing sidecar witness. Compare bytes from
`jobsworth explain` before and after retention and require status two on
changed evidence. Verify package contents and a fresh installed replay.

## Milestones and recovery

First commit this plan after `make fmt`, `make check-fmt`, `make markdownlint`
and `make nixie`. Start tests under `tests/` with a failing import. Implement
the record and private file adapter under `jobsworth/`. Document the contract
in the design and both guides. Run `make fmt`, `make check-fmt`, `make lint`,
`make typecheck`, `make test`, `make audit`, `make markdownlint`, `make nixie`
and `make build-release` in order. Check staged CodeScene and serial line
coverage. Keep receipts in leased scratch. Revert the implementation commit to
remove the interface. Preserve private objects for operator-led recovery. Never
overwrite a damaged entry or silently repair a missing receipt.

## Outcomes & retrospective

Qualification pending. This change cannot establish native or consumer parity.

## Revision note

The first checkpoint isolates retention from collection so byte preservation
can be tested without interpreting any report.

## Revision 2. Challenge the publication boundary

Wyvern packs `pk_3ntv5jvt` and `pk_e5fklt4t` identified the existing digest and
replay interfaces. Both expert reviews caught a namespace collision. Opaque
report bytes could themselves be a valid receipt. Use separate fixed prefixes
for both object kinds and prove this case cannot publish a receipt. Sync the
report directory before linking its receipt, even on identical retries. Inject
both directory sync failures. Verify retry inode stability and corrupt entry
preservation. Test a digest bypass or replacement mutation. Reject duplicate
input names before sorting. Vary each provenance fact alone and require a
distinct receipt. The trusted record must bind that receipt digest alongside
the sidecar, coverage and diagnostics.
