# Retain original report bytes for replay (2.1.1)

Status: Locally qualified. Hosted review and native collection remain open.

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
- [x] 2026-12-30 04:32 UTC. Challenge and gate checkpoint 30f088d.
- [x] 2026-12-30 04:39 UTC. Implement storage and replay an explanation.
- [x] 2026-12-30 04:54 UTC. Qualify the installed wheel.
- [ ] Verify publication and hosted review.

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

Local receipts follow. Native and consumer parity remain unverified.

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

## Revision 3. Preserve independent failure controls

The filesystem adapter and its controls use 447 lines. The replay scenario adds
98. With the application and receipt tests, current projections exceed 950
lines. Apply the owner's standing rule to double that ceiling to 1,900 before
the remaining boundary tests. Keep the ten-file limit. Reuse the explanation
digest, strict decoder, canonical encoder and coordinate validator, and
existing CLI witnesses. Prefer the standard library's unnamed temporary file
and exclusive link primitives to a second cache implementation. Exercise digest
substitution through a small memory port so filesystem checks cannot mask an
application error. Keep distinct filesystem tests for durability, race handling
and inode preservation.

## Revision 4. Qualify replay and shared verification

Initial imports failed before implementation. The 38 focused cases include a
real CLI replay. Disabling either report or receipt digest verification in a
separate process failed exactly its substitution case. A first mutation
experiment shared imported functions between runs and was discarded.

The first candidate passed 701 tests and two snapshots. Its instrumented replay
hit an inherited 200 ms deadline with 891.87 ms followed by 14.53 ms on the
same example. A fresh private temporary directory on tmpfs passed all 701 at
the unchanged deadline. The initial installed replay rejected an inherited
set-group-ID bit. Explicitly setting mode 0700 on the newly created directory
resolved it. Keep the validation strict and show this in the guide.

Address the complexity finding by sharing object verification between the
application and file adapter. Keep canonical input ordering in the record
constructor and isolate receipt decoding from provenance projection. The replay
uses the public dispatcher and an independent hash calculation instead of
another CLI wrapper or duplicate digest helper. Requalify the result before
publication.

## Revision 5. Record the qualified storage candidate

The dead-code gate missed an input helper called only by a frozen data class
constructor. Keep canonical ordering in that constructor and compare a positive
distinct name count with the original input count. No suppression or new
dependency was needed. Against 0966f05, the implementation adds 1,095 Python
and feature lines and 91 prose lines across nine non-plan files.

Tree `ca288f19f89866a77629255e15e1fb8b949991e1` passed the nine ordered Make
gates and staged CodeScene. The single-worker run and serial replay each passed
701 tests and two snapshots. SlipCover 1.1.0 measured 6,970 of 7,212 lines
including tests. Its pytest rewrite warning leaves branch coverage unverified.
Removing receipt or report verification independently failed only the
corresponding substitution control. Only this plan differs from that tested
tree.

The wheel SHA-256 was
`b23a2500dd7af405cfbd0aafaf9d9d92b96d0123bbe78f37f34c849dbf14bce8`. An offline
CPython 3.14.7 environment installed the hash-checked locked runtime
dependencies and wheel. All 38 installed module bytes matched. The guide
example passed outside the checkout. The installed command replayed the
original explanation. Appending a space to valid JSON caused recovery to reject
it and the command to return two with empty standard output. See leased
`experiments/report211` and `evidence/marathon-5037` for receipts.

## Revision 6. Integrate the private dispatcher

The verified recovery bundle preserves d582b41 and fbc9e43. The merge affected
both guides where the parent clarified the private error category immediately
before the new storage sections. Preserve each updated parent guide and append
the original retention section byte for byte. The dispatcher is identical to
the parent. The retention implementation and tests are identical to d582b41.

All 82 focused retention and policy command cases passed, including one
snapshot. In separate interpreters, removing each digest check again failed
exactly the corresponding report or receipt substitution case. Requalify the
combined wheel outside the checkout, including recovery after a change to the
stored bytes. The parent change does not add scanner collection or qualify
coverage.

Tree `f2ee9073db4819d6860826ae5770ad97d48bf5b7` passed all nine Make gates and
staged CodeScene. The suite and the instrumented worker each passed 725 cases
and two snapshots. SlipCover 1.1.0 recorded 7,065 of 7,310 lines (96.65
percent) in 82 tracked files. Including the virtual environment gave 53,269 of
99,671 lines. The pytest branch hook warning remains unresolved. Only this plan
differs from the tested tree.

The wheel SHA-256 was
`8748f16bc77ef5c6bf3953752770f5b13557d08cb070e4ab65764e93d28a9f3b`. All 38
installed modules matched the candidate in a fresh offline CPython 3.14.7
environment. The merged developer example and installed replay passed. A
trailing space caused recovery to reject the report and the installed command
to return two with empty standard output and `incomplete_evidence` on standard
error. The leased receipts are in `retention211/r6`.

## Integrate predecessor 0694390

Keep the cache capability guidance with offline policy review. Preserve the
report retention section separately. The six report files stay unchanged.
Exercise report replay alongside CLI startup and policy checks.

The six report files matched 7cd29fe. The gate specialist ran all ten Make
gates including build-release and staged CodeScene. The single-worker run and
SlipCover replay each passed 935 cases and two snapshots. SlipCover measured
8,687 of 8,999 tracked lines including tests, excluding scripts/uv_gate.py.
Branch coverage remains unverified. All 44 modules matched the CPython 3.14.7
installation. Its 393 targeted tests and one snapshot passed. The wheel SHA-256
was `90fa5dc126aa52a6550a678ff8a811fd42b187f1f9ef1ffdcaa0f7fc4b95bac4`. Only
this plan changed after testing staged tree 103fb49d.

## Replacement base for the local audit slice

[Issue 117](https://github.com/leynos/jobsworth/issues/117) puts a working
local audit ahead of remote authority. This branch replays the exclusive
changes of #97 (`02e72ee` against #85) on `roadmap-2.2.2-s1`. The six report
files came across unchanged, except for one assertion split to satisfy the
shared duplication gate. They need the explanation codec but not the offline
policy review from #85. Earlier sections describe the original branch and its
evidence.

The replacement passed every Make gate locally with 962 tests. Branch coverage
remains unverified, because SlipCover cannot activate its pytest hook. The pull
request records the hosted results.

Commit `3e171ca` (tree `29e749c`) passed every Make gate locally with 963
tests. Its wheel has SHA-256
`dc67573ea41a6203775ca71dce7cabf37b1cc92c4a5d88725399d17d9076f535`. A fresh
offline CPython 3.14.7 environment matched all 31 modules and passed 123 report
storage, replay and explanation tests against the installed package. The gate
logs, wheel and test log are listed in a private manifest whose SHA-256 is
`a4ee952b4b53bc252f80b97d24d56fe71c5405f867a29da00efa11128a6e4d5a`. This
receipt changes only the plan.
