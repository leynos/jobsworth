# Explain a retained decision (2.2.2)

## Purpose and status

Approved for implementation under the roadmap mandate. A reader with one
trusted record digest can replay an explanation without extracting a report or
trusting a path from evidence. Build on #97 at
`7cd29fe478402e5469f28f7ad3673e2c9e441d3a`. Its review 8211085320 notes that
the existing replay test keeps the receipt separate from the decision. The
roadmap dependency on 2.1.3 and actual audit production remains open. Leave
2.2.2 unchecked. Follow ADR 0001, the design sections on private evidence
publication and CLI behaviour, and both predecessor plans.

## Constraints and tolerances

Preserve CPython 3.14, Cyclopts, the file invocation, status precedence and
private output. No scanner, collection, new dependency, fresh policy decision,
coverage inference, automatic deletion or trust in a caller-supplied path
inside a record. Use at most 1,200 net code and feature lines, 14 non-plan
files and 150 prose lines. Limit each code file to 400 lines. Record reuse and
duplication measures before doubling any limit. Escalate a change in trust
assumptions or public predecessor formats.

## Progress

- [x] Reconcile the CLI and storage seams with two independent reviews.
- [ ] Commit this checkpoint after review and documentation gates.
- [ ] Bind the decision and supporting bytes and integrate the CLI.
- [ ] Qualify the installed wheel and record evidence.

## Design and invariants

Keep the existing report and receipt formats. Reuse the read-only verified
recovery path, private immutable store, strict JSON and explanation verifier.
Publish one canonical versioned index last. It references the receipt, sidecar,
coverage and diagnostics by digest in separate closed namespaces. Keep
supporting bytes opaque and bounded. A trusted caller supplies all four and
vouches for their association. Byte integrity cannot attest to coverage, policy
truth or identity of the original writer. Only a trusted external record digest
selects an index. Never discover it by report hash.

Require the same report digest, resolved pointer, occurrence and exact UTC
evaluation instant when writing and reading. Reuse the policy timestamp grammar
to reject excess precision before parsing. Never compare a rounded instant. A
different receipt, even for the same report, changes the record digest. Two
equally timed decisions may have distinct policies. The version one sidecar
does not attest to policy revision. Caller trust is essential.

Assume stable private directories, the source directory available at replay,
collision resistance and honest store operations. Verify every retrieved object
against its expected digest. Induct over the references starting at the trusted
digest. Changing any linked bytes must break an equality before rendering. An
interrupted writer may leave private unreferenced objects. Retry identical
inputs without replacing files. Publication returns a key only after successful
index storage. No missing member can imply a pass.

## Milestones and acceptance

First preserve the existing invocation and add the alternative
`jobsworth explain OCCURRENCE --record DIGEST --store DIR --source-root DIR`.
Require exactly one complete mode before I/O. Use the existing command and
application wiring. Do not copy parser, storage, digest or evaluation logic.
Check both read and write boundaries. Reuse the existing private projection so
successful bytes are identical, including rejections. Never print the record,
raw evidence, supporting documents or storage details.

Exercise pytest, BDD and generated inputs. Include a clean replay, independent
substitution or absence of each member, invalid index shapes, inconsistent
time, changed pointer and occurrence, size boundaries, duplicate keys, failed
publication, retries and different policies for identical bytes. Check statuses
0, 2, 3, 4 and 130 with both streams. Demonstrate at least one failing omitted
check in a disposable copy. Update both guides and the design.

Then run sequential `make fmt`, `make check-fmt`, `make lint`, `make typecheck`,
`make test`, `make audit`, `make markdownlint`, `make nixie`,
`make build-release` and staged CodeScene. Record line and branch limitations
separately. Verify the exact wheel in a fresh offline environment with both
invocations and a changed supporting object. Compare public output byte for
byte.

## Decisions, risks and recovery

Wyvern reviews pk_d3yh766u and pk_jt4mx6co confirmed the missing CLI path and
the distinction between trusted provenance and a decision's claims. The record
binds all four inputs to address the storage review without adding provenance
fields to the existing sidecar. Retain the source directory requirement and
Linux filesystem assumptions of #97. Roll back by reverting the feature commit.
Preserve all private objects and trusted digests.

## Review amendments before implementation

Use a closed canonical index of at most 1 KiB. Bound each supporting object and
the sidecar separately at 1 MiB. Empty diagnostics are valid. Identical bytes
across kinds must not alias. Inject failure before index publication and after
linking but before synchronization. The latter may leave the index present.
Verify safe retry in both cases.

Distinguish omitted options from explicitly empty values. Missing, empty, mixed
or malformed record arguments return three before storage access. Missing or
corrupt evidence returns two. Test private canaries and exact streams with no
fallback. Rehash changed sidecars and indexes in semantic controls to reach the
time and coordinate checks. Apply stricter timestamp admission only to retained
records. A trusted publisher choosing a different valid receipt changes the
key, even if its report and instant match.
