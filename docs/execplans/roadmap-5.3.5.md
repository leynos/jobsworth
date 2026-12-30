# Measure an unpublished CLI integration preview (5.3.5)

Status is approved following expert challenge.

## Purpose

Record a reproducible CPython 3.14 wheel preview for roadmap 5.3.5 under ADR
0001 and G4 to G6. Keep the operating guide and release matrix open until 5.3.2
to 5.3.4, scanner qualification and hosted evidence exist. Only the plan and
evidence note with an index link belong on this branch off #83 at 034da30. No
policy edits, publication or scanner execution.

## Constraints and tolerances

Allow two non-plan Markdown files and 640 guide lines. Reuse existing commands,
fixtures and build tooling. No tracked runtime changes here. Keep temporary
integration and its patch in leased evidence. Never install consumer code.
Report failed checks, unresolved conflicts and unknowns.

## Progress

- [x] Pin PR 65 at 64d0d8b, #85 at ea7599c and #82 at 5348f3b.
- [x] Measure the available commands on the first combined wheel.
- [x] Publish the first evidence note at `5e55e96` and check its links.
- [x] Address the
      [review](https://github.com/leynos/jobsworth/pull/93#issuecomment-8210144228)
      with a second build including PR 83 and separately verified imports.
- [x] Receive the
      [renewed assessment](https://github.com/leynos/jobsworth/pull/93#issuecomment-8210808711)
      of `4837415`. Replay every fixture consumer on the retained wheel.
- [ ] Qualify the complete command surface. Audit remains absent.

## Verification and proof sketch

A disposable checkout must preserve upstream CLI registration, bounded
diagnostics and tests. Compare each conflict against both parents, retain both
sets of behaviours and replay a binary patch from the pinned base. Require
identical Git trees. Unrecognized or missing commands fail the preview. No
successful inventory can imply audit coverage.

Build with make build-release after checking the locked environment. Run the
combined installed CLI tests and verify module bytes against the wheel. Use a
fresh offline CPython 3.14 environment and working directory outside the
checkout. Exercise help, policy check, policy explain, explain and discover
with positive and negative cases. Check audit availability without invoking a
scanner. Record exit status, Python version, platform, wheel, tree, input and
patch digests, and unsupported capabilities. Measure ten fresh processes per
supported probe after warmup using a monotonic timer. Report median and range,
with a bare interpreter baseline. These figures do not measure scanner or
hosted costs.

## Risks and recovery

Separate unresolved conflicts from qualification failures. Retain the pinned
inputs and logs. Remove only the disposable checkout after verifying replay.
Revert the note and link together. Run make fmt, make check-fmt, make
markdownlint and make nixie sequentially before documentation commits.

## Surprises and decisions

Git reported competing CLI failure handlers and diagnostic tests. Resolve these
in the disposable tree only. No supported release is inferred.

## Outcomes and retrospective

Local replays cover four unpublished previews. Full command qualification
remains incomplete because the audit command is absent.

## Expert challenge and revision

Start with #85 `ea7599cf2cc55f5aed4435a1aad344d608ea546f`, integrate #65
`64d0d8ba795407aa0e140c1ceb4f960fdcac16d3`, then apply PR 82
`5348f3b3952db34e090db9ef737c7feacf8faa11` relative to its common ancestor with
PR 85. Record conflict stage and resolved blob IDs, review automatic merges and
replay git diff --binary --full-index with git apply --index in an independent
clean checkout. State the lease limit on exact patch replay. Verify lock
digest, package bytes and interpreter origin without editable installs. One
build does not prove reproducible wheel bytes.

Expect success for help and valid documents, three for invalid documents, two
for missing evidence, four for injected internal failures. Predeclare the JSON,
stream and status assertions before measuring. Check every sample. Use one
warmup, compare python -I -c pass and time process launch through exit
including output capture. Report CPU, load and filesystem warming limits. Audit
absence fails release readiness.

## Local receipt

The [preview](../wheel-preview.md) records both clean replay and installed
results. The first checkout passed 148 targeted tests. Four installed command
paths and help produced stable results. Three injected private exception types
returned sanitized categories. Audit remained absent. The preview is
unpublished and the roadmap remains open.

## Assessment follow-up

The original 160 guide lines cannot retain both measurements and explain the
new source and installed test boundaries. Apply the authorized doubling to 320
lines. Reuse the same fixtures, lock, test modules, environment exports and
timing procedure. Record only the changed reconstruction and additional
assertions. No second harness or runtime patch enters the project.

Keep the first receipt. Its base branch supplies no evidence that the first
wheel included PR 83. For the second build, merge PR 83 into PR 85 before
applying the other two deltas. Verify both outcome modules against PR 83.
Require the independent replay tree, wheel member bytes, installed imports and
every probe assertion before reporting a measurement. A missing test namespace
blocked initial installed collection. Exposing just the test tree fixed
collection without installing the source package.

Both targeted runs passed 317 tests. The second preview still lacks audit. Keep
the roadmap open for complete command coverage, scanner qualification, consumer
evidence, the hosted matrix and release approval.

## Measured wheel follow-up

Reapply the retained indexed patch in one checkout and repeat the ordered
integration in another. Check all conflict stages and reuse only recorded
resolutions. Compare trees and patches before running any test. Install the
retained wheel by hash without rebuilding. Keep the existing test cases and
subprocess runner. Change only fixture provisioning in the external replay.

Selecting by fixture name initially selected zero cases. Reject that run.
Selecting the twelve command cases and the standalone discovery import test
covered all thirteen users of the fixture. The fresh runtime matched the wheel
before and after the replay. Every case passed. This closes the measured wheel
question for the recorded digest only. Release and complete preview
qualification remain open.

## Selection and publication integration

The third preview tests the intersection of retained evidence, offline
explanations and occurrence decisions. It uses a different module set from the
discovery preview. Keep the two measurements distinct. Apply the standing
doubling rule from 320 to 640 guide lines to preserve the original receipts and
append reconstruction details. Reuse existing test modules and the isolated
wheel procedure without adding a harness, dependency or runtime code. Preserve
the patch under the evidence lease.

A preliminary merge of #100 and #85 passed 351 targeted tests with two
snapshots. Adding the #102 selection changes and the #70 and #83 outcome tests
passed 693 cases and one snapshot each from source and an installed wheel. The
check compares all installed Python modules against the staged archive. There
is no claim of discovery coverage in this third wheel.

The third preview failed full command qualification because installed help
lacked audit and discovery. Check the wheel member hashes, the installed module
hashes either side of a monitored test replay and the semantics of the
automatic merge independently. The first statement comparison retained two
obsolete imports. Accounting for deletions as well as additions produced an
exact match. The evidence note records the selection and observed process
launches. This wheel predates the subsequent portability repair on #85.

## Fourth preview

Use the provider merge of #106 and #107 to check discovery and retained
decisions together. The retained wheel from #107 has the matching 54 modules.
Reproduce the merge tree from the binary patch and check each module in an
offline runtime. Reuse the second preview's fixture replacement, selecting both
entry-point modules by requested fixture. Fourteen command cases and 720
installed library cases passed separately. The latter exclude the additional PR
93 matrix. Keep the two denominators distinct.

A successful exit from audit help proved misleading. It reproduced the root
help exactly. Require registration and a command-specific usage line. Keep the
release, migration and full CLI milestones open. See the fourth preview in the
evidence note for inputs, command results, limits and process timings.
