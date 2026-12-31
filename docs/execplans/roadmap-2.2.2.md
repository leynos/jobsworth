# 2.2.2 Explain a recorded package decision

Status: Review repairs qualified locally, pending hosted review.

## Purpose / big picture

A reader can answer which grants applied, why others failed, and where the
original evidence lives. Run
`jobsworth explain OCCURRENCE --sidecar FILE --report FILE` for one decision
and consume deterministic JSON. The producer creates the separate decision file
through a pure codec.

## Constraints

Keep Python 3.14, Cyclopts and ADR 0001. Preserve all policy decisions,
including overlaps. Do not fetch, scan, discover, authorize, mutate reports,
evaluate fresh policy or use wall time. Report and sidecar paths are explicit,
never taken from document content. No runtime dependency or consumer changes.

## Tolerances (exception triggers)

Escalate beyond 1,650 net code lines or 17 non-plan files against the
integrated parent, changes to public predecessor contracts, or new runtime
dependencies. Keep each code file under 400 lines.

## Risks

A digest binds bytes but cannot authenticate the writer. Treat the sidecar as
an access-controlled historical record and require the operator to supply a
trusted one. Only the original evaluator determines grants. Never render report
values, paths, arbitrary extension fields, credentials or tracebacks. Owner and
removal text belong to the private policy record and must be suitable for the
authorized audience. The command produces private output.

## Progress

- [x] 2026-12-29. Confirm evaluator interface and fast-forward to the evaluator
      checkpoint.
- [x] Challenge, gate and publish the plan.
- [x] Implement and qualify the codec and command.

## Surprises & discoveries

The evaluator has an immutable result but no on-disk exchange contract.

## Decision log

Use one versioned JSON sidecar per occurrence. Identify it by a SHA-256 digest
over canonical evidence coordinates. Keep an unambiguous original RFC 6901
pointer, report digest, UTC instant, status, gaps, unmatched withdrawals and
each qualified grant ID, reasons, owner, expiry and removal condition. Keep
unavailable coordinates explicit and fail incomplete.

## Outcomes & retrospective

Pending. Native generation by the audit command remains dependent on 2.1.3.

## Context and orientation

The 2.1.3-evaluation branch supplies PackageDecision. The existing CLI handles
policy check. Extend its outer Cyclopts application without changing that path.
The filesystem adapter reads bounded regular files. A pure codec projects the
decision and checks the recorded evidence.

## Conformance basis

Follow roadmap 2.2.2, design sections 4 and 7, terms G1 and G2, ADR 0001, and
the parent evaluation ExecPlan. No scanner integration is claimed.

## Verification plan

### Abstract model

Map one decision to an ordered array of assessments. Read a strict envelope and
resolve its pointer against the exact report bytes supplied separately.

### Invariants and lemmas

Map each assessment once without filtering. Derive acceptance from retained
matches. Keep missing evidence separate. Exact digest equality plus pointer
resolution establishes the location subject to the trust assumptions. Reject
duplicate keys, invalid UTF-8, unknown fields, wrong types, malformed escapes,
noncanonical array indices and oversized inputs before rendering a decision.

### Axioms (trusted, not verified here)

Trust the evaluator and authenticated storage boundary, Python JSON decoding
after strict checks and standard library digest implementations.

### Methods per obligation

Use pytest, pytest-bdd, Hypothesis and a narrow syrupy snapshot. Exercise empty
and overlapping grants, exact expiry, missing evidence, mixed reasons, replay
byte equality and pointer escape round trips. Mutate one byte, the pointer,
occurrence ID, schema or grant field independently. Check exact diagnostics and
absence of raw canaries. Remove the digest guard in a disposable copy and
require the changed-report test to fail.

### Formal verification decision

Use direct properties over the finite projection and independent witnesses. No
proof toolchain or extra runtime dependency is needed.

### Suggested BDD features

In tests/features/explain.feature give one accepted and one rejected grant.
When the reader requests their occurrence, both reasons and original
coordinates survive. When report bytes change, the command fails incomplete.

## Plan of work

### EP-M1 Recorded explanation

Gate the plan checkpoint. Write tests before the codec, bounded read adapter
and CLI. Merge the final evaluator parent normally before qualification. Update
the design, user and developer guides with examples and limitations.

## Milestones and plateaus

Publish one implementation milestone after checkpoint and full verification.

## Concrete steps

From this worktree run `uv run --locked pytest -q -k explain` for focused
tests. Gate the checkpoint with make fmt, check-fmt, markdownlint and nixie.
For code run make fmt, check-fmt, lint, typecheck, test with six workers and
private memory-backed test inputs, audit, markdownlint, nixie and build-release
sequentially through the gate specialist. Retain tee logs, check actual DF12
inputs and CodeScene delta. Compare git diff --numstat against the integrated
parent.

## Validation and acceptance

Require success 0 for a verified explanation even for a rejected grant,
incomplete 2 for missing or inconsistent evidence, usage 3, internal 4,
interruption 130. Verify the installed wheel outside the checkout. Require all
gates and the 96.04% line floor. Keep the roadmap open until audit production
and original evidence handoff are demonstrated.

## Idempotence and recovery

Repeated reads must leave both files unchanged. Revert this milestone alone to
remove the new command. Preserve failures and rerun after corrections.

## Artefacts and notes

Record measured results and evidence hashes here before publication.

## Interfaces and dependencies

The codec accepts PackageDecision. The command consumes the resulting sidecar
and original report, and writes JSON to standard output. Keep diagnostics on
standard error.

## Revision note

Initial plan for the supplied-record command and parent integration.

## Review refinements

Use SHA-256 of compact ASCII JSON array [report_digest, pointer] with no spaces
and escaped non-ASCII, prefixed with `sha256:`, as the occurrence identifier.
The report digest uses the same prefix over original bytes. The version-one
sidecar stores schema_version, occurrence, report_digest, pointer,
evaluated_at, evidence_gaps, unmatched_withdrawals and grants. Each grant has
qualified_id, owner, expires_at, removal_criteria and reasons. Derive accepted
from any empty reasons array, and complete from empty gaps. The command returns
this record with derived status fields. Supply the occurrence and record from
protected storage. Anyone replacing all three inputs can recompute digests. The
CLI supplies consistency checks only.

Open once with no final symlink traversal, nonblocking, inspect descriptor type
then read at most one byte beyond 1 MiB sidecar or 32 MiB report. Reject
duplicate keys in both files. A resolved null is different from an absent
member. Match quoted object keys literally. Test missing and null. Use stable
errors for invalid_request (3) and incomplete_evidence (2), without echoing
inputs. Preserve global internal_error (4) and silent interruption (130). A
verified historical rejection returns 0.

Write tests/test_explain.py first and run the focused command above, expecting
a missing module before implementation and zero failures after it. In
test_changed_report change a byte without changing the selected value. Removing
the digest check must fail that test. Rehashing only the report coordinate must
still fail with the original occurrence ID. Keep snapshots free of paths and
mutable timestamps. Exercise these checks in a fresh installed wheel.

```gherkin
Feature: Read a historical decision
  Scenario: Preserve independent reasons
    Given a recorded acceptance and rejection
    When I explain the recorded occurrence
    Then both grants and the original evidence coordinates remain visible
```

Revision 2 records the evidence and CLI challenge to make the status,
provenance and trust assumptions independently testable.

Revision 3 clarifies the second review. Reject malformed grant shapes,
non-finite JSON numbers and isolated surrogates. Same-type edits by a writer
are outside the consistency guarantee. No universal raw field maps to a
normalized package identity. The evaluator's trusted producer owns that
binding. This reader verifies the exact original bytes and location, and cannot
infer identity from arbitrary JSON. Preserve this distinction in help and user
documentation.

Revision 4 records that the inherited lock lacks syrupy. The lead approved
adding it only to development dependencies to support the requested snapshot.

Revision 5 records the first implementation. Plan checkpoint 877a73f passed
documentation checks. Red initially failed at module import. An invalid CLI
flag reproduced exit one and revealed the option name. The repaired error path
returns three without reflecting the flag. Fifty focused cases pass with the
provisional parent sources and one reviewed snapshot, including exact expiry
and rehashed report substitution. Removing only the report digest comparison in
a temporary copy caused `test_changed_report` to fail because no EvidenceError
was raised. Verified the imported copy, then removed it. Original files stayed
unchanged. Integrated qualification and installed wheel replay remain pending.

## Integrated receipts

Revision 6 records normal integration of parent 3e99a82. The command now shares
one status assertion with the earlier CLI tests following a duplication
finding. Corrected lint findings and replaced a short commit reference flagged
by spelling. The implementation uses 798 net lines including the feature and
snapshot across 15 non-plan files with 15 additional dependency configuration
and lock lines. Runtime dependencies are unchanged.

All named Make gates passed. The six-worker suite passed 539 tests and one
snapshot. Isolated SlipCover 1.1.0 measured 5,143 of 5,342 lines (96.27%). The
pytest hook warning leaves branch instrumentation unverified. All eight changed
Python files scored 10.00 with a clear staged CodeScene delta.

The locally built wheel SHA-256 is
`b7892ffb1a4dab65823b5f2d1941c28d36c93c098a45bff654a4c08da0a79a80`. Prepared
dependencies from a hash-enforced lock export and installed the wheel offline
without dependencies into a fresh Python 3.14.7 environment. All package
modules matched source and installation. The direct BDD module import required
a running pytest session, so the standalone fixture producer used the same
typed ledgers and evaluator directly. Outside the checkout, the installed CLI
rendered a match plus draft and a separate expired rejection with exit zero.
Changed report bytes and an incorrect occurrence returned two. Missing
arguments and an unknown option returned three with only fixed diagnostics. No
original confidential value appeared.

The command is qualified for private recorded package decisions. Full audit
production, hosting and consumer adoption remain outstanding.

Revision 7 integrates the evaluator's mixed scope change at e75b6e8. Preserve
the known target mismatch and unknown local authority in `scope_reasons`,
separately from the grant-level rejection and historical evidence gap. The real
mixed-scope test first failed on the missing key. It now passes with all nine
decision tests. Snapshot review confirmed only the new scope arrays changed.
Repeat full qualification for this candidate.

Revision 8 supersedes the earlier candidate measurements. Integrated e75b6e8
with both guide sections preserved. All Make gates passed including 543 tests.
SlipCover measured 5,195 of 5,398 lines (96.24%) with the same branch hook
warning. All eight Python files scored 10.00. The staged delta was clear. The
final change totals 825 net code lines including feature and snapshot across 15
non-plan files.

The rebuilt wheel SHA-256 is
`fa61006446782cfe02433d3452a1bd909ed468f46ace9e3e2f8ef907be187dbd`. A new
hash-checked environment matched the source, wheel and installed modules.
Repeated all previous CLI checks. The extra mixed-scope case returned zero with
an accepted but incomplete historical decision and both independent scope
reasons intact.

Revision 9 addresses review 8202904360 and the two blocking entry-point checks
in 8202690066. Reproduce unexpected command errors, preserve the policy error
stream and explicitly test explanation exit four and 130. Compare generated
projections against the complete evaluator result. Replay success, evidence
failure and usage through the existing installed wheel harness. Document the
adapter boundary and verify the full candidate.

Revision 10 keeps the closed schema and shares domain predicates between the
reader and evaluator. The JSON adapter owns schema and integrity checks.
Consolidated exchange and installed-wheel tests in the existing entry-point
suite. Moved the reviewed snapshot unchanged with its scenario. A failing
injected runtime error had printed JSON to standard output. The repair routes a
fixed diagnostic to standard error while preserving policy failure behaviour.
Generated traces cover zero through ten grants, expiry, missing source and
mixed decisions. All 57 focused tests and the moved snapshot passed before
final qualification.

Revision 11 records the final review repair. The direct entry-point regression
injected a private exception through the real argument parser and descriptor
reads. It now receives only `internal_error` on standard error with exit four.
Interruption remains silent. Five installed-wheel cases cover success, modified
report, wrong ID, missing arguments and an unknown option. The generated
ordered projection and contradictory scope controls passed. The closed schema
stayed unchanged.

All Make gates passed including 554 tests. SlipCover measured 5,351 of 5,562
lines (96.21%) with the known branch instrumentation warning. Inspection of raw
CodeScene output found excessive complexity despite a zero tool status.
Extracting parser dispatch resolved it. All nine Python files now score 10.00
with a clear staged delta. Accounting against e75b6e8 is 1,067 net code lines
and 16 non-plan files.

The reviewed wheel SHA-256 is
`876173b472ea78971333a73dfeb45e0d428f18c223230bc0eb67b33a74a4622d`. The fresh
hash-checked installation matched all source modules and repeated the success,
rejection, mixed-scope, consistency and usage receipts. Hosted qualification
and renewed assessment remain pending.

Revision 12 addresses the module documentation and property checks on 93deed0.
Document both commands and the sanitized error boundary for explain. Preserve
the policy check example. The owner allowed 17 non-plan files. Reusing the
existing entry-point suite and shared domain predicates kept the previous
change to 16 non-plan files. Extend both existing suites with generated
duplicate names, array indices, overlapping outcomes and ordered identifiers.
The preceding wheel digest belongs to the earlier module text.

Revision 13 records qualification against e75b6e8. Reusing the existing suites
and shared predicates kept the final change to 16 non-plan files and 1,160 net
code, feature and snapshot lines. Four generated properties detected eight
independent mutations. These disabled duplicate rejection, admitted padded
indices, skipped the index length or bound, admitted repeated or unordered
grant IDs, required unanimity or allowed one evidence gap. The executable
syntax tree of the installed command is unchanged from 93deed0 after excluding
the updated module docstring.

The full Make sequence passed with two workers and private memory-backed test
inputs. All 558 tests and one snapshot passed. SlipCover measured 5,412 of
5,623 lines (96.25 percent). The pytest branch hook warning persists. Both
Pylint passes scored 10.00. The staged CodeScene check is clear.

The new wheel SHA-256 is
`5cd7e550bb3059dda26a4033fdc3f63bae12326d9300d7de25dafd2d9146d730`. The fresh
offline hash-checked installation matched all 27 modules on Python 3.14.7.
Trusted, mixed and expired fixtures returned zero with distinct acceptance and
completeness values. A changed report and wrong occurrence returned two. Both
usage errors returned three with private diagnostics.

Revision 14 responds to the three review checks on 224d793. The actual parent
is 93deed0 and merge base is e75b6e8. The reviewer's shallow checkout lost this
history. Retain the valid observations about missing negative tests, one-line
module summaries, repeated argument inspection and combined record validation
and projection. Test the blank grant fields, Unicode keys, exact file limits
and explicit dispatcher. Remove each affected check separately in a disposable
copy to prove sensitivity. Requalify the installed wheel and check downstream
policy explanation in isolation.

The owner permits doubling a reached ceiling. Keep the 1,650 line allowance and
use the seventeenth authorized non-plan file for focused boundary tests because
both existing suites approach 400 lines. Avoid a second command parser, codec,
renderer or file port. Reuse Cyclopts command selection, the existing
recorded-decision fixture, JSON codec, descriptor reader and domain predicates.
Separate verification from projection in the two existing adapters. Keep one
trusted file reader at the CLI boundary. Its real descriptor and size checks
need direct coverage and no replacement reader is required.

Revision 15 records the integrated repair on 224d793. The changes use 1,354 net
code, feature and snapshot lines across 17 non-plan files. Cyclopts selects the
private command for an explicit argument vector. Extracting parser error
handling cleared the CodeScene complexity finding. No parallel parser or new
runtime dependency was required. Six isolated mutations bypassed grant metadata
checks, Unicode validation, exact file limits or private command selection.
Each triggered the corresponding regression failures.

The first final Make test run exceeded the existing 200 ms deadline for
documentation refresh at 317 ms. One worker and private memory-backed test
inputs passed all 571 tests and one snapshot with the deadline unchanged.
Formatting, lint, type checking, audit, Markdown, Mermaid, release build and
staged CodeScene checks passed.

The wheel SHA-256 is
`e74f7926e917ea2f588911044f7314859092c2b23c3cee4b84d2a3c45438cc73`. The fresh
offline installation matched 27 modules and all seven command checks passed. A
disposable overlay of 0ad0fd2 retained this dispatcher and added only the
downstream command import and registration to it. All 35 downstream policy
explanation tests and one snapshot passed in the overlay. The downstream branch
still needs its own merge and qualification.

The separate SlipCover run passed 571 tests and measured 5,497 of 5,712 lines
(96.24 percent). Branch coverage remains unverified. Hosted review is pending.

## Revision 16. Verify the complete gate sequence

The gate specialist replayed the clean implementation at
`06915e726fa3e2003bf4dc7b7247a3a768d5a3ff`, tree
`c5d434d53cb855ab4290f014d3110591f9a140d9`. The independent six-worker test
passed 571 cases and one snapshot in 13.29 seconds. Its log SHA-256 is
`9b272276646eb28692eefcdcd9346e6a207502eb87b46a05a72428c6cdb86d38`.

An earlier sequential run lacked a retained formatting log. On 30 December 2026
the specialist therefore repeated all nine Make targets in order. Each passed.
The order was `fmt`, `check-fmt`, `lint`, `typecheck`,
`test PYTEST_XDIST_WORKERS=6`, `audit`, `markdownlint`, `nixie` and
`build-release`. With private memory-backed test inputs and unchanged
deadlines, six workers passed all 571 tests and one snapshot in 18.95 seconds.
The test log SHA-256 is
`4f83653b3bb3c099b56c7ac80b20e7a14477a5d271c5447de8ced5bb50265182`. All nine
logs verified against the leased evidence manifest
`78-06915e7-qualification/gates.sha256`, whose SHA-256 is
`47de256da7020f1cf04b10720973bd7e325bc1ac02cae025aab5b42ac7bc2284`. This
receipt changes only the plan. Branch coverage remains unverified.

## Revision 17. Distinguish file admission from content rejection

The review identified that the symlink pointed to unrelated bytes and that a
nonblocking FIFO could yield empty bytes. Both could fail content validation
even with the file admission guards removed. Use the existing valid report as
the link target. For a FIFO presented first, require rejection before opening a
stream. Reuse the existing command and stream mock facilities. Check each guard
independently in a disposable replay, then repeat the six-worker gates.

Eight focused cases passed. In a separate process, setting `O_NOFOLLOW` to zero
let the linked report verify. Forcing `S_ISREG` to return true caused one
stream open despite the unchanged incomplete-evidence result. Each witness
failed independently as expected. Production code is unchanged.

## Revision 18. Check configured bounds and share admission

Revision 17 passed 572 cases and one snapshot on six workers. The gate
specialist ran the same nine ordered Make gates as revision 16. The retained
manifest `78-r17/gates.sha256`, including CodeScene and focused controls, has
SHA-256 `2406ad716c7ed4a1d2709235b814a35a65ff2ee991a7d73820b4c6e38c49b45c`.

The earlier parent e75b6e8 owned the coordinate grammar and timestamp parsing
in the evaluator. Integrate 8bebe5b where the existing admission module owns
both. Use its independent pointer verdict before resolving document tokens.
Keep digest verification against actual bytes. Reuse the recorded decision
fixture with valid JSON padding, updated digest and occurrence ID. A valid pair
must succeed exactly at both configured limits and fail one byte beyond either.
Reject both naive and nonzero-offset evaluation instants.

All 18 boundary cases passed. Raising each configured bound independently by
one byte made the corresponding overflow test fail. Treating every parsed
offset as UTC made both instant cases fail. Reusing the parent's admission
module keeps this change at 17 non-plan files and 1,421 net code lines,
including the feature and snapshot, against 8bebe5b.

The duplication gate first identified repeated rejection assertions. Extracting
a shared assertion fixed it without a suppression. The gate specialist then ran
`fmt`, `check-fmt`, `lint`, `typecheck`, `test PYTEST_XDIST_WORKERS=6`, `audit`,
`markdownlint`, `nixie` and `build-release` sequentially against tree
`eb4f0bb6cf50ffeeed321cbf325f1e925518560a`. All passed, including 592 tests and
one snapshot in 8.75 seconds. All nine logs verified against the leased
`78-r18b/gates.sha256` manifest with SHA-256
`3b2adedc19b2b2915e448cef2ea799de7351413ca48ace746a6316b3c041f063`. CodeScene
reported no issues. There is no Make coverage target. Separate SlipCover 1.1.0
replay passed 592 tests with 5,541 of 5,743 lines (96.48%). Branch coverage
remains unverified because of the pytest hook warning.

A fresh offline CPython 3.14.7 installation of wheel SHA-256
`16393415da29ac18ab6f7ba63d7c2e7356493e86820b26bf3180990c8b392981` accepted the
recorded decision and rejected the offset instant with status 2 and only
`incomplete_evidence` on standard error. Only this plan changed after
qualification. Hosted and native producer verification remain outstanding.

## Revision 19. Integrate the current parent and isolate replay boundaries

Record recovery at 8c2afd0 and merge parent 99d17e6. Its two new evaluator
tests were absent from 8bebe5b. Preserve the parent file byte for byte and
extend the existing explanation test to cover missing scope coordinates. The
previous qualified tree differs from 8c2afd0 only in this plan.

Use the owner's doubling rule for the 17-file ceiling, now 34. Splitting the
adapter into codec, pointer, schema and recorded grant operations requires
three further modules. Move the implementations in place, keeping one copy of
the JSON, pointer and grant rules. Use the existing Cyclopts parser and its
unparsed Python parameters for reader injection. Avoid a second command
registry, framework or reader protocol. Run exact-bound replay and negative
controls, then the existing six-worker qualification.

The focused run passed 243 cases and one snapshot. Omitting scope gap codes
failed all three parent cases and all three new replay cases. Omitting selector
mismatches failed all ten padded selector cases. The original source gap case
still passed under the scope-only change. The project Ruff rule rejects Raises
sections for indirectly propagated exceptions, so the four operations document
those failures in Notes without suppressions. The revised FIFO test now
observes the descriptor reader's EvidenceError directly before checking command
status through an injected reader. No operating-system function is patched.

Use the standard type statement for the injected reader. CodeScene identified
complexity in dispatch, so isolate usage diagnostics and check that a public
policy command with an option named `--explain` retains public diagnostics. The
gate specialist ran all nine Make gates in revision 18 order on tree
`8856ef4ad97e51a07439671f80e2460e94353328`. All passed, including 612 tests and
one snapshot on six workers in 6.70 seconds. All nine logs verified against
`78-r19c/gates.sha256` with SHA-256
`8cceb009130bec9f083ab8465c18ff3265f04f984f65c9aa0f37a8c15f7b8430`. Both staged
CodeScene checks passed. The separate SlipCover run passed the same suite in
17.51 seconds, measuring 5,614 of 5,820 lines (96.46%). Branch coverage remains
unverified because of the pytest hook warning.

A fresh offline CPython 3.14.7 installation of wheel SHA-256
`3dac7839c91571cc76bedf260b2af13b04c9e5f3f76bc251cbf648f29e2d4418` verified the
recorded decision, rejected the Python-only reader option with exit 3 and
rejected a nonzero offset with exit 2. Against 99d17e6 the change uses 1,530
net code lines including the feature and snapshot and 20 non-plan files. Only
this plan changed after qualification. Hosted checks remain outstanding.

## Revision 20. Preserve privacy if parsing fails

Merge evaluator parent a0dcb6f without changing its test file. The previous
Testing claim concerned missing scope diagnostics and padded selectors. The
parent carries both tests. Revision 19 records the failure of every affected
case when the corresponding diagnostics were removed, including the three
replay checks. Exercise unexpected pre-selection failures before editing the
dispatcher. Keep a single Cyclopts parse and preserve the public policy
envelope. Strengthen blank-list, array resolution and read-only replay controls.

Two new tests reproduced policy JSON on stdout for unexpected parser errors and
string exits. The dispatcher now looks up only the registered prefix before
parsing once. Both controls passed in a focused run of 260 cases. A public
policy filename can still be `explain`. Removing blank rejection from the
scalar check failed all eight new list cases. The replay witness compares
canonical output bytes and verifies an existing file's contents and
modification time. The array property compares the resolved child at every
generated valid index.

CodeScene flagged CLI complexity and lint identified repeated stream checks.
Extract policy document loading and share one policy envelope renderer while
preserving both existing key orders. Share the private error assertion. An
overlay of 0966f05 with the new dispatcher preserved both private parser
failure streams and the public policy envelope in three single-parse probes.

The gate specialist ran all nine Make gates in revision 18 order on tree
`ff58d449c1f30d9796101e4e9daecda2da5f3790`. All passed, including 629 tests and
one snapshot on six workers in 9.18 seconds. The nine verified logs have leased
manifest `78-r20b/gates.sha256` with SHA-256
`95d88a6348228f36a13cd678a24a035991d317c4ef722680f919dfc4aa639b42`. Both staged
CodeScene checks passed. Separate SlipCover replay passed in 15.41 seconds with
5,682 of 5,889 lines (96.48%). The pytest branch hook warning persists and
branch coverage remains unverified.

An offline CPython 3.14.7 installation of wheel SHA-256
`9743f33f9d25b2c86d5fd8d07e7363735621db862e1504dddefa766f1c850047` verified the
recorded decision, rejected the Python-only reader option with exit 3 and
rejected a nonzero offset with exit 2. Against a0dcb6f the change uses 1,628
net code lines including the feature and snapshot and 20 non-plan files. Only
this plan changed after qualification. Hosted checks remain outstanding.

## Revision 21. Integrate the selected policy predecessor

Merge #75 at 7224d5b into db0dae0. Retain the single Cyclopts dispatch and the
private command boundary. Reuse the public diagnostic categories from the
predecessor and preserve its ordered input diagnostics. The public parser
failure test failed for all three exception categories before the repair. The
interruption case already passed. After the repair 246 focused cases and one
snapshot passed. The private command still returns only its fixed diagnostic.
No additional policy authority or dependency is required.

The first installed replay passed 295 tests and exposed one stale assertion. A
public parser failure with a file named explain must emit the inherited fixed
Exception category on standard error. Require that exact line alongside the
existing JSON assertion and single parse check. Private failure tests continue
to require their own fixed output.

All nine Make gates and staged CodeScene passed. The six-worker run and
SlipCover replay each passed 838 tests and one snapshot. SlipCover measured
7,400 of 7,676 tracked lines including tests, excluding scripts/uv_gate.py.
Branch coverage remains unverified. A fresh CPython 3.14.7 installation matched
37 modules and passed 296 tests from the staged archive. The wheel SHA-256 was
`3f203d50b1c9f0772a1fa485c2f6337640d4307ca895840530dd5a98910b839e`. Against
7224d5b the diff uses 1,614 net code, feature and snapshot lines across 20
non-plan files in total.

## Revision 21 qualification provenance

The initial nine Make targets included standalone spelling. They did not
establish the private test input location or the release build. The gate
specialist repeated the contractual sequence on c4fe996, tree
`c8253a3aec120e065b73c417fcee84529324f28c`, unchanged before and after the run.
The specialist ran make fmt, check-fmt, lint, typecheck, test
PYTEST_XDIST_WORKERS=6, audit, markdownlint, nixie and build-release
sequentially. All passed. The private temporary directory and pytest base were
on tmpfs under /dev/shm with the parent mode 0700. All 838 tests and one
snapshot passed. The release build produced a source archive and wheel locally.
Nothing was published.

The nine gate logs and setup log verified against the leased manifest
`j78contract/gates.sha256`, SHA-256
`2468453051a7aa3468670d59d212f3c0c80441cf9739121ef258185451d67ff9`. The earlier
installed replay used tree `2b72966509acaf4e72427308df937d1e712fb348`. Its only
difference from the qualified commit was this plan. This receipt also changes
only the plan.

## Replacement base for the local audit slice

[Issue 117](https://github.com/leynos/jobsworth/issues/117) puts a working
local audit ahead of remote authority. This branch replays the exclusive
changes of #78 (`36925ab` against #75) on `roadmap-2.1.3-s1`. Production
modules came across unchanged. `main` had since extended the installed command
tests, so the recorded-decision tests and their snapshot moved to
`tests/test_recorded_decision.py`. That keeps both modules within the 400-line
limit. The sanitization test now covers private exception names at the new
dispatch boundary. Earlier sections describe the original branch and its
evidence.

The replacement passed every Make gate locally with 924 tests. Hosted CI passed
with 96.49 percent coverage, and hosted CodeScene and act validation passed.
Branch coverage remains unverified, because SlipCover cannot activate its
pytest hook.

Commit `9c5e4ab` (tree `995a3b2`) built the wheel with SHA-256
`80af5eb724675327b95cf0e9f4644482d0ef4cd0fdec0fefaf5f0265dd667c80`. A fresh
offline CPython 3.14.7 environment matched all 29 modules and passed 271
recorded-decision, explanation, evaluation and policy tests against the
installed package. The gate logs, wheel and test log are listed in a private
manifest whose SHA-256 is
`cbd71b797ed3147b85b8b26b27a44092c35464036676d09280c0c863023160c3`. This
receipt changes only the plan.
