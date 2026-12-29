# Admit explicit Go module inputs (4.1.1)

Status: Reviewed and approved. Local implementation qualified.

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
- [x] Challenge, gate and push this plan at 859e81a.
- [x] Implement inventory, tests and guides.
- [x] Integrate predecessor and qualify the local implementation.

## Surprises & discoveries

The referenced repository layout guide is absent. CodeGraph found existing Go
selector syntax in policy_match and no independent Go inventory.

## Decision log

Keep a strict bytes adapter separate from the pure replacement resolver. An
offline native Go tool provides a fixture oracle without becoming a runtime
dependency. No mutable evidence store or new port is needed.

## Outcomes & retrospective

Local implementation qualified. Native scanner integration is outside this
milestone.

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

## Implementation evidence

The plan checkpoint passed all documentation gates. Both expert reviews
informed ownership, checksum and oracle requirements. Go 1.26.10 produced the
checked-in JSON offline. All 38 focused cases pass, including the one-MiB
boundary and permutations of the four replacement directives.

In an isolated Python process, replacing the resolver's exact-first lookup with
wildcard-first selected example.org/other instead of example.org/fork and
failed test_exact_precedence. Selecting the first archive with matching path
but ignoring its version returned a checksum for v1.1.1 instead of the expected
gap at v1.1.0 and failed test_wrong_version. The temporary process used a
single source substitution per mutation and restored the function between
checks. No tracked files were changed by the experiment.

The initial CodeScene delta reported overall complexity in go_manifest.
Separating header, checksum and suffix validation cleared the delta.

A follow-up differential probe against Go 1.26.10 found that an indirect marker
followed by a semicolon requires whitespace and additional text. The initial
focused test rejected one of five spellings incorrectly. The corrected
annotation grammar passes all seven spelling cases and all 45 focused tests,
including a tab-separated comment.

## Qualification receipt

Integrated Python parent 4c957d48e8c2ff2cadcde516b308bbd523a49270 by ordinary
merge. The three guides preserve the parent text. The delta is 736 code and
fixture lines, 60 guide lines and nine non-plan files. The initial lint
failures exposed redundant future imports, missing assertion messages and a
behavioural helper needing a direct witness. The revised original checksum test
checks the positive case when the replacement version differs.

All named Make gates passed with 555 tests using six workers and private
memory-backed test inputs. CodeScene checked eight eligible staged files
without issues. Both new runtime modules scored 10.00. A separate serial
SlipCover 1.1.0 run passed 555 tests and covered 5,379 of 5,586 lines (96.29
percent) against a 96.04 percent floor. The pytest branch hook warning leaves
branch coverage unverified. Hosted checks and review remain separate. No
roadmap completion or supported audit profile is claimed.

## Python parent review integration

The ordinary merge integrates 31397e08ab90578df6fea26cc016018e9a343478 from #76
into the qualified Go head 538df693d9f2585b326734f879a83ee37fda30b8. Both
guides retain the updated parent text and the exact existing Go sections. The
Go modules and tests are byte-identical to the previous Go head.

The integrated source tree 35097e80d485bb7dc14d4488babc4fc7d9b275f1 passed all
named Make gates with 568 tests. The staged CodeScene delta checked all five
eligible files with no issues. Serial SlipCover passed all 568 tests and
reported 5,475 of 5,687 lines (96.27 percent). The branch hook warning still
applies. This receipt is the only subsequent change to the tested tree.

## Review repair

Assessment 8203040042 requests a generated, independent full projection. Keep
the fixed linear oracle and add generated inventories with zero to six
requirements, unused replacements and optional archive and manifest sums.
Compare all records against a simple construction independent of production
lookups. Permute requirement, replacement and checksum lines separately.
Recompute the original byte hashes for each ordering because input digests are
intentionally order sensitive. Assert unchanged semantic projections. The
testing banner also requests direct controls for Go 1.16, v01 suffixes,
uppercase hosts and gopkg.in. Prove each using a single in-memory mutation.
Leave the production API unchanged as requested by the testing assessment.

## Review qualification

Relative to c18fa2e, the only non-plan changes are the two test blobs. Use git
rev-parse 4433ba4735d2fb874340aa36d6915264b6da2505:tests/test_go_inventory.py
to compare with b233ee263394166367fb17a9089583935bd25183 and repeat for
tests/test_go_permutations.py at 2c5174a1e0f79c5566b1a2aaaa4786d3ba2fef71. The
earlier pre-receipt tree identifier was local. These blob identifiers are
preserved in the publication commit itself.

The 50 focused cases passed. The generated full projection ran 100 successful
examples. Every inventory contains a guaranteed unused redirect even at zero
requirements. Mutation checks in memory rejected admission of 1.16, removal of
suffix checks, admission of gopkg.in, lowercasing of input paths and omission
of the guaranteed unused redirect. Removing the host case guard alone survived
because the shared name validator independently rejects uppercase hosts.
Inverting the guard rejected the native fixture. The lowercase-normalization
mutation specifically failed the new uppercase case.

After adding slots to the generated case record, all named Make gates and 573
tests passed. Serial SlipCover reported 5,566 of 5,778 lines (96.33 percent)
with the same branch hook limitation. CodeScene checked both changed test files
without issues. Against 31397e0 the delta includes 912 code and fixture lines,
60 guide lines and ten non-plan files. The hosted review must be refreshed on
the published head.

## Admission and documentation follow-up

The refreshed pre-merge review at 4433ba4735d2fb874340aa36d6915264b6da2505
identified missing exact-bound tests and incomplete module documentation. Add
two build metadata rejection cases and separate admission checks at 8,192 lines
and 4,096 characters. Run independent in-memory mutations for each of the three
guards, then confirm the unchanged implementation passes the complete focused
suite. Document parser dependencies, standalone ownership and test oracles.

## Admission follow-up receipt

The two runtime modules have identical executable syntax trees to
4433ba4735d2fb874340aa36d6915264b6da2505 after excluding their module
docstrings. The focused Go suite passed all 54 cases. Three independent
in-memory substitutions changed one guard per run. Permitting version metadata
failed both require and replace cases. A strict line bound failed only
test_line_limit_inclusive. A strict width bound failed only
test_width_limit_inclusive. The other 53 tests passed for each bound mutation.
The runtime on disk was unchanged.

All Make gates passed with 577 tests. Serial SlipCover covered 5,574 of 5,786
lines (96.34 percent), subject to the previous branch hook caveat. All four Go
files scored 10.00 and the staged delta was clear. Compared with 31397e0 the
implementation now uses 952 code and fixture lines, 60 guide lines and ten
non-plan files. This is standalone qualification.
