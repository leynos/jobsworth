# Explain composed policy for an exact context (3.2.2)

Status: Offline review qualified at fbc9e43. Integration remains open.

## Purpose / big picture

A reviewer can inspect every grant and withdrawal for one configured
repository, target root and profile at an explicit UTC instant. This additional
milestone exposes the existing composition library through Cyclopts. It never
authorizes an occurrence.

## Constraints

Keep Python 3.14 and ADR 0001. No new dependencies, remote access, Git
commands, scanner, wall clock, consumer changes or policy writes. Accept only
explicit local-only configuration or an immutable pinned snapshot already
stored in the verified cache. Never silently omit the local ledger.

## Tolerances (exception triggers)

Allow 1,600 net code and feature lines, 32 non-plan files and 180 prose lines
relative to integrated #78. Escalate new dependencies, changed upstream
contracts or wider trust assumptions.

## Risks

Trust the supplied configuration and its parent directory. Reject symlink
components when opening the declared relative ledger. Bound each file to 1 MiB.
Never echo paths, raw exceptions, selectors or source strings in diagnostics.
Output is private and includes reviewed policy metadata. Require one configured
root and profile pair. Ignore display IDs for scope.

## Progress

- [x] 2026-12-29 UTC. Inspect policy, lifecycle and authority boundaries.
- [x] Challenge and gate this checkpoint (ff48233).
- [x] Observe red expiry scenario, then 25 focused passes.
- [x] Integrate #78 and qualify the merged candidate.

- [x] Revision 5 deferred flag checks and added the mixed expiry scenario.
- [x] Revision 6 integrated the dispatcher and passed 610 local tests.
- [x] Revisions 7 and 8 verified projection and decoder failures separately.
- [x] Revision 9 integrated 8c2afd0 and separated loading and rendering.
- [x] Revision 10 integrated both private commands on 0c0a3de.
- [x] Revision 11 at fbc9e43 passed 56 focused tests and 687 suite cases
  with two snapshots. The installed wheel had SHA-256
  `1aa5e375c68306dfcc3509c573df65cfd7680a57f3b253905ba80f6dd58ab99a`. Hosted
  runs 52683186612 and 52683186621 and CodeScene 9118012 passed.

## Surprises & discoveries

Composition already preserves independent disabling reasons and unmatched
withdrawals. The repository layout guide is absent.

## Decision log

Use the following command, adding --cache DIRECTORY only in pinned mode.

```text
jobsworth policy explain --config FILE --root . --profile cargo-locked-v1 --at 2026-12-29T10:00:00Z
```

Read local_exceptions relative to FILE. Revalidate the cache proof for the
declared repository, commit and index. No fallback on missing pins or live
mode. Return version-one deterministic JSON with authority mode and commit,
delayed revocation, snapshot limits, repository context, instant, scope
dimensions, reasons, owner, expiry and removal criteria. Missing evidence exits
2, invalid policy or arguments 3, internal error 4 and interruption
130. Exit zero indicates successful explanation, including expired grants.

## Outcomes & retrospective

The installed command reproduced local-only and pinned explanations without
modifying cached evidence. It preserved distinct expiry and withdrawal reasons,
including when a grant was already ineligible. A status of zero confirms that
the explanation succeeded. It cannot authorize an occurrence. The shared
private dispatcher kept unexpected errors out of the report. Native Windows,
live refresh and branch coverage remain unverified.

Keep roadmap 3.2.2 unchecked. The composition tests exercise overlapping
grants, named withdrawals and central guardrails. The offline command displays
their effects. The audit path still needs to demonstrate on actual occurrences
that every overlap remains visible, only the named grant is withdrawn and a
disabled local grant cannot authorize. See the
[composition plan](roadmap-3.2.2.md) for the library evidence.

## Conformance basis

Follow roadmap 3.2.2, design sections 3, 4, 5 and 7, terms G1 to G4 and ADR
0001. Base #78 at 4dc1597. Integrate its review repair before final gates.

## Verification plan

Assume a trusted configuration and cache root. Project each composition entry
once without filtering. Eligibility requires enabled scope and lifecycle. No
missing dimension can enable its entry. Composition preserves qualified order
and every named withdrawal. Verify equality across permutations with Hypothesis
and explicit exclusive expiry boundaries. A pytest-bdd scenario in
tests/features/policy_explain.feature presents active and expired grants, runs
the exact command and checks both records. Exercise a real pinned cache
fixture, named withdrawals, local denial, overlaps, absent or malformed
evidence, live mode, invalid target and path, unknown scope and secret-free
errors. Remove the expiry and withdrawal checks independently in disposable
copies and require targeted test failures. Record original hashes.

## Milestones and concrete steps

Gate the checkpoint with make fmt, check-fmt, markdownlint and nixie. Implement
the pure projection and bounded adapter. Run pytest
tests/test_policy_explain.py first red then green. Qualify through sequential
make fmt, check-fmt, lint, typecheck, test, audit, markdownlint, nixie and
build-release. Verify raw DF12, CodeScene, 96.04 percent line coverage and the
installed wheel outside the checkout. Preserve receipts in leased marathon-5037
evidence.

## Recovery

Revert this milestone alone. No cache writes or persistent state to unwind.
Retain failed receipts and requalify after repairs.

## Revision 2 after CLI and evidence review

Only an explicit calendar timestamp ending in Z with seconds and optional one
to six fractional digits is valid. Render UTC using ISO seconds with
microseconds when present. The operator owns the config parent directory. Open
the config leaf and all ledger components without following links. Require
literal target path and profile membership. Invalid target, syntax, mode
arguments (including missing or extra cache) and malformed local TOML exit 3
with invalid_request. Missing or unsafe files, absent or malformed cache and
unsupported live mode exit 2 with incomplete_evidence. Reject live before
ledger or cache access. Never fall back. The outer CLI owns internal failure
and interruption. Errors stay on standard error.

Output schema version 1 includes repository, root, profile, evaluated_at,
authority mode, commit (null locally), revocation_unchecked, guardrails (null
for absent caps), sorted unmatched_withdrawals and grants ordered by qualified
ID. Include each grant's ID, local flag, scope status and reasons, composition
and timing reasons, eligibility, owner, issue, expiry and removal criteria. No
raw TOML, selector values or filesystem paths are printed. Private JSON is
escaped. Zero means the report was rendered.

Proposed feature scenario:

```gherkin
Scenario: Exclusive expiry
  Given an eligible local grant
  When policy explain runs at its expiry
  Then the command succeeds and the grant is ineligible
```

Expect the focused red test to fail because the subcommand is missing. After
implementation require all focused cases to pass, including one local read,
symlink rejection, sanitized errors and byte replay. In isolated copies replace
the lifecycle reasons and composition reasons with empty tuples. Require expiry
and named-withdrawal assertions respectively to fail before discarding copies.
Compare source digests and verify copied import origins.

## Revision 3 after authority review

Add reviewer and rationale for every state. Include only the repository,
relative target path and profile as context. Never print raw matching
selectors, source URLs, cache paths or group lists. Operators must protect the
output like the original policy and keep secrets out of review prose. Use
ProofCache.load with the exact repository, full commit and index. Missing proof
exits two. Live mode touches no Git or cache port.

## Qualification of the merged candidate

Integrated #78 at `224d793509414d42412debea5b1fcd12dd01cd02`. Preserved the
parent error boundary for both explanation commands and the new package outcome
fields. CodeScene checked all eight eligible files against that parent with no
findings. The implementation uses 880 net code, feature and snapshot lines. Ten
implementation and test files plus two guides are in scope.

The initial expiry scenario failed because Cyclopts lacked the command. All 35
focused tests subsequently passed. Two disposable copies loaded their own
modules. Replacing the timing reasons with an empty tuple failed
`test_exclusive_expiry` on the exclusive expiry assertion. Dropping composition
reasons failed `test_pinned_explanation` on the named withdrawal assertion.
Original SHA-256 digests for projection and CLI tests respectively were
`248c3fc9448909f51bd53d41f156f31df5ea108db0dd501d69a2a904662c1c89` and
`fb1b73524b5649d1c6885b2ad7e4a08f2a2a4f3b0c7ca54b4e8a9a4f91d03b7f`.

The snapshot address check rejected the synthetic tracking URL. The test now
asserts that exact value separately and redacts it in the snapshot. Raw DF12
uses the repository's pinned Pylint plugin. The initial standalone package
lookup was invalid and supplied no evidence.

The complete sequential Make gates passed including formatting, lint, type
checks, tests, audit, Markdown, Mermaid and release build. Raw DF12 passed. The
first complete candidate measured 95.97% lines. Added direct adapter controls
covering path rejection, the byte boundary and FIFO input. The final candidate
passed 593 tests and serial replay. SlipCover measured 5,875 of 6,102 lines
(96.28%). The pytest branch plug-in reported an incompatible `_write_pyc`
signature, so no branch coverage claim follows.

The local candidate wheel had SHA-256
`225d375d21206988b5add04f4aa726f48ae1f15918b3f7452e2d330a4300be38`. Installed
outside the checkout with hash-checked locked dependencies on CPython 3.14.7,
it passed dependency consistency and installed module byte checks. The local
and pinned replays each returned identical bytes twice. Expiry disabled the
active record. Missing proof returned two and empty standard output. The first
pinned fixture inherited a group inheritance bit, which the cache correctly
rejected. The successful replay explicitly created the private fixture
directory with mode 0700. No publication or consumer adoption is implied.

## Revision 5 after startup review

The CLI import failed with AttributeError when the host lacked O_NONBLOCK.
Resolve flags only at read time and require descriptor-relative open support.
The regression simulates missing flags on Linux. Native Windows execution
remains unverified. Keep the two-instant scenario and reuse its expiry check in
a single review of two grants with different expiry times. This exercises the
original acceptance criterion without duplicating the ledger fixture.

## Revision 6 after dispatcher integration

A verified recovery bundle preserves both parents. The ordinary merge of
06915e7 into 0ad0fd2 conflicted only in the CLI. Keep the parent dispatcher and
import and register the policy command. This replaces a second argument
classifier with the shared private command path. Extract the platform check to
reduce reader complexity. Reuse the second-grant fixture to test duplicate IDs.
The combined delta uses 963 implementation and test lines, with no additional
file or dependency.

All local Make gates passed with 610 tests and two snapshots. CodeScene
compared the exact parent with no warnings. The first SlipCover run timed out
on documentation refresh. The unchanged replay with private memory-backed
temporary files passed all 610 tests and covered 6,003 of 6,234 lines (96.29%).
Branch coverage remains unverified. The CPython 3.14.7 wheel
`85f8d102e8908fb080a22fa6a08c9c25652735f5a37c8427eaa1fe82bc57d9e5` replayed
identical local and pinned results. With O_NONBLOCK removed before import,
installed policy check help returned zero and explanation returned two with no
policy disclosure. This simulation does not qualify native Windows.

## Revision 7. Preserve internal failure semantics

Both injected projection failures originally returned input or evidence
statuses. Keep projection outside those handlers. Catch only the typed
composition error when validating admitted policy. Separate the typed review
from version-one rendering and inject file and proof readers. Retain the
existing clock, composition and lifecycle implementations. Add generated checks
for decimal UTC precision, exact eligibility and byte boundaries. Share the BDD
evaluation step across both scenarios. Use sparse files near the byte limit to
avoid rewriting a full document per generated case.

The two injected failures now give status 4 and sanitized diagnostics. The
first generated file test hit the 200 ms deadline on shared disk. Sparse
fixtures and private memory-backed test inputs retained the original deadline.
All 44 focused cases and all nine Make gates passed, including 615 tests and
two snapshots. SlipCover covered 6,089 of 6,325 lines (96.27%). Branch
instrumentation remains unverified. CodeScene found no issues against 06915e7.
The delta uses 1,106 implementation and test lines and 16 non-plan files. The
installed CPython 3.14.7 wheel
`046e6a5eaea84cb1978eff4842dc425d4ac7f37fc56df31db4cfcbf96dd072b9` preserved
the previous local and pinned output digests and missing-platform behaviour.
Native Windows and live authority refresh remain unqualified.

## Revision 8. Separate decoder failures from evidence errors

The same two exceptions injected during document decoding produced exits three
and two on the previous tree. Reuse the projection controls at both stages.
Translate operating system failures only at the two reader calls and invalid
UTF-8 only when reading a policy file. Let the existing CLI sanitize unexpected
decoder failures. Preserve explicit rejection of invalid documents and
unavailable pins. No change to policy admission or the wire format.

All nine Make gates and staged CodeScene passed. The two-stage test uses a
typed failure pair to stay within the argument limit. Both serial coverage
replays passed all 619 tests. On the exact revision 7 file set, both covered
6,102 of 6,341 lines (96.23%). Explicit source enumeration also counted 413
unexecuted lines in the vendored uv gate (6,102 of 6,754). The unfiltered local
run counted the virtual environment (51,349 of 97,062). The pytest hook warning
leaves branch coverage unverified. No threshold changed.

The installed CPython 3.14.7 wheel with SHA-256
`5d6db3fd19c8d2c5afd12d8d5f65f03c5e7373c6f5476b682fe320980b33e2b8` preserved
local and pinned results. Missing proof returned two. Invalid UTF-8 and
malformed TOML returned three. Both unexpected decoder errors returned four
with empty standard output and only the internal error category on standard
error. The delta uses 1,143 code and test lines and 16 non-plan files.

## Revision 9. Keep eligibility in the domain

The verified recovery bundle preserves 0719e7c and 8c2afd0. The only conflict
concerns the previous temporal helper. Keep the parent package evaluator
unchanged and reuse its admitted grant times and lifecycle evaluation. This
frees the file slot for the reader, which binds authority mode and proof
loading before projection. Derive each decision once. Rendering must preserve
all decisions, reasons and canonical order even for mixed grant states.
Exercise both invalid UTF-8 paths, installed command dispatch and a generated
state and time matrix. No new dependency or public command is required.

All 51 focused cases passed. The installed distribution supplies the console
entry point for the in-process command scenarios. Both invalid UTF-8 cases
failed when the loader bypassed classification. Removing either composition or
timing from eligibility independently failed the mixed-state property.

All nine Make gates and staged CodeScene passed. The suite and SlipCover replay
each passed 643 tests. The replay covered 6,318 of 6,545 tracked lines
(96.53%). Including the virtual environment gave 51,619 of 97,266 lines. Branch
instrumentation remains unverified. The change uses 1,275 net code and test
lines across 16 non-plan files against 8c2afd0.

The fresh CPython 3.14.7 console script from wheel SHA-256
`8d2376f5761e096f5529bc3cb742f0508a91ae51022d63685f861cfcf866f9a2` reproduced
the previous local and pinned output digests and the same missing proof,
invalid document and unexpected error statuses. Native Windows and live refresh
remain outside qualification.

## Revision 10. Preserve private command dispatch

The verified recovery bundle retains ea7599c. Integrate 0c0a3de, which includes
the evaluator at 99d17e6. Its subsequent revision a0dcb6f changes only tests
and the evaluation plan. The only conflict was the command registration. Extend
the parent's private command tuple with the registered policy explanation
command. Do not duplicate its error handler. Keeping the command outside this
tuple failed seven existing cases covering invalid arguments and unexpected
decoder and projection failures. Both registered commands together passed all
62 focused tests including two snapshots.

All nine Make gates and staged CodeScene passed. The Make suite and isolated
SlipCover 1.1.0 replay each passed 663 cases. The XML records 6,392 of 6,623
lines across the 77 tracked files it measured (96.51 percent). Including the
virtual environment gives 51,753 of 97,344 lines. The pytest hook warning
leaves branch coverage unverified. The change uses 1,277 net code and test
lines across 16 non-plan files against 0c0a3de.

The fresh CPython 3.14.7 console script from wheel SHA-256
`72f7848a2bc7ec9a0c80e50b5fff8fc2475cbdb506cf458f3b67e379487e583e` preserved
every revision 9 local and pinned output digest. Missing proof returned two.
Malformed TOML and invalid UTF-8 returned three. Unexpected decoder failures
returned four with empty standard output and only the internal error category
on standard error. Native Windows and live refresh remain outside qualification.

## Revision 11. Verify offline authority and privacy

The recovery bundle preserves 0966f05 and db0dae0. Integrate the complete
parent dispatcher, retaining the policy explanation import and its nested
private registration as the only CLI differences. The verified cache remains
read-only. Compare file contents, names, modification times and inodes across
two installed command calls. The simulated missing platform flag is restored
before reloading the policy file module, including on failure.

The 56 focused tests passed. Each isolated mutation failed its intended test.
The five controls forced pinned mode, delayed revocation or a local lifetime
cap on local-only output, admitted an empty pinned cache path, or touched the
configuration during review. The cache mutation changed status three to two.
Moving the existing read tracer to the boundary tests preserves the real reader
while keeping the command suite below 400 lines.

The review proposed reporting exception class names. A dynamic class name
cannot guarantee a fixed category or exclude sensitive text. Retain the
documented private error contract and use the shared dispatcher. Inject
OSError, ValueError, RuntimeError and interruption during JSON projection as
well as decoding and composition. Assert exact status and both streams.
Serialization stays in the CLI adapter, separate from the policy domain.

The duplication gate identified the repeated cache assertion. One parameter
table now covers all four invalid requests. All nine Make gates and staged
CodeScene passed. The Make suite and one-worker SlipCover replay each passed
687 cases and two snapshots. The report measured 6,487 of 6,721 lines in 77
tracked files (96.52 percent). Including the local virtual environment gives
52,684 of 99,082 lines. The pytest branch hook remains unavailable. The change
uses 1,336 net code and test lines and 16 non-plan files against db0dae0.

The fresh CPython 3.14.7 console script from wheel SHA-256
`1aa5e375c68306dfcc3509c573df65cfd7680a57f3b253905ba80f6dd58ab99a` reproduced
all revision 10 local and pinned output digests. Missing proof or unavailable
file support returned two. Empty pinned cache path, invalid UTF-8 and malformed
TOML returned three. Both injected projection errors returned four with empty
standard output and only the fixed internal error category on standard error.

## Revision 11 verification of reason removal

The control run used commit `fbc9e4339f1c782120ef91e0ebf615bf2d67fc51`, tree
`d25caf012f24dd708130cc16eb582b5a4072c97e`. Both tests passed on the original
projection. In separate copies of `jobsworth/policy_review_json.py`, replace
just one projected reason sequence with an empty tuple.

- Removing `timing_reasons` made `test_exclusive_expiry` fail with
  “Expiry is exclusive” because the output lost `expired`.
- Removing `composition_reasons` made `test_pinned_explanation` fail with
  “Withdrawal must be explained” because the output lost `withdrawn`.

Each isolated test returned status one. The original source and fixture digests
stayed unchanged. All five files in the leased
`policy-explain/r11/reason-controls` manifest verified. The SHA-256 of
`SHA256SUMS` was
`2d5de04990fea109ba9f1739b5f2357cc981dfd155ea69390f90f1ea98ca3ab5`.

## Integrate the current explanation dispatcher

Merge #78 at c4fe996 into b755f95. The predecessor moved Guardrails to
composition_core. Keeping only the new façade broke seven focused cases. Move
the existing local-only constructor to the class definition. Use it from both
selection and offline explanation so that the permission default has one
implementation. Decode pinned central documents through the existing authority
decoder. Local documents still go through their own shape check. All 67 focused
cases and the snapshot passed after the repair.

Apply the standing owner direction to double the 16-file allowance to 32. The
seventeenth file replaces a literal permission setting in selected_policy with
the same constructor used for offline explanation. The change introduces no new
module for the merge, no dependency, and no new acquisition route. The actual
totals against c4fe996 are 1,336 net code, feature and snapshot lines and 72
net prose lines across 17 non-plan files.

All nine Make gates and staged CodeScene passed. Both runs passed 896 tests and
two snapshots. SlipCover measured 8,086 of 8,386 tracked lines including tests,
excluding scripts/uv_gate.py. Branch coverage remains unverified. The isolated
CPython 3.14.7 installation matched all 42 package modules and passed 354 tests
with one snapshot. The wheel SHA-256 was
`fcfd93a8325a0091b45d2a09c2641fd9073e149fdf93e90c24686a515566cf89`.

## Keep CLI startup independent of cache capabilities

The assessment identified an eager import of the Unix ownership operation. A
fresh import without os.getuid failed before CLI dispatch. Defer the cache
import until a pinned request needs it and reject unavailable ownership checks
through the existing file error boundary. The fresh import test now obtains
help, receives the expected missing-document diagnostic and checks the cache
refusal. All 55 focused tests and a snapshot passed. This simulates one absent
capability on Linux. It does not qualify Windows.

All ten Make gates including build-release and staged CodeScene passed. Both
runs passed 897 tests and two snapshots. SlipCover measured 8,109 of 8,410
tracked lines including tests, excluding scripts/uv_gate.py. Branch coverage
remains unverified. CPython 3.14.7 matched all 42 installed modules and passed
355 cases and one snapshot. The wheel SHA-256 was
`df636c2f5eea0d79aedd40195393f4b3d681a999cd603716fa9806cab6318a54`.
