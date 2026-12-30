# Measure an unpublished CLI integration preview (5.3.5)

Status is approved following expert challenge.

## Purpose

Record a reproducible CPython 3.14 wheel preview for roadmap 5.3.5 under ADR
0001 and G4 to G6. Keep the operating guide and release matrix open until 5.3.2
to 5.3.4, scanner qualification and hosted evidence exist. Only the plan and
evidence note with an index link belong on this branch off #83 at 034da30. No
policy edits, publication or scanner execution.

## Constraints and tolerances

Allow two non-plan Markdown files and 160 guide lines. Reuse existing commands,
fixtures and build tooling. No tracked runtime changes here. Keep temporary
integration and its patch in leased evidence. Never install consumer code.
Report failed checks, unresolved conflicts and unknowns.

## Progress

- [x] Pin PR 65 at 64d0d8b, #85 at ea7599c and #82 at 5348f3b.
- [x] Qualify the combined wheel and measure process costs.
- [ ] Record evidence, check links and publish the reviewed note.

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

Local replay complete.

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
results. All 148 targeted tests passed. Four installed command paths and help
produced stable results. Three injected private exception types returned
sanitized categories. Audit remained absent. The preview is unpublished and the
roadmap remains open.
