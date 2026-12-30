# Exercise protected-base discovery in a reusable shadow (5.1.2)

The branch is `roadmap-5.1.2`, integrating #82 at
`d8f94cf98ccac5edc7a561697307e4b5cced5335`. The shadow tool is pinned to
`d8f94cf98ccac5edc7a561697307e4b5cced5335`.

## Purpose / big picture

Compare proposed files with the inventory on the base commit without executing
proposed code. Check local policy syntax from that same base. Zero means file
agreement and valid syntax only. Leave 5.1.2 open for enforcement and evidence
publication.

## Constraints

Use an opt-in reusable workflow with no secrets, no added caller, read-only
contents permission, fixed tool revisions and no persistent Git credentials.
Limit it to pull request events. No privileged triggers, scanner commands,
consumer changes, network policy fetches, raw evidence logs or uploads.

## Tolerances (exception triggers)

Allow 450 net code and workflow lines, six non-plan files and no new project
dependencies. Stop if proposed code must run or broader permissions are needed.

## Risks

A caller can change its own workflow or omit the job. A protected branch and
external enforcement remain prerequisites. Keep output private and log only
static status. Keep proposed files outside tool installation directories.

## Progress

- [x] 2026-12-30. Confirmed public candidate, commands and GitHub action pins.
- [x] Checkpoint the challenged plan.
- [x] Qualify the workflow and local replay.
- [x] Revision 3. Prove configuration failure precedence.
- [x] Revision 4. Separate the tool pin from the integration base.
- [x] Revision 5. Integrate the traversal repair and strengthen the sentinel.
- [x] Revision 6. Qualify sibling preservation before moving the pin.
- [x] Revision 7. Install and test the descriptor adapter at
      `d8f94cf98ccac5edc7a561697307e4b5cced5335`.
- [x] Revision 8. Check the static outcome and private streams locally.

## Surprises and discoveries

The referenced repository layout guide is absent. Use the contents index.
Discovery reports unverified coverage even on exact file agreement.

## Decision log

Pin the public #82 candidate above separately from the consumer. Use the
examples `jobsworth.toml` and `jobsworth.exceptions.toml` only as this shadow's
root-level convention. Validate both as regular files, excluding symlinks.
Accept no caller-supplied paths or executable inputs.

## Outcomes and retrospective

The shadow uses the independently qualified descriptor adapter from revision
7. Revision 8 adds one path-free status line without forwarding tool output.
The latest focused replay passed against the pinned installation. No hosted
caller, published release or managed policy authority is assumed.

## Context and orientation

Read `AGENTS.md`, `docs/contents.md` and the policy and discovery sections of
`docs/users-guide.md`. The two existing commands provide JSON and exit status.
Add `.github/workflows/discovery-shadow.yml`.

## Conformance basis

Design section 7 requires protected-base inputs, independent proposed source
and private evidence. ADR 0001 keeps scanning separate. The roadmap requires
3.2.3 and 5.1.1 before complete trusted CI. This preliminary shadow relies only
on the syntax and inventory subset present in the pinned candidate.

## Verification plan

Assume trusted GitHub event commits, selected actions, hosted Linux runner and
locked candidate. Callers must ensure that the base is protected and the
workflow is pinned and actually called.

Given separate roots B for base and H for proposed files, validate both
documents in B. Run discovery over H using B's configuration. Fail before
discovery on invalid base files. Constant paths exclude H from installation and
authority selection. Invalid proposed policy must not affect agreement. A new
file under H must fail even if proposed policy claims it is allowed.

Assert event, permissions, action revisions, checkout paths, installation
ordering and output boundaries. Replay the literal command against a fresh
installation. Exercise missing and invalid base documents, links and a head
executable sentinel. Detect a deliberate switch to proposed configuration. Use
executable witnesses because shell paths and command behaviour dominate.

## Plan of work

Write failing contract tests, add the workflow, replay it and document its
limitations in both guides. Keep existing required workflows intact.

## Milestones and plateaus

One milestone EP-M1 covers the workflow and its local evidence. No hosted
consumer run can be inferred from local replay.

## Concrete steps

Run `uv run --frozen pytest tests/test_discovery_shadow.py` before and after
implementation. The assigned verifier runs gates sequentially.

## Validation and acceptance

Require `make fmt`, `make check-fmt`, `make lint`, `make typecheck`,
`make test`, `make audit`, `make markdownlint` and `make nixie`. Record the
installed replay and action validation separately from hosted results.

## Idempotence and recovery

Repeat each replay in an isolated tree. Revert the workflow, tests and guide
sections to remove the opt-in behaviour. Do not change any caller.

## Artefacts and notes

Keep logs under the leased marathon evidence directory or temporary logs.
Record only sanitized outcomes here.

## Interfaces and dependencies

Reuse Cyclopts commands `jobsworth policy check` and `jobsworth discover`. Use
checkout, setup-python and setup-uv with full commit pins. Keep caches disabled
and use the trusted lock with frozen, non-development installation.

## Revision note

Initial shadow scope follows the protected-base discovery review.

## Revision after independent challenge

Read exact pull request base and head commit IDs from the event. Never use the
synthetic merge commit. Pin Python 3.14.7 and uv 0.13.2. Disable LFS,
submodules and caches. Run tool setup before checking out proposed files. The
policy check validates generic document syntax only. It does not enforce that
the second file is a local ledger. Missing or linked base documents must fail
even with valid proposed copies. A malformed base ledger must return 3 before a
discovery mismatch can return 2. Verify that deliberately using proposed
configuration would instead yield zero and that both streams withhold the
sentinel. These refinements leave the milestone unchanged.

## Revision after replay

The four missing-workflow tests failed first. The first replay detected an
invalid empty withdrawals array in the base fixture. Omitting that optional
field preserved strict validation and all four tests passed. A separate
installation from an archive of the pinned tree used the workflow's exact
frozen sync command. Its CLI returned zero with invalid proposed policy, two
for the new input, zero after deliberate proposed configuration substitution
and three when base syntax failed. No command output escaped. Hosted event
semantics and the required gate remain unverified.

## Local receipt on 30 December 2026

All eight Make gates passed. The two-worker test run exceeded the existing 200
ms documentation refresh deadline once. A single worker passed all 558 tests
without changing that deadline. Separate SlipCover 1.1.0 verification also
exceeded the deadline before both the temporary directory and pytest base
directory used private memory-backed storage. The replay passed all 558 tests
with 5,798 of 6,032 lines covered (96.12 percent). Branch coverage remains
unverified. The first 95.79 percent report exposed multiline failure messages.
Naming the action pins allowed the same assertions to fit on one line.
ShellCheck passed on the extracted Bash block. The hosted caller, trust
enforcement and evidence controls remain unverified.

## Integrate the revised discovery command

The original receipt used `67e0421b8f3065580bf79d3fa1708c1a8d015bc8`. An
ordinary merge of #82 at `6228836bdb7365fa7b7ca4e7abbebd02107cb35d` preserves
the new application boundary and advances the tool pin. The verified recovery
bundle holds both parents. Resolve the developer guide by taking the new
parent's entire text followed by the unchanged shadow section. Verify the same
union for the users' guide before changing its candidate ID. Repeat the exact
frozen installation and workflow replay before publication.

## Revision receipt for the merged candidate

The new parent and shadow suffixes matched byte for byte except for the
deliberate pin update. The runtime tree matches #82. The independently
installed candidate reproduced the original four statuses and returned 3 for
missing and linked copies of each document. All eight Make gates passed,
including 571 tests with one worker. Staged CodeScene and ShellCheck on the
extracted step passed. SlipCover passed all 571 tests and measured 5,971 of
6,209 lines (96.17 percent). The pytest plug-in warning leaves branch coverage
unverified. This remains a local replay without hosted trust enforcement.

## Revision 3. Prove configuration failure precedence

The four original workflow tests passed but lacked a malformed base
configuration paired with a real inventory mismatch. Reuse the literal workflow
step and its empty-stream and sentinel assertions. Adding a proposed Go module
first returned 2. Changing only the base configuration to malformed text then
returned 3. Switching the configuration to the proposed copy in an isolated
replay restored 2, detecting the authority substitution.

The installed replay matched 31 runtime and manifest files at 6228836. This
revision keeps that pin and changes no workflow or runtime behaviour.

The property check uses at most eight generated examples, each with a fresh
workspace and two literal replays. Generate subsets of three recognized inputs,
two independent proposed documents of up to 64 bytes, and either base document
with a NUL prefix and up to 64 arbitrary trailing bytes. The first status
depends only on inventory equality. The second must be 3. Each invocation keeps
the existing 30-second timeout, so the new example deadline is 65 seconds. Keep
fixed missing-file, link and mismatch witnesses.

All six focused tests and all nine Make gates passed. The full suite passed 573
tests with one worker. The first SlipCover run hit the documentation refresh
deadline. An unchanged replay with private memory-backed test inputs passed all
573 tests and measured 6,001 of 6,241 lines (96.15%). Branch coverage remains
unverified. Staged CodeScene was clear. The developer guide records the example
bounds. The delta uses 279 workflow and test lines across two files. No hosted
caller or trusted enforcement is claimed.

## Revision 4. Separate the workflow pin from the integration base

Review 8208987630 found no missing local case at
`b1b0d134adb8106c6dcae4f4af43725a016abcff`. Lint and test run 52671280924,
workflow validation run 52671280948 and CodeScene delta 9116914 passed for that
head. Retain the verified recovery bundle. The ordinary merge preserved both
guide suffixes byte for byte before this clarification. No caller, workflow,
test or required check changed relative to the original shadow addition. The
workflow blob remains `58b55602c10dfe67aae7daa5b0eb0646d4908b2c`.

Use separate archives of the shadow tool and its updated parent. In each, run
`uv sync --frozen --no-dev --no-editable --no-cache` with uv 0.13.2 and CPython
3.14.7. Verified all runtime and manifest bytes against Git and each installed
module against its archive (31 and 32 files respectively including the two
manifests). ShellCheck passed for the literal checking step.

With each installation the literal step accepted matching inventory despite
invalid proposed policy. A new module returned 2, falling to 0 on deliberate
authority substitution. Invalid base policy took precedence with 3. Invalid
base configuration also changed 2 to 3, reverting to 2 on substitution. Missing
or linked copies of either base document returned 3. A FIFO alone returned 2.
Undeclared nested pairs returned 2. Declaring the nested uv pair under a Cargo
root returned 0, while nested Cargo still returned 2. Both streams stayed empty
and the proposed command sentinel stayed absent. These are specific local
observations. No general equivalence, hosted caller, protected-branch
enforcement or evidence publication is established.

The separate pinned installation also passed eight generated authority
precedence examples. Both runs of the merged project suite passed 601 tests.
All nine Make gates and staged CodeScene passed. SlipCover XML includes the
virtual environment (50,602 of 96,069 lines overall). Counting jobsworth,
scripts and tests gives 6,254 of 6,500 lines. The pytest branch hook warning
remains, so branch coverage is unverified.

Qualification tree `82658dde611ce137104243f09a5cabc5d23ee192` differs from the
merge commit only in this plan. Verify the runtime and test subtrees with
`git rev-parse HEAD:jobsworth HEAD:tests` at that commit. Expect
`60efc8d5eef472fec3d6d075883c0c43cff8abe5` and
`5e6633f65abbe0098cfb70b70d615c3802666194`. The leased receipts under
`ci512/merge-c903cf0` include both installation logs and the replay results.

## Revision 5. Integrate the traversal repair without moving the pin

Assessment 8210653673 covered `779c801` on `c903cf0`. Lint and test run
52680659832, workflow validation 52680659916 and CodeScene delta 9117755 passed
on that head. Its only difference from qualification tree `82658dde` was this
plan. The recovery bundle verified. Resolve the guide conflict by retaining the
complete new parent followed by the shadow section. Both guide unions matched
byte for byte before adding the pin limitation.

The current testing check exposed a weakness in the test fixture. A relative
marker landed in the workspace's parent. A regression that deliberately ran the
fixture decoy and masked its status failed to detect execution. Use
`shlex.quote` on the absolute marker path and check both the original step and
the mutation in a workspace containing a space and an apostrophe. Require the
specific assertion and the independently observed marker. Preserve the workflow
blob, tool pin, read-only permissions and output controls.

Repeat the two frozen archive installations. With a mode-zero directory, a
FIFO, the Cargo pair and an unclaimed uv.lock, both checking steps returned 2
with private streams. On separate direct replay the pinned tool discarded the
observations and reported the pair missing. The updated parent retained the
pair and uv.lock, reported the unclaimed input, unreadable directory and unsafe
FIFO, and left coverage unverified. These results rule out claiming equal
diagnostics. No hosted caller or trusted gate is established.

All seven focused tests passed after the fixture repair. Both frozen
installations matched their Git revisions and passed the earlier fixed
controls. The pinned installation passed eight generated examples. All nine
Make gates and staged CodeScene passed. Ordinary and SlipCover runs passed 621
tests each. Raw XML included the virtual environment (50,702 of 96,173 lines).
Counting only jobsworth, scripts and tests gave 6,357 of 6,604 lines. The
branch hook warning persists. No branch coverage claim is made.

Only this receipt changed after qualification of
`fae64eb6d19ccda441144dd267c1c446fa330603`. At the merge commit,
`git rev-parse HEAD:jobsworth HEAD:tests` yields
`4f2a3db3ce4553d021cced86123a046094dc756a` and
`678a0fd3c005a602c580023f4f0f7cb60d9aad54`. The workflow and test delta is 298
lines. Leased evidence is under `ci512/merge-c08ef45`.

## Revision 6. Pin the verified traversal repair

The GitHub repository was public and the API returned the exact full commit at
the head of #82. Its two hosted validation jobs and CodeScene check passed.
Before changing the shadow, archive 6228836 and 0dbada0 separately, check each
lock offline and run the exact frozen installation with uv 0.13.2 and CPython
3.14.7. Both installations passed package consistency checks. All 29 and 39
installed modules respectively matched the archive and Git blobs. Both manifest
pairs matched. The new parent moves PyYAML 6.0.3 from the development group
into the runtime. No dependency is added by the shadow.

The literal checking step passed the base and head precedence controls, missing
and linked authority documents, malformed configuration and the proposed
configuration substitution control. Each installed revision passed eight
generated examples. Both returned 2 with empty streams on a denied directory, a
FIFO, the expected Cargo pair and an unclaimed uv.lock. Direct private replay
on 6228836 omitted all observations. The replacement retained all three
readable files, reported the denied directory, unsafe FIFO and unexpected lock,
and still reported unverified coverage.

The checkout contract failed with only the expected revision changed and passed
after updating the workflow. Only the tool commit changed in the workflow.
Permissions, actions, event, checking commands, required gates and callers
remain unchanged. The leased receipts are in `ci512/pin-0dbada0`. No hosted
caller or consumer adoption is established.

Qualification tree `250a67a34b2728fa37dcbd152ca8a980d6770262` passed all nine
Make gates and staged CodeScene. Standalone ShellCheck 0.10.0 checked both
literal Bash steps separately with no findings. The ordinary and SlipCover runs
each passed 783 tests. The dedicated coverage interpreter was absent. The
locked uv invocation measured 7,991 of 8,310 lines in 87 tracked files. The
pytest hook warning leaves branch coverage unverified. Only this receipt
follows qualification. The runtime tree is
`b9e0a175a825ad4dae490aa54b36129793d4ecad`, the tests tree is
`96b50294ea3037b8e2d4d885348415de5bcd50ff` and the workflow blob is
`baeef7c366645cac6f03ad539f4fe71d47c72d8d`.

## Revision 7. Integrate the descriptor operations

Merge d8f94cf with the parent developer guide intact, followed by the shadow
section. Verify the public revision before moving the independent pin. CI run
52705369814, Act Validation run 52705369919 and CodeScene passed at the
selected revision. Update the checkout contract first and observe its failure.
Changing only the tool revision in the workflow made it pass. Both shell blocks
matched the previously exercised blocks byte for byte and passed standalone
ShellCheck.

Fresh frozen installations on CPython 3.14.7 with uv 0.13.2 matched all 39 and
40 Python modules respectively at 0dbada0 and d8f94cf. Both locks passed
offline validation. The development group gained Syrupy. Installed runtime
dependencies matched. Both installations passed the authority precedence,
missing, linked and substituted document controls and eight generated examples
each. The mode-zero directory and FIFO produced status 2 with empty streams
while private replay retained the readable Cargo pair and unexpected uv.lock.
Coverage remained unverified.

Using the installed descriptor adapter, inject open, metadata and listing
failures independently with the denied sibling first and last. All six cases
retained those three observations and the independent unreadable, unsafe-entry
and unexpected-input diagnostics. The leased evidence is in
`ci512/pin-d8f94cf`. No permission, caller or enforcement change is included.

Both integrated runs passed 796 tests and the snapshot. All nine Make gates and
staged CodeScene passed. SlipCover measured 8,123 of 8,448 tracked lines
including tests, excluding the unmeasured vendored script. Branch coverage and
execution by a hosted consumer remain unverified.

## Revision 8. Report the first failing status privately

The saved review concerned 889f4da. Preserve the later revision 7 pin. Record
the diagnostic trust decisions in section 7 of the design and reference the
accepted ADR. No new scanner, policy, workflow permission or caller is needed.

Seven noisy command controls failed before the status change. Scope both
redirections to each invocation. Capture the first failing exit status
immediately and skip later commands. Never copy a log descriptor to the child.
Select a literal message even for an unexpected result and return the original
exit code. The exact stream checks cover both tools, success, interruption and
status 42. The seven controls and seven existing tests passed. Both literal
shell blocks passed standalone ShellCheck, and focused Ruff and ty passed.

The frozen installation still matched 40 modules and both manifests. The
revised workflow passed the fixed controls, denied-directory and FIFO replay
and eight generated examples on that installation. Earlier empty stream
receipts describe prior revisions. Both command streams remain private. Only
the checking step itself emits the new status.

The first lint run requested a simpler empty-string assertion. Check both
streams together so missing capture cannot pass as empty output. All nine Make
gates and staged CodeScene passed. Both runs passed 803 cases and one snapshot.
SlipCover measured 8,145 of 8,472 tracked lines including tests, excluding the
unmeasured vendored script. Branch coverage and execution by a hosted caller
remain unverified.
