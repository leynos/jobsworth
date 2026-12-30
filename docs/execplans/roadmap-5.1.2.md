# Exercise protected-base discovery in a reusable shadow (5.1.2)

Local qualification is complete. The branch is `roadmap-5.1.2`, based on #82 at
`6228836bdb7365fa7b7ca4e7abbebd02107cb35d`.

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

## Surprises and discoveries

The referenced repository layout guide is absent. Use the contents index.
Discovery reports unverified coverage even on exact file agreement.

## Decision log

Pin the public #82 candidate above separately from the consumer. Use the
examples `jobsworth.toml` and `jobsworth.exceptions.toml` only as this shadow's
root-level convention. Validate both as regular files, excluding symlinks.
Accept no caller-supplied paths or executable inputs.

## Outcomes and retrospective

EP-M1 passed locally. No published wheel or managed policy authority is assumed.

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
