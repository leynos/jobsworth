# Reconcile local project inputs (5.1.1)

Status: Local inventory milestone qualified. Audit integration pending.

## Purpose / big picture

A maintainer runs `jobsworth discover ROOT --config FILE` to compare observed
project files with accepted repository-relative paths. New, missing, ambiguous
or unsupported inputs must remain visible. Exit zero means only that the file
inventory agrees. It says nothing about checks performed on those files.

## Constraints

Use CPython 3.14, Cyclopts and the existing typed Configuration decoder. No new
dependencies, subprocess, network, consumer edits, policy evaluation or
scanner. Follow ADR 0001, design sections 1, 3 and 7, G4 and roadmap 5.1.1.
Build on #77 and merge its repair before qualification. The profile contracts
of 4.1.3, 4.2.4 and 4.2.6 remain outstanding. Leave the roadmap unchecked.

## Tolerances (exception triggers)

Allow 1,800 net code lines including tests, 16 non-plan files and zero
configuration and 160 guide lines. Escalate before changing a predecessor API,
dependency or limit.

## Risks

Traversal must not follow symlinks, open special files or consume unlimited
memory. Use Linux directory descriptors and no-follow opens for each component,
a depth limit of 32 and 20,000 total entries. Exclude only the root Git
administrative entry. Bound configuration to 1 MiB. Treat unsupported file
kinds, invalid names, read errors and exhaustion as incomplete. Emit relative
paths only and never include file contents or exception values.

## Progress

- [x] 2026-12-29. Reconcile roadmap and typed configuration.
- [x] 2026-12-29. Challenge and publish the checkpoint.
- [x] 2026-12-29. Implement and qualify the inventory.
- [x] 2026-12-30. Verify hosted qualification of `3fdc93e` on `f5ddcf2`.
- [x] 2026-12-30. Verify hosted qualification of `c08ef45` on `90bb34d` and
  reconcile the CLI design with the installed command help.

## Surprises & discoveries

Target display identifiers are unique but cannot prove single ownership.
CodeGraph found no existing reconciliation API.

## Decision log

Keep the filesystem adapter separate from a pure classifier and reducer. Accept
explicit target input claims only within their root and profile, require
conventional manifest and lock pairs, reject overlapping owners and nested
manifests without established ownership. Recognize static dependency filenames,
Terraform, workflow YAML and conservative Ansible candidates. Unsupported
binary or mixed locks and ambiguous workspaces remain incomplete. Do not parse
lock contents or infer workspace membership. Use deterministic version-one JSON
with sorted observations and diagnostics, and explicit coverage-unverified
status. Missing or invalid configuration is exit three. Any reconciliation gap
is exit two. Preserve outer interruption and internal failure handling.

## Outcomes & retrospective

Local receipts below. No coverage qualification or trusted CI integration is
claimed.

## Verification plan

Assume a stable supplied tree and an independently trusted configuration. Let
expected ownership map each declared path to its claimant set. Each recognized
file must have exactly one compatible owner, and every declared input must
exist. Since both sets are checked independently, deleting an expected file or
adding an unclaimed file cannot yield success. Inspection failures contribute
diagnostics even with otherwise equal sets. Sorting erases traversal order. No
grant or target display ID affects this decision.

First run `uv run --locked pytest tests/test_discovery.py` against the absent
API. Then prove positive paired inputs, empty/missing/new inputs, duplicate
claims, nested roots, unknown profiles, mixed locks, symlinks, FIFO, invalid
configuration, exact and overflow bounds and permutation invariance. Add
`tests/features/discovery.feature` with an accepted tree, an extra input and an
incomplete result, backed by pytest-bdd. Remove the new-input guard in
isolation and verify its assertion fails. Replay the installed wheel outside
the checkout for deterministic JSON and statuses zero, two and three.

## Milestones and concrete steps

Gate the plan with make fmt, check-fmt, markdownlint and nixie. Commit and push
the checkpoint. Implement the domain, adapter, CLI, tests and guides. After
parent integration run make fmt, check-fmt, lint, typecheck, test with two
workers and private memory-backed test inputs, audit, markdownlint, nixie and
build-release sequentially. Check raw DF12, CodeScene and SlipCover line
coverage against 96.04 percent. Record exact candidate receipts.

## Recovery

Revert this milestone alone. No persistent data or authority changes. Preserve
failed evidence and requalify changed candidates.

## Conformance basis

Base 6d9c2a8, task 5.1.1 in [the roadmap](../roadmap.md), inventory semantics in
[the design](../jobsworth-design.md) and G4 in
[the terms](../terms-of-reference.md). This CLI milestone separates filesystem
enumeration from reconciliation and leaves execution coverage to later
integrations.

## Revision note 1

Team review sharpened candidate scope and exact boundary tests. Admit root
pairs Cargo.toml and Cargo.lock (cargo-locked-v1), pyproject.toml and uv.lock
(uv-locked-v1), go.mod and optional go.sum (go-mod-v1), package.json with
exactly one corresponding bun.lock, package-lock.json or pnpm-lock.yaml
(bun-locked-v1, npm-locked-v1 or pnpm-locked-v1), .tf and .tf.json
(terraform-v1), and direct .github/workflows YAML (github-actions-v1). Other
YAML, nested manifests without established ownership, go.work,
pnpm-workspace.yaml, yarn.lock, bun.lockb and unsupported ownership are
incomplete. Other ordinary files, including jobsworth.toml, have no ambient
claim. A configuration path is never exempted from candidate rules. Root Git
metadata files and directories are skipped. Nested Git metadata, symlinks,
special files, inaccessible files and unsafe names are incomplete. No atomic
snapshot claim. Never output control, surrogate or bidi filenames. A directory
cannot satisfy a file claim.

Check status zero with coverage unverified and no diagnostics, two with sorted
missing, unexpected or duplicate input diagnostics, and three with invalid
configuration. All responses are JSON on stdout with schema version, observed
paths, diagnostics and coverage. Verify inherited interruption and internal
error precedence. Bound output via a 1 MiB cumulative path budget and the
configuration cap. Test 32 versus 33 levels, 20,000 versus 20,001 entries and 1
MiB versus one extra byte. Mutate each missing and extra guard.

Proposed BDD scenario in tests/features/discovery.feature:

```gherkin
Scenario: An unexpected input cannot pass
  Given a declared Cargo project
  When an unclaimed lock appears
  Then inventory is incomplete and coverage is unverified
```

## Revision note 2

The first five focused tests failed on the missing discovery module, then
passed. The reviewed checkpoint was integrated with the repaired Bun parent
`0aa11e0d32ff16ecfb67959907e9855dd5e77501` using a normal merge. Both guide
additions were retained. Raw DF12 requested slots and smaller assertions.
CodeScene led to separate classification and owner counting. Skylos reported
indirect serialization as unused. Directly calling a module serializer resolved
the finding.

Two individually removed discrepancy checks and two wrong-code substitutions
failed the missing or unexpected input assertions. The in-memory drivers and
receipts are in the leased marathon-5037 evidence directory under inputs511. A
further negative test showed that splitting Terraform lists over two identical
root and profile pairs could hide duplicate target identity. The additional
duplicate-target check rejected that witness.

All nine named Make gates passed on the integrated candidate, including 514
tests with two workers. Staged CodeScene reported no issues. The initial 95.90
percent line result counted unexecuted multiline assertion diagnostics. Keeping
the same assertions with named values and adding a nested Git test restored
coverage. Final SlipCover 1.1.0 XML with the virtual environment excluded
reports 5,426 of 5,643 lines (96.15 percent). A pytest hook warning leaves
branch instrumentation unverified. Local actionlint skips ShellCheck
integration. Hosted checks remain required.

A fresh CPython 3.14.7 environment installed runtime dependencies offline from
a hash-enforced lock export and passed pip check. The wheel matched all 29
packaged modules against source. Its SHA-256 was
`075ea7da0a559b0b0852245674507e696ecc94eb5fc05b778eea83484d050da0`. Outside the
checkout, a missing lock returned two, two matched runs returned identical
status-zero JSON, an additional lock returned two and broken configuration
returned three. Unknown options returned three without reflecting the option.
All inventory documents retained unverified coverage. The change used 725 net
code and feature lines, zero configuration lines, 63 guide lines and ten
non-plan files. No scanner qualification is implied.

## Revision note 3

Review 8203309416 identifies five boundary cases. Reproduce each before repair.
Reject overlapping dependency and workflow classification, check the kind of
root Git metadata before exclusion and verify read access by opening regular
entries without reading file contents. Test denied access by injecting a
permission failure, independent of host account privileges. Reject unsafe
declared inputs and target roots before constructing path diagnostics. Return
the version-one JSON envelope for invalid discovery options while preserving
the other command contracts. Repeat all gates and isolated installed-wheel
qualification.

## Revision note 4

Integrated parent 0113351 by normal merge. Preserved the Bun changes and
discovery guidance in both conflicted documents. Seven cases reproduced all
five findings before implementation. All 32 discovery tests passed after
repair. The shared workflow fixture keeps the ordinary and overlapping profile
checks directly comparable.

All nine Make gates passed including 541 tests at two workers. Isolated
SlipCover 1.1.0 reported 5,584 of 5,814 lines (96.044 percent), above the 96.04
percent floor. The branch hook warning remains. CodeScene found no staged
issues and all six Python files scored 10.00. The change totals 881 net code
and feature lines, 76 guide lines and ten non-plan files with no configuration
changes.

Wheel SHA-256
`07d9e1bf529cb8033a89057e1752f7f3ae0bac545ebf5894c3a2842011a4aa66` matched 29
modules across source, wheel and the fresh hash-checked installation. Outside
the checkout, a real permission denial, root Git symlink and FIFO, unsafe
declared input, and dual-role workflow lock each returned two. Root Git
directories remained excluded and two successes produced identical JSON. A bad
option returned three with an empty error stream and an unverified inventory
diagnostic. No raw option or unsafe declaration appeared. The leased inputs511
evidence directory retains replay-review.sh and wheel-review.py.

## Revision note 5

Review 8203570503 requires the discovery envelope on unexpected command
failure. Inject a private exception through the real parser and require status
four, empty standard error, and only the inventory diagnostic. Preserve
existing policy-command behaviour and silent interruption. Exercise the
production traversal with exactly 1 MiB of multibyte names and a one-byte
overflow, independently of configuration and entry count limits. Compare
matched package-manager pairs with mixed npm, pnpm and Bun locks, including two
targets claiming one manifest. Verify the negative controls and requalify the
installed wheel and full candidate.

## Revision note 6

The first focused run reproduced the policy envelope on discovery error. Seven
other cases already passed. After repair, ten focused checks passed including
inherited policy behaviour. The entry-count and cumulative-byte cases share a
virtual directory fixture. The second case repeats an encoded 128-byte name
8,192 times, then adds a one-byte name. Overflows discard the entire prefix.
The mixed-lock controls first require exact agreement for one pair and then add
an alternative lock. Two complete target declarations also fail when both claim
the same package manifest.

All Make gates passed including 547 tests. SlipCover measured 5,630 of 5,862
lines (96.042 percent), above the 96.04 percent floor. The earlier branch
instrumentation caveat remains. Six Python files scored 10.00. The staged delta
was clear. The change totals 954 code and feature lines.

Wheel SHA-256
`02faac23d4a8a16aed292868a36416b1d93682a6f43065fd8b40ff509730e643` matched all
29 modules across source, wheel and isolated installation. The fresh
hash-checked environment repeated the earlier controls. Identical npm pairs
returned zero twice. Adding a Bun lock returned two. Injecting a private
runtime exception at the installed traversal boundary returned four and only
the unverified inventory envelope. The leased inputs511 directory retains
replay-boundaries.sh and wheel-boundaries.py.

## Revision note 7

The ordinary merge of Bun parent `f5ddcf2` into `a23df70` preserved both
branches' changed source and test files byte for byte. Each of the three
conflicting guides contains the updated parent followed by the unchanged
discovery addition. The qualified tree before this receipt was
`cb88a06a662757b2bbe4124d32de0b61f60c2e8d`.

All nine Make gates passed including 554 tests and the release build. The
staged CodeScene delta passed. The project environment lacked SlipCover, so an
offline uv overlay with SlipCover 1.1.0 repeated all 554 tests and measured
5,701 of 5,935 lines (96.06 percent). Branch coverage remains unverified.

The fresh hash-checked installation of wheel
`abbad1268b3b1916e8403da8e59ffffe0bf46c7754c250a2a90485f9aa941975` repeated the
discovery controls. Exact inventories were byte-stable, mixed locks returned
two, invalid options returned three and an internal failure returned four.
Coverage remained unverified in every response. The leased inputs511 directory
holds the peer receipts.

## Revision note 8

Hosted runs 52663395591 and 52663395662 and CodeScene passed for `67e0421`
against `f5ddcf2`. Review 8207516539 found no further gap in the planned
inventory milestone. The separate pre-merge checks requested stronger
behaviour, property, installed-command and dependency-boundary evidence.

Keep claim rules and tables together because they have one consumer and one
filename vocabulary. Reuse the installed wheel fixture and one Cargo project
fixture for unit and subprocess checks. Move serialization to the command edge,
inject descriptor opening and readability, and preserve the public diagnostic
vocabulary for configuration failures. Disclosing whether a private path exists
is unnecessary. Require duplicate paths to fail reconciliation even if their
set equals the declaration. Preserve exact status and JSON behaviour for
ordinary calls. No dependency or policy changes.

The legacy policy-ledger fixture rejected an unsupported schema before reaching
the type guard. Removing that guard initially survived. Retaining this fixture
and adding a schema-valid local ledger made the same mutation fail on the
missing targets attribute. Independent envelope and duplicate-path mutations
also failed their targeted tests. The exact-agreement scenario now reuses the
existing Cargo setup and shares its assertions with the transition test.

Tree `a09100b4e6ca5bcc7ea9b5b5304e76adb1dd6c88` passed the nine Make gates and
staged CodeScene. Both test runs passed 567 cases. SlipCover measured 5,874 of
6,112 lines (96.11 percent), without branch evidence. The revision uses 1,224
net code and fixture lines and 13 non-plan files.

Wheel SHA-256
`10c61a6dceda8d3bf17b8c9b54dcf48b3ad3c7c27399facc487895bcb4887595` matched all
29 source modules and repeated the isolated discovery controls. The installed
tests invoke the console script for exits zero, two and three. For exit four,
an isolated installed interpreter injects an internal failure at the traversal
boundary and invokes the same entry point. No production fault flag is needed.

## Revision note 9

Review 8208230620 found that the shorthand about nested manifests omitted the
ownership condition from the decision above. Keep the existing behaviour. Two
nested roots that use the same manifest family still need workspace evidence.
Explicit Cargo and uv pairs with disjoint owners can agree, but omitting the
nested uv declaration must report both files as unexpected. This only concerns
inventory, not workspace admission or execution coverage.

Exercise the backslash, root and configuration profile guards independently. No
new adapter or runtime dependency is needed. Retain the discovery command
protocol used by the shadow candidate.

Hosted runs 52666427654 and 52666427518 passed for `6228836`. The next
candidate retained the executable syntax trees of all four production modules.
Two shared diagnostic helpers removed duplication in the tests. The revision
uses 1,317 net code and fixture lines against `f5ddcf2`.

Tree `6ce2d11234f6aa2d246229ed195e47e4a0f3a63f` passed all nine Make gates and
staged CodeScene. Both test runs passed 575 cases. SlipCover measured 5,914 of
6,154 lines (96.10 percent). Branch coverage remains unverified. Five
independent mutations exposed lost separator, owner, profile, empty-root and
nested-family guards. The installed wheel with SHA-256
`71910021ab31eab959f20f05ab25371c77352b8e4d3164dbae69d204564fab46` matched all
29 source modules and repeated the previous command controls.

## Revision note 10

For
[review 8208703035](https://github.com/leynos/jobsworth/pull/82#issuecomment-8208703035),
verified successful
[lint and test](https://github.com/leynos/jobsworth/actions/runs/52670264144)
and
[action validation](https://github.com/leynos/jobsworth/actions/runs/52670264126)
runs for `3fdc93e` on `f5ddcf2`. CodeScene passed on that head. The difference
from the earlier locally qualified tree `6ce2d112` was 13 lines of plan
receipts only. Both 575-test logs and all five guard mutation logs were
rechecked. No approval or hosted result transfers to a new head.

The ordinary merge of Bun parent `823bd0d` into `3fdc93e` produced predicted
tree `bc8f0ace0797863e6dbad6a9d28792f7ba2344cd`. The two sides retained every
changed source and test byte. All three guides retained the parent text and the
exact discovery additions. The recovery bundle passed verification.

The merged tree passed all nine Make gates and staged CodeScene. Both test runs
passed 585 cases. SlipCover measured 6,013 of 6,256 lines (96.12 percent). No
branch coverage is claimed. The installed wheel with SHA-256
`4bb2779d1ba6c35f448563631b1c8188cbd840c326757cd224e670abc32453bc` matched all
29 source modules and reproduced the discovery controls. Exact inventory still
leaves coverage unverified. Profile admission and native execution remain
separate. Leased receipts are under `inputs511/merge-823bd0d`.

## Revision note 11

Checked review 8209432501 against the retained merge logs. On base
`823bd0d3509aa28d5016e4ae1e01e12eabab306a`, head
`5348f3b3952db34e090db9ef737c7feacf8faa11` passed lint and test run
`52673774954`, action validation run `52673774902` and CodeScene delta
`9117117`. Its tree `6ea45618656c88a89a55e43a6c4e1d1286089b95` differed from
the local qualification tree `bc8f0ace` only in this plan. Reproduce the
runtime and test IDs using `git rev-parse 5348f3b:jobsworth 5348f3b:tests`.
These are `421f34884480c99f3c633065b921d0fc653c3f4b` and
`f6462a6027a942c4df48b5e68d2f04d8bfd6939a`. Both 585-test runs, line counts,
wheel digest and module count match revision note 10.

The current testing check identified a missing command control. An exact Cargo
inventory plus one unrelated FIFO returned status 2, the sole diagnostic
`unsafe_entry` at `unrelated` and unchanged unverified coverage. The new
`test_traversal_only_gap` passed against production. Two separate in-memory
mutations failed that test. Dropping traversal lost the diagnostic and status.
Deriving status from reconciliation alone retained the diagnostic but returned
success.

Clarified optional adoption in the users' guide. The documentation warning
assumed releases 0.1.0 and 0.2.0. GitHub lists no releases. The style guide
requires a migration document between actual release endpoints. Keep the
local-store API guidance intact and defer naming the release until the release
owner establishes those endpoints.

The shared incomplete-inventory assertion now checks status and coverage for
both the unexpected lock and the FIFO. Both mutants still failed after this
extraction. All nine Make gates and staged CodeScene passed. Ordinary and
SlipCover runs passed 586 tests. SlipCover measured 6,027 of 6,270 lines (96.12
percent), with no branch measurement. The installed wheel matched the prior
digest and all 29 runtime modules. The qualification tree
`bc8c0f42fe706a8a0e9ccf62d735858b03664696` has the unchanged runtime subtree
and test subtree `d4b09e7a1ab457557841d0b5334571bd99b41a27`. Only this plan
changed after qualification. Net code and fixture size is 1,348 lines. Leased
logs are under `inputs511/command-gap`.

## Revision note 12

Checkpoint `39437f086d29ce54c2c713c8fbf66226168d435f` differs from the
qualified command control only in this plan. A trial merge of `242035a` passed
ordinary tests but failed to collect the Bun example under SlipCover. Both
workers failed to import the frozen runpy module. Saved the recovery bundle and
abandoned the trial merge. The repaired 4.1.3 parent
`90bb34d8c5406f05424e56087ea08e97f2e03382` changed only its plan and that
example test. Merged it into the checkpoint. Verified both guides and the
design as the complete parent texts plus the exact discovery additions. All 19
changed source and test files matched their respective branches.

Tree `49006f4daac56fceeaf15a40db00a364d1ba92c6` passed all nine Make gates and
staged CodeScene. Only this receipt changed afterwards. Verify the runtime and
test subtrees with `git rev-parse HEAD:jobsworth HEAD:tests` at the merge
commit. Expect `60efc8d5eef472fec3d6d075883c0c43cff8abe5` and
`875f47e2558add27690b85ba10da2dea90307f9a`. Ordinary and two-worker SlipCover
runs passed 595 tests. Raw XML included the virtual environment (50,417 of
95,940 lines overall). Counting only jobsworth, scripts and tests gave 6,127 of
6,371 lines. The pytest branch hook warned about its signature. Do not claim
branch coverage.

An early replay rejected a stale wheel on module mismatch. After rebuilding,
wheel `dd4cf2922203e4a4870de7edb496c1bce9f77a61f57365904bcf24a4a2ca68c6`
matched all 30 modules. Its installed command changed status from 0 to 2 on
adding the FIFO with only the expected diagnostic. Both traversal mutants still
failed independently. See leased logs in `inputs511/merge-90bb34d`.

## Revision note 13

Review 8210559286 assessed `c903cf0` on `90bb34d`. Verified lint and test run
52679695713, action validation 52679695743 and CodeScene delta 9117669 passed
at that head. Its only difference from qualification tree `49006f4` was the
plan receipt. The current review also requests stronger classification and
size-change controls. No release endpoint has been established since revision
note 11.

A denied sibling directory discarded the Cargo pair and an unclaimed uv.lock.
The command returned 2 but falsely listed the pair as missing. Six regression
cases failed before the repair, covering metadata, directory open and listing
failures both before and after the readable entries. A seventh failed when a
root listing stopped after yielding one lock.

Retain the existing walker and sorted result. Charge failed metadata checks
like any other entry. A failed descent contributes a path-specific diagnostic
and iteration continues at its parent. A failed root stream cannot resume, so
retain its known observations and mark the root incomplete. For any fixed set
of yielded entries the union of observations and gaps is independent of sibling
order. Entry or byte overflow still invalidates the entire prefix.

The active testing check requested explicit unsupported names, upper-case YAML
suffixes and a changed configuration size. The first removal of the pnpm
workspace marker survived because ordinary YAML was already unsupported.
Placing that marker in the workflow directory exposed the difference. Separate
removals of all eight markers, either suffix normalization and the size guard
now fail their respective tests.

Final tests reproduced all seven failures on the archived parent. The repaired
tree passed 614 tests both ordinarily and under SlipCover. Raw XML included the
virtual environment (50,475 of 96,030 lines). Repository coverage was 6,216 of
6,461 lines. The pytest branch hook warning persists. All Make gates and staged
CodeScene passed. The test adapter confines injected failures to the filesystem
module. Separate reduced-budget probes confirmed that failed metadata checks
still exhaust both traversal limits.

Compare the committed runtime and tests with qualification tree
`f665b0a94b98c5efda843e33fdd201ec2ad4a0ac` via the subtree IDs
`4f2a3db3ce4553d021cced86123a046094dc756a` and
`60db4fc677b2b76c220135ca97d804648925794d` respectively. Only the plan receipt
changed after qualification. Net code and fixture size is 1,528 lines in a
change spanning 14 non-plan files.

Installed wheel
`8c9f3346a952e754f5a46ff458de75e9dcd0a46656fa119e9ec767e131e8eb57` matched all
30 modules. With a real mode-zero child directory and a FIFO, the command
returned 2 with exactly the Cargo pair and uv.lock observed, an unexpected
lock, an unreadable child and an unsafe FIFO. Coverage remained unverified.
Leased logs are under `inputs511/review-8210559286`.

## Revision note 14

At `c08ef45`, lint and test run 52685610962, workflow validation 52685610498
and CodeScene delta 9118197 passed. The installed wheel from revision 13 lists
discovery and policy checking. The design now links to the local inventory
milestone and keeps the remaining commands proposed. The roadmap status for
3.1.1 came from predecessor `863699d`. This clarification leaves the roadmap
and runtime unchanged.

## Revision note 15

Merge the integrated Bun parent c896f69 from pull request 77 into e5a9449. The
merged tree 6925d54 preserves the discovery changes and adds the upstream
Python, npm and pnpm readers. Keep their admission rules separate from file
enumeration. The offline CPython 3.14.7 installation used a hash-locked export
and wheel `e97dc8c05b37ce36c6864765713b0a0f08d2a7a2881065875fe0a0aa38695360`.
All 39 modules matched. The installed discovery, Python, Bun and JavaScript
modules imported together. Inventory replay retained the missing Cargo lock,
unexpected Bun lock and invalid request diagnostics. Repeated matching
inventories produced identical bytes and still reported unverified coverage.

Project the downstream workflow from pull request 86 at 6ceef64 over this tree.
All 81 discovery cases passed on the initial 60424cb tree and again on 314685a,
projected from the formatted candidate using the actual common ancestor
c08ef45. Only the inherited documents differed. This preview leaves the
workflow pin and consumer checks untouched. The saved documentation check on
e5a9449 still flags three unchanged modules. Reassess that check against the
new head before merging.

At formatted tree `e3afdd0bbdd32a9260557c3492e2480cf5551b88`, all nine Make
gates passed. Both ordinary and instrumented runs passed 776 tests. SlipCover
recorded 7,850 of 8,167 measured lines including tests. Branch coverage remains
unverified. Only this receipt changed after qualification.

## Revision note 16

Compare the retained qualification tree e3afdd0 with the published commit
0dbada0. Only this plan differs. Both revisions have the same jobsworth subtree
`b9e0a175a825ad4dae490aa54b36129793d4ecad` and tests subtree
`4c49c89928a9016dff39807cf0f9250ee22fe474`. Reproduce the comparison from the
published commit with `git rev-parse 0dbada0:jobsworth 0dbada0:tests`. At that
commit, lint-test run 52698265420, act-validation run 52698265408 and CodeScene
delta 9119153 passed.

Integrate the public manifest tests from f342dd7. Update the scope of the entry
point test module to include the installed discovery protocol and standalone
domain import. The three inherited modules flagged in the prior documentation
check remain unchanged. No runtime or workflow pin changed.

At formatted tree `abd77c6e9886d4929965170567761106e097e1ee`, all nine Make
gates and CodeScene passed. Ordinary and instrumented runs each passed 782
cases. SlipCover measured 7,892 of 8,213 tracked lines including tests. Branch
coverage remains unverified. Only this receipt changed afterwards. The runtime
subtree remains identical to 0dbada0. The updated tests subtree is
`b8db2e50a5e50fbad3b78d830027a7642f65e6e2`.

## Revision note 17

The unit architecture check on 1237ed4 correctly identified that the bounded
configuration reader and the traversal adapter shared a module. Admission
already lived outside traversal. Move the descriptor primitives and bounded
reader into `discovery_io` and re-export the reader for existing callers. Do
not move file operations into the command. One immutable access object supplies
opens, listings and both metadata probes for each query. The opener and custom
probe arguments still work independently.

The test for distinct configuration failures failed before the diagnostic query
existed. Preserve three reasons internally and collapse them only for public
output. Replace process-wide listing and metadata patches with injected
operations. Existing tests already check descriptor flags. Supplement them with
snapshots of names, modes, sizes and bytes across both success and
disagreement, plus probe denial and isolation between successive queries.

All 79 focused discovery cases passed, as did focused Ruff and ty checks.
Against f342dd7 the change uses 1,661 code and fixture lines, 115 guide lines
and 15 non-plan files. No ceiling changed. The configuration and traversal
paths share one descriptor walker and the original size limit. No workflow,
policy or dependency change is included.

CodeScene flagged complexity nine in the generated boundary test. Separate the
construction of the repeated listing from the independent byte and count
oracle. All three property cases, focused Ruff and ty passed after the split.
Net code and fixture size is now 1,672 lines.

On CPython 3.14.7, an offline wheel from runtime tree
`825aa55ebdc026e383147dd4c6a839343bae4fe4` had SHA-256
`bd9c7b1c81249a7f2ccbdbadc95d5217cf8f934349e90464b06bdf6b92eca619`. Install the
locked, hash-checked runtime in a fresh environment before installing that
wheel offline without dependency resolution. All 40 modules matched the archive
and source. Importing the discovery domain alone did not load the new
descriptor module, the command, traversal or TOML adapter. The reader alias and
Python, Bun and JavaScript imports worked.

The installed diagnostic query distinguished three causes. Each CLI failure
returned the same private invalid-configuration result with status 3. Missing
and unexpected locks returned 2, matching inventories returned identical bytes
twice with status 0, and an injected internal failure returned 4. Every replay
preserved the tree and reported unverified coverage. Descriptor metadata denial
affected only the injected query. The leased receipts under
`inputs511/architecture-1237ed4` include the probe and verified manifest.

Both final runs passed 787 cases after separating listing setup from the
generated budget oracle. All nine Make gates passed. Staged CodeScene found no
issues. SlipCover measured 7,971 of 8,294 tracked lines including tests,
excluding the unmeasured vendored script. Branch coverage remains unverified.

## Integrate the Bun snapshot workflow

The new Bun guide section and discovery section both followed the same final
paragraph. Integrate 73842da into the discovery branch by retaining the
predecessor guide in full, then appending the discovery section. The common
prefix matched both sides byte for byte. The merge changes development
dependencies and tests but leaves every production module unchanged. Recheck
the installed candidate against the integrated lock before updating any caller.

Both integrated runs passed 789 tests and the snapshot. All Make gates passed
after spelling rejected a short revision in this plan. Only plan prose changed
after the standard test run. Staged CodeScene found no issues. SlipCover
measured 7,982 of 8,305 tracked lines including tests, excluding the unmeasured
vendored script. Branch coverage remains unverified.

Rebuilding with the integrated lock produced the identical wheel digest
`bd9c7b1c81249a7f2ccbdbadc95d5217cf8f934349e90464b06bdf6b92eca619`. The
isolated tests archive passed 79 discovery cases. Eight entry-point fixtures
failed setup because they build their own wheel and the archive contained only
tests. All eight passed from the full a7ee1a8 source archive.

## Revision note 18

The architecture review names the preceding revision. Its production modules
match d8f94cf. The reader previously raised a bare value error on a FIFO, an
oversized file or a changed length, so admission labelled each as a parse
failure. The two new regression cases failed before the typed reader error
existed. Preserve its value-error ancestry and empty message for existing
callers. Share one closed set of read reasons with admission. Expose the
specific reason to internal callers of the diagnostic query. Keep the public
inventory envelope unchanged because disclosing which private file check failed
would reveal authority information.

The command now imports its reader directly from the descriptor adapter. Keep
the traversal aliases and explicit opener override for compatibility. Document
precedence and check the aliases by identity. Closed entry kinds constrain
dispatch. The outer CLI must choose the error envelope when argument parsing
fails before a command runs.

All 88 focused discovery and entry-point cases passed, including installed
wheel replay, read-only descriptor checks and snapshot comparisons. Focused
Ruff and ty passed. Against 73842da the task uses 1,744 code and fixture lines,
15 non-plan files and no new dependencies. No limit changed.

Both runs passed 790 cases and one snapshot. All Make gates passed after
correcting the revision reference flagged by spelling. The correction only
affected documentation. Staged CodeScene found no issues. SlipCover measured
8,014 of 8,338 tracked lines including tests, excluding the unmeasured vendored
script. Branch coverage remains unverified. The CPython 3.14.7 wheel from
44dbbe6 matched all 40 modules. SHA-256 was
`713d6e47fd223a1a12f5f387cede780477f1984e40e466d4ad98dcacf24eb440`. Dependency
compatibility and all 80 installed discovery cases passed.
