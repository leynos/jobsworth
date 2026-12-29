# Admit explicit Go module inputs (4.1.1)

Status: Approved for execution by the owner, pending team challenge.

## Purpose / big picture

Given one standalone go.mod and optional go.sum bytes, preserve declared module
versions, requirements, indirect markers and exact or wildcard replacements.
Distinguish missing checksums, local directories and unused replacements. Do
not infer the selected build list, source authenticity, symbol reachability or
audit status.

## Constraints and conformance

Follow ADR 0001, design sections 1 to 4, roadmap 4.1.1 and G4 to G5. Branch
from 2.2.1 checkpoint 6274add and integrate its implementation before gates.
Keep the roadmap open for scanner and discovery integration. Use CPython 3.14
and pure immutable records. No runtime commands, downloads, dependencies,
consumer changes, resolution, CLI or policy edits.

## Tolerances (exception triggers)

Allow 1,600 net code lines including tests, 15 non-plan files and 180
documentation lines. Escalate a new dependency or broader trust boundary.

## Risks

Admit a strict unquoted subset of Go 1.17 to 1.26 manifests with module, go,
require and replace directives only. Reject unknown syntax, ambiguous or
duplicate declarations, unsupported versions, malformed checksums and oversized
inputs atomically. Keep all raw input digests. Missing checksum evidence never
implies a verified module. Workspace and vendor ownership remain a caller
precondition. Do not read local replacement paths.

## Progress

- [x] 2026-12-29. Check roadmap, design and existing policy name grammar.
- [ ] Challenge, gate and push this plan.
- [ ] Implement inventory, tests and guides.
- [ ] Integrate predecessor, qualify and publish.

## Surprises & discoveries

The referenced repository layout guide is absent. CodeGraph found existing Go
selector syntax in policy_match and no independent Go inventory.

## Decision log

Keep a strict bytes adapter separate from the pure replacement resolver. An
offline native Go tool provides a fixture oracle without becoming a runtime
dependency. No mutable evidence store or new port is needed.

## Outcomes & retrospective

Pending. Native scanner integration is outside this milestone.

## Verification plan

Assume canonical module paths and versions validated at admission. Map
requirements and replacements by their unique keys. Exact path and version
lookup precedes path-only fallback. Therefore an unrelated version cannot
redirect a requirement. Iterate sorted requirements once and preserve all
unused directives. Join only the effective path and version to a full archive
checksum. A go.mod-only sum cannot substitute. Record local replacements
without claiming a resolved source. Check permutation invariance, exact
precedence, non-recursive selection and cardinality with Hypothesis and a
linear independent oracle. Test duplicate, unsupported, missing and malformed
inputs including byte limits. Prove a wrong-version checksum and removal of
exact precedence fail targeted assertions in disposable copies.

## Milestones and plateaus

Publish the reviewed checkpoint, then implement the independent library and
guides as one milestone. Use a proposed tests/features/go_inventory.feature
scenario where an exact replacement supersedes a wildcard and only the original
archive has a sum. Require the replacement to remain unverified.

## Concrete steps

From this checkout use uv run --locked pytest tests/test_go_inventory.py for
focused tests. Compare checked-in synthetic inputs with the JSON from
GOTOOLCHAIN=local GOWORK=off GOPROXY=off GOSUMDB=off go mod edit -json using
the fixture path as the final argument. Verify original and replacement
identities and indirect flags. No package is installed. Run make fmt, make
check-fmt, make lint, make typecheck, make test PYTEST_XDIST_WORKERS=6, make
audit, make markdownlint and make nixie sequentially with logged results. Check
raw DF12, CodeScene and line coverage against the repository threshold. Gate
plan-only changes with formatting, Markdown and Mermaid.

## Recovery

Revert only this milestone. Preserve failed receipts, correct the source and
rerun affected gates. No external state requires restoration.

## Revision note

Following the review, require explicit standalone ownership from the caller.
Unknown, vendored and workspace contexts fail without rows. Missing sums
preserve every non-empty declaration as a gap. Only literal module paths with
matching case are admitted, excluding proxy escapes. Distinguish archive and
manifest checksum keys by the /go.mod suffix and reject duplicate keys.
Preserve local replacement paths as unresolved. Apply a single replacement even
if its destination has another replacement. A matching archive checksum is
recorded as data only, with no assertion that bytes were verified.

Limit each input to 1 MiB, 8,192 lines and 4,096 bytes per line. Use Go 1.26.10
on tests/fixtures/go/inventory.mod. Compare Module.Path, Go, every Require
Path, Version and Indirect, and both Old and New path/version pairs in Replace,
including a local target, wildcard and unused entry. In the proposed scenario
given the conflicting directives, when inventory is read, then the exact target
lacks an archive. Run the focused suite including test_exact_precedence and
test_wrong_version, expecting success before and assertion failure after
preferring the wildcard or ignoring the version.
