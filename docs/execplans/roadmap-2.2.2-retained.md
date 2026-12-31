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
- [x] Commit checkpoint `ebf7031` after review and documentation gates.
- [x] Bind the decision and supporting bytes and integrate the CLI.
- [x] Qualify the installed wheel and record evidence.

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

## Implementation evidence

The four object kinds reuse the private file adapter, bounded reads, digest
checks, link and synchronization rules. The two replay modes share the verified
decision renderer. The retained path checks the existing policy timestamp
grammar before comparing instants so extra precision cannot silently disappear.
The CLI keeps the previous private dispatch.

All 32 focused binding cases passed. In a disposable checkout, five rehashed
inconsistency controls passed before removing only the evaluation-time
comparison. The one-microsecond mismatch then survived and exactly that test
failed. This distinguishes semantic validation from a digest failure. An
independent review checked the binding and raised an unknown-option case. The
CLI rejected the extra option with status three and no private output. A
checkout replay rejected each of six independently changed files.

## Qualification and retrospective

The first gates caught a five-argument fixture, a type-only import and
duplicate stream assertions. Move the policy substitution into its own
publication call and share the failure assertion. The fourth run passed 797
cases, but CodeScene flagged four CLI complexity issues. Use one typed option
set and exact key comparisons to dispatch both modes. Unknown keys from direct
Python callers now fail before storage access too.

Tree `49a55651953e4ffde0a5d58b539da3444012e0c7` passed the nine Make gates and
staged CodeScene with no findings. The one-worker suite and SlipCover replay
each passed 797 cases and two snapshots. SlipCover 1.1.0 recorded 7,498 of
7,750 tracked lines in 85 files (96.75 percent). It reported no branch counts.
Only this plan changed after testing.

Wheel SHA-256
`02133012ca151a0abe279be4ae0b44c03679ae2acbec2528361b743331c59824` installed
offline with hash-checked dependencies on CPython 3.14.7. All 39 modules
matched. The developer example and both CLI modes produced the same
explanation. An unexpected option and a mixed empty report path each returned
three. Appending a byte to each of six files separately returned two with empty
standard output and only `incomplete_evidence` on standard error. Restoring
those bytes restored the original output.

The candidate uses 836 net code and feature lines and 67 guide and design lines
across eleven non-plan files. No ceiling changed. The leased receipts are under
`replay222`. Hosted checks and review remain open. No native report producer,
consumer migration or audit-wide coverage is claimed.

## Revision 2. Diagnose retained evidence failures

The observability review of `31c22be` found that a missing object and an
inconsistent decision could not be distinguished. Preserve the file-mode
diagnostic. Add a fixed reason for retained mode only, with no interpolation of
filesystem errors, evidence content or exception arguments. Document operator
recovery for all six reasons. Exercise missing and damaged objects
independently, semantic mismatch and private failure strings. Recheck the
installed wheel and unchanged file invocation. Revert this repair to restore
the previous single diagnostic. Publication remains a Python API.

Twenty-six controls failed on the old diagnostic. The repair passed 171 focused
tests. The first lint run requested a structural match. Tree
`fb795e7cc6eade44aeeec6eaf3ee468688c89473` then passed all nine Make gates and
staged CodeScene. Both test runs passed 809 cases and two snapshots. SlipCover
measured 7,549 of 7,801 tracked lines (96.77 percent). Branch coverage remains
unverified.

The first checkout probe supplied decision bytes instead of a path for the
unreadable-store case. The corrected probe used a regular file as the store.
All six reason classes passed on the checkout and the fresh offline wheel
`ea84164d62c28f72933c1affb6346dc09b7bc7efe0c89021efb309cda3405445`. All 39
modules matched. Each individual removal reported `missing` and each changed
object reported `damaged`. Restoring the files restored byte-identical output.
A changed report in file mode retained the original single token. The branch
uses 924 net code and feature lines and 89 guide and design lines in eleven
non-plan files. Only this plan differs from the qualified tree.

## Revision 3. Isolate replay and check exact instants

Review of `4d07598` found a concrete store in command dispatch and record
decoding mixed into replay. Keep the existing public options, version-one bytes
and fixed diagnostics. Inject a store factory, classify storage errors at the
replay boundary and separate index decoding. Exercise the protocol directly,
including read-only behaviour, and generate changed instants at the last
represented digit. Offset timestamps still require UTC.

The combined changes project beyond 1,200 lines. Apply the standing owner
direction now and double only the code allowance to 2,400. Keep the file and
prose limits. Move the existing index functions to one codec rather than
writing another parser. Reuse the same digest, strict JSON and time codecs, the
existing port and the test store. Do not introduce a second provider, a generic
factory framework or a new format. The added controls replace implementation
patches with observable operations. Retain the real sync and retry checks.
Recovery starts at `4d07598`.

The protocol controls now cover successful read-only replay, every failed read
and interruption before and after each of four writes. Keep the real directory
sync checks isolated to the adapter. An early test double also replaced integer
open flags. Preserving the operating system constants restored the intended
fault. Use the mock configuration API to set the read failure so the
unused-attribute check still runs.

Tree `c8f56e759a200018585724234f524e25949e2fd5` passed all nine Make gates and
staged CodeScene. Both runs passed 829 tests and two snapshots. SlipCover
measured 7,684 of 7,940 tracked lines (96.78 percent), without branch counts.
Removing the time comparison in a disposable copy failed the named microsecond
test and the generated last-digit test. Restoring it passed all six controls
with Hypothesis seed 128.

The fresh offline CPython 3.14.7 wheel
`0539cb798e1f390250a1193ac78579d772b21445bb6195530f2d82b44873d9dd` matched all
40 modules. Replay preserved the previous record digest. Both private
dependency options were rejected. All six reason checks and the legacy streams
passed. The candidate uses 1,212 net code and feature lines, 102 guide and
design lines and fourteen non-plan files. Only this receipt changed after
testing.

## Closed index review, 30 December 2026

At e035ef2, the review asked for generated evidence on the index language. Use
an independent byte grammar in the existing publication tests. Generate
arbitrary bytes and vary field order, escapes, duplicate keys, whitespace,
values and types around valid references. On acceptance check the four roles
and exact round trip. Removing only the canonical comparison in memory failed
the generated test with seed 128. A fresh interpreter passed all 17 publication
cases with that seed. No runtime, dependency, port or format change is needed.

Document the verified renderer, dispatch options and object namespaces. Clarify
the two changed test modules. The package initializer is unchanged from
7cd29fe. Preserve the inherited file adapter contract. Report recovery and
publication expose operating system failures, including failed syncs, for
callers to handle. Only retained replay maps missing and unreadable objects to
fixed reasons. Moving that mapping into the adapter would change the
prerequisite API and leave other implementations uncovered. Recheck the
existing storage failure controls and full gates before publication.

## Qualification and object permissions, 30 December 2026

Commit `bd64f38a46be1d346e27f9e754c880b235f79db3` has the qualified tree
`66f41c27011c08f6440eb4abdf369938b3088565`. After adding the two required
assertion messages, all nine Make gates and staged CodeScene passed. Both runs
passed 831 tests and two snapshots. SlipCover measured 7,724 of 7,980 lines
across the 87 tracked files represented in the XML, including tests. Exclude
the virtual environment. The vendored gate was unmeasured. Branch coverage
remains unverified.

Rechecked the CPython 3.14.7 installation of the wheel with SHA-256
`0539cb798e1f390250a1193ac78579d772b21445bb6195530f2d82b44873d9dd`. All 40
installed module hashes matched the checkout. The earlier tree
`c8f56e759a200018585724234f524e25949e2fd5` differs from published `e035ef2`
only in this plan. From there to `bd64f38` only documentation and tests
changed. This is a replay of the same installed wheel.

With a fixed record digest, append one space separately to each of the report,
receipt, record, sidecar, coverage and diagnostics objects. Every installed
invocation returned 2, empty standard output and exactly
`incomplete_evidence damaged` with a newline on standard error. Restore each
object before changing the next. Restored replay matched file mode byte for
byte. The six independent removals and the six diagnostic categories also
passed.

Review of `bd64f38` correctly identified a gap in permanent tests. Changing the
directory mode alone cannot detect removal of the object permission mapping.
Reuse the six existing object kinds and private stream assertion. Keep the
directory private and set one member to mode 0644. Removing only
`object-permissions` from the reason table in an isolated interpreter failed
all six cases. A fresh interpreter passed all six, returning 2 with empty
standard output and `incomplete_evidence unsafe` followed by a newline.
Requalify the new tests separately from the 831-test receipt.

Child [PR #100](https://github.com/leynos/jobsworth/pull/100) at `292917e` adds
publication from supplied package evaluations. It is separate from this replay
milestone. Keep roadmap 2.2.2 open pending audit production.

The formatted candidate tree `7b0e7275c224156495118672668742955a13dcfe` passed
all nine Make gates. Staged CodeScene found no issues on the same test diff
before the plan was rewrapped. Both runs passed 837 tests and two snapshots.
SlipCover measured 7,730 of 7,986 tracked lines on the same basis as above.
Branch coverage remains unverified. Only this plan receipt changed after the
runs. Relative to 7cd29fe the task uses 1,289 net code and feature lines, 109
guide and design lines and 14 non-plan files. The installed modules remain
unchanged.

## Integrate offline policy review and retained command dispatch

Merge #97 at 02e72ee into 3eb9bc8. The dispatch changes retain the single
Cyclopts parse and inject a store factory only for the historical reader. The
predecessor now defers the cache import until a pinned request needs it. All
121 targeted policy boundary, retained decision and record publication cases
passed together, including startup without an owner identity operation.

All ten Make gates including build-release and staged CodeScene passed. The
single-worker suite and SlipCover replay each passed 1,047 tests and two
snapshots. SlipCover measured 9,352 of 9,675 tracked lines including tests,
excluding scripts/uv_gate.py. Branch coverage remains unverified. All 46
installed modules matched on CPython 3.14.7. The isolated wheel passed 505
tests and one snapshot. Its SHA-256 was
`2d09ae144c8591e30e7269d620f47beaf05d81946c4610d3163dde451f9b0bff`. Only the
plan changed after testing staged tree 05a77813.

## Replacement base for the local audit slice

[Issue 117](https://github.com/leynos/jobsworth/issues/117) puts a working
local audit ahead of remote authority. This branch replays the exclusive
changes of #98 (`999a1eb` against #97) on `roadmap-2.1.1-s1`. Production
modules came across unchanged, except that `cli.py` does not register the
policy review command from #85. The retained command test now expands the
published guide command. Earlier sections describe the original branch and its
evidence.

Commit `053ab0a` (tree `6733cd1`) passed every Make gate locally with 1,075
tests. Its wheel has SHA-256
`3f87da67c7b6d4b14de759fa241b2da44e9f0c74a14be47a04874343e0403c58`. A fresh
offline CPython 3.14.7 environment matched all 33 modules and passed 203
retained command, publication and storage tests against the installed package.
The gate logs, wheel and test log are listed in a private manifest whose
SHA-256 is `b031ece5b436f64830b611017a33e4d152d77bf95dc509d596d9b9e566815dd1`.
This receipt changes only the plan.

The same wheel's `jobsworth` executable then ran as a separate process in both
modes, with an empty environment and outside the checkout. Each exited zero
with the same 362 bytes, whose SHA-256 is
`83ba9a7ac319db9d632197a32dac5cd5e94f03344bd56cb756d1c477394b91db`. Changing
the stored coverage gave exit 2, no standard output and only
`incomplete_evidence damaged`. Restoring it restored the output. Mixing the two
modes gave exit 3 and only `invalid_request`.

CodeScene CLI 1.0.67 found no issues between `b92c0c5` and `ceaa87c`, and the
hosted CodeScene check for `ceaa87c` passed.
