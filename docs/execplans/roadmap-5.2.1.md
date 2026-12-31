# 5.2.1 Bind supplied Cargo metadata to an exact selection

Status: IN PROGRESS

Branch: `roadmap-5.2.1`

## Purpose / big picture

Give the ancestry predicate a complete graph or an explicit unknown result.
Keep task 5.2.1 unchecked pending task 2.1.2 and real capture integration.

## Constraints

Use pure Python 3.14. No subprocess, network, grants or scanner changes. Treat
opaque Cargo IDs as unique within one verified capture only.

## Tolerances (exception triggers)

Allow 1,800 net code lines for parser, records and tests, 160 net documentation
lines and zero configuration changes. Count additions minus deletions by
extension after staging with
`git diff --cached --numstat 560fa553 -- . ':!docs/execplans'`. Stop for scope
changes, new dependencies or a need to infer missing evidence.

## Risks

The bytes cannot prove invocation settings. Require an independent trusted
receipt describing the exact selection and digest. A missing receipt fails
closed. Null sources require an explicit local manifest identity.

## Progress

- [x] Reconcile design with graph and policy reviewers.
- [x] Implement the binding boundary.
- [x] Verify the binding boundary.
- [x] Record local evidence.
- [ ] Qualify the integrated capture after 2.1.2.

## Surprises & discoveries

The layout guide referenced by AGENTS.md is absent on this base. CodeGraph
found no existing Cargo graph abstraction.

## Decision log

Use opaque IDs and explicit leaf entries per Wyvern review. Expert review added
independent digest and selection checks, duplicate detection and agreement
between both Cargo edge representations.

## Outcomes & retrospective

All 145 tests passed on the revision 4 implementation. SlipCover measured 957
of 992 lines (96.47%). Branch coverage remains unverified. The new assertions
detected all nine mutations in disposable copies. Task 5.2.1 stays unchecked
until task 2.1.2 capture integration and consumer qualification are complete.

## Context and orientation

Start at docs/contents.md and docs/jobsworth-design.md section 6. Cargo
metadata format 1 contains package records, workspace membership and a resolved
graph. Only the trusted caller knows the selected roots and flags.

## Conformance basis

At 560fa553, docs/terms-of-reference.md names Axinite ancestry and
docs/adrs/adr-0001-scanner-and-policy-boundary.md allows Cargo evidence. The
design section above and docs/roadmap.md 5.2.1 require exact selection
(REQ-selection) and complete identity (REQ-identity). GAP-capture remains until
the audit caller supplies independently verified context.

## Verification plan

### Abstract model

Map a receipt, expected selection and bytes to unknown or a finite graph.

### Invariants and lemmas

Equality with the independently supplied selection prevents context drift.
Unique package and node keys with equal domains give one node per identity.
Test closure by comparing every root and edge with generated adjacency,
including cycles. Reject the entire graph on incomplete evidence.

### Axioms (trusted, not verified here)

The caller attests complete platform-filtered resolution, lock digest, feature
flags and exact package identities from the same input snapshot.

### Methods per obligation

Exercise REQ-selection with identical bytes and changed context. Mutate nodes,
roots, features and sources for REQ-identity. Permute package order with
Hypothesis. Verify leaf entries and source distinctions directly.

### Formal verification decision

Finite structural checks and mutation witnesses suffice for this adapter. The
independent traversal oracle belongs to task 5.2.2.

### Suggested BDD features

Bind a complete workspace and reject an incompatible selection.

## Plan of work

### EP-M1 Deliver a pure binding adapter

Add jobsworth/cargo_graph.py and tests under tests/. Document the internal
boundary in docs/developers-guide.md. Keep traversal separate.

## Milestones and plateaus

EP-M1 is independently testable with supplied bytes. Integration depends on
2.1.2 and remains outside this plateau.

## Concrete steps

From the repository root run `make fmt`, `make check-fmt`, `make lint`,
`make typecheck`, `make test`, `make markdownlint` and `make nixie` in order.

## Validation and acceptance

Require passing gates above and concrete unknown results for malformed metadata
and incompatible context. Record unavailable checks separately.

## Idempotence and recovery

Repeat checks on the same fixtures. Revert the isolated implementation commit
to remove this unused adapter without affecting existing gates.

## Artefacts and notes

Keep logs under /tmp with the jobsworth-metadata prefix.

## Interfaces and dependencies

The binder returns `CargoGraph` with frozen roots and read-only edges keyed by
Cargo ID, or `None` for unknown. Use standard library dependencies only.

## Revision note

Initial approved implementation scope follows the roadmap mandate.

The implementation now rejects non-standard JSON constants and repeated keys.
The first full run encountered an unrelated Hypothesis timing failure in
`test_refresh_converges` (323 ms then 51 ms against a 200 ms deadline). A later
full run passed unchanged timing settings. Test assertions now carry diagnostic
messages following the repository lint check.

Local formatting, lint, type checking and all 92 tests passed. SlipCover
measured 722 of 741 lines (97.44%). Its pytest hook could not activate branch
instrumentation, so branch coverage remains unverified. CodeScene found no
issues in the staged delta. Dependency auditing was not run locally. The pure
adapter remains separate from audit capture and consumer evidence.

## Revision 2. Expanded dependency evidence

Review of 593d8b1 found that the expanded edges omitted names and kinds.
Thirteen malformed records passed admission before the correction. Require each
edge to carry a nonblank alias, destination and at least one kind record. Check
every record before destination deduplication. Repeated aliases can therefore
share an ID without allowing a malformed later record through. Validate fields
required by the graph projection only. The caller still proves the platform
selection, feature flags, provenance and complete capture. Independent tests
now include two local roots sharing a leaf and a back edge. Exercise an offline
path-only Cargo workspace outside the repository as an additional format
witness. No consumer integration is claimed.

### Local verification of revision 2

The 78 focused cases and all 109 tests passed. Every Make gate for this change,
including the dependency audit, passed. The staged CodeScene check was clear.
SlipCover measured 822 of 841 lines (97.74%). Its pytest hook warning leaves
branch coverage unverified. The change against 560fa553 uses 773 net code and
feature lines and 31 guide lines.

Cargo 1.101.0 produced format 1 metadata from a disposable path-only workspace
using `--offline --locked --filter-platform x86_64-unknown-linux-gnu`. The two
selected roots shared a leaf. Normal and development edges formed a cycle. A
build edge used `cfg(unix)`. The lock digest was
`2eba1fbcd681d027e4f4785c79e0bb847b5dd545302b4ab0dd6e7239d7c64f26`. The default
and `--no-default-features` invocations produced identical bytes with digest
`873cb76967a5cb0c4f26283de017b7ff0fbecb56fcd1995ca33c717f907e5d6a`. Exchanging
invocation receipts still returned unknown. The `--all-features` invocation
activated one additional feature and produced
`a0a7800d43a15c5c76ac8e11ffb7b47edcff474194c3b89faf1176a007525a5b`. All three
matched independently constructed workspace identities and adjacency. The leased
`metadata-review` directory preserves the manifests, bytes and replay script.
This local format witness does not qualify consumer capture.

## Revision 3. Distinguish invocation choices from feature names

Review 8208790815 identified that the earlier offline replay encoded invocation
modes in a name set. Those strings could also be explicit feature names. Keep
requested names, two switch booleans and observed package activations separate.
Receipt equality must compare all three dimensions, including when identical
metadata results from different feature choices. Require booleans on both sides
because Python compares integer zero equal to false. Compare all sixteen
ordered pairs of flag combinations with the same literal names and bytes.
Replay the previous path-only captures without changing the bytes.

All 18 additional tests failed before the new interface and passed afterwards.
The 35 focused tests and all 127 repository tests passed. Replaying all three
revision 2 captures with empty explicit names and independent switch values
preserved the expected graphs. The default request still rejected the
no-default receipt despite identical bytes. The local Make gates and staged
CodeScene check passed. SlipCover measured 848 of 869 lines (97.58%). Its
branch hook remains unverified. The change against 560fa553 uses 815 code and
feature lines and 40 guide lines. The leased `metadata-modes` evidence refers
to the original `metadata-review` captures and the new replay script.

## Revision 4. Validate matching malformed evidence

Earlier negative cases could pass through receipt mismatch alone. Apply each
malformation to both the independent expectation and the supplied bytes, then
refresh the receipt. Confirm that canonical inputs remain admissible. Generate
graph projections with a shared leaf and cycles and compare with the original
adjacency. This tests binding only. Task 5.2.2 owns path traversal.

The previous 900-line limit left 85 lines. The owner authorizes doubling the
reached limit to 1,800. Reuse existing workspace fixtures and the receipt
constructor for matched inputs. Use Hypothesis to vary records instead of
storing a matrix of serialized documents. Use the existing public binder,
without a second parser or a second traversal oracle. Add no dependencies.

All 18 additional tests passed, including 100 examples for each of the three
generated properties. Nine independent changes in disposable copies triggered
the expected assertions. These rejected empty feature requests, omitted path
validation at either boundary, accepted blank package names, versions or
sources, admitted duplicate features, discarded adjacency or ignored unknown
dependency kinds. All 14 joint malformed identity cases detected the relevant
change. The leased `metadata-properties` directory holds the mutation driver,
output and gate logs.

All 145 tests passed. Local format, lint, type, audit, Markdown, Mermaid and
staged CodeScene checks passed. SlipCover reported 957 of 992 lines (96.47%).
Its pytest branch hook remained unavailable. The change against 560fa553 uses
992 code and feature lines and 48 guide and design lines. Hosted checks and
integrated capture remain separate.

## Revision 5. Verify read-only adjacency

Assessment 8210592774 identified a missing interface test at `90da053`. The
original candidate passed hosted checks.

- [Lint and tests](https://github.com/leynos/jobsworth/actions/runs/52679251767)
- [Validation](https://github.com/leynos/jobsworth/actions/runs/52679251725)
- [CodeScene](https://codescene.io/projects/89744/delta/results/9117634)

The module documentation assessment treated that head as a root commit. Its
parent was `7d38dea75af144264fbc74c7b1a074a1c4099123`, and the merge base was
`560fa5531d3811a729c886aab216474a6fc1c8cc`. The flagged package initializer had
the same blob at both ends of the pull request,
`320c568108680946dc13ffcd7609a094ff11b028`. GitHub also omitted it from the
eight changed files. Leave the unrelated scaffold unchanged.

Use the existing workspace fixture and require a bound root with a real
outgoing edge. Replacement and deletion must each raise `TypeError` and leave
the original adjacency intact. The focused test passed. An isolated pytest
process replaced `MappingProxyType` with `dict` in the binder. The same test
failed because replacement succeeded. No production code changed.

Tree `6993b0a6c23b494a878bcf878a54e2ee1c6fa031` passed formatting, lint, type
checking, 146 tests, audit, Markdown and Mermaid. Local SlipCover replayed 146
tests and covered 970 of 1,005 project lines in `jobsworth`, `tests` and
`scripts`. The unfiltered XML also included 297 virtual environment files. The
pytest hook warning leaves branch coverage unverified.

The release build initially lacked the Python build frontend. Supplying isolated
`build` 1.6.1 on `PYTHONPATH` for that command alone let `make build-release`
pass without changing dependencies. The wheel SHA-256 was
`196478ea682fa01f891474881961f5865bd1f674345b8bc830878db254b7e37b`. All three
installed modules in a fresh CPython 3.14.7 environment matched the archive and
source bytes. Only this plan changes after qualification. Hosted checks and
review remain separate.

## Formal review of 56be865

Review 5094743846 requests the trust and size contracts on each public record
and the binding function. Preserve the adapter signatures. For 5094743854 move
the shared workspace into test fixtures and inject the immutable bytes through
pytest. Separate ordinary binding helpers from the behaviour steps. For
5094743863 use PurePosixPath for generated paths and keep the parent segment in
the rejection witness. CodeGraph found the two other collected test modules
importing the step module. Reuse the existing workspace and receipt instead of
duplicating builders. The three Cargo modules passed 115 cases before editing.
Repeat those checks, verify the downstream merge trees and run the full gates.
Recover from 56be865.

The immutable module-scoped fixture now supplies the original document. The
first edit shadowed the receipt builder with a local variable. Renaming that
variable restored all 115 focused cases. Vulture then identified an unused step
function. Registering it explicitly with pytest-bdd retained the fixture and
restored the gate without a suppression. The staged diff against 560fa553 uses
1,150 code and feature lines and 48 guide lines.

Tree `2caa7ac822463197a6af8635f4bc98e83ecca64d` passed staged CodeScene and all
nine Make gates with 146 tests. Wheel SHA-256
`0e8e1662ba12f6d2bcb2c45161d086bf94fa6da8d424bcf5202d708f2b8fd3e3` matched all
three installed modules on fresh CPython 3.14.7. Enumerating evaluated
annotations hit the existing type-only Mapping import. Checking the dataclass
fields instead verified the structured attribute documentation and the binder's
parameters.

The downstream graph alias and appended ancestry case need manual integration
in #68. Disposable overlays kept the alias, adopted the fixture and imported
the public source identity. The focused Cargo and ancestry suites passed 123
cases on d195988 and 213 on cd87a6a. Neither downstream branch changed.

Earlier instrumentation attempts used incorrect options or the wrong
interpreter. The corrected CPython 3.14.7 serial run passed 146 tests.
SlipCover 1.1.0 recorded 993 of 1,028 lines in 13 tracked files including
tests. The pytest branch hook warning leaves branch coverage unverified. Only
this receipt changes after the tested tree.

### Integrate landed policy validation, 30 December 2026

Merge main at 1eee26a into cb3e299 without rewriting the graph branch. Both
branches had appended a section to the developer guide. Preserve the landed
policy admission section followed by the Cargo binding section. The design
merge retains the Cargo adapter under section 6. The seven implementation and
test files match cb3e299 byte for byte. Against landed main they add 1,150
lines including the feature file. The two guides add 48 lines. Requalify the
combined tree because policy validation changes the installed wheel and the
test suite. No consumer graph, capture or release is claimed.

### Review 6556354412, 30 December 2026

The accepted ADR and the installed package require CPython 3.14. Retain its
exception syntax. The disconnected extra node and invalid requested features
were genuine test omissions. Removing the key-set comparison from a disposable
copy failed the extra-node test. Removing only the feature loop failed the
empty, whitespace and integer controls. The original passed all four.

Expose fixed binding reasons without changing the existing unknown result. A
new test initially failed to import the absent diagnostic query. Reuse the
existing context checks and graph builder, isolate strict JSON decoding, and
map every rejection to unknown in the original API. The diagnostic query
accepts the same arguments and returns a graph or one of six strings. Never
treat a nonempty reason as success. All 120 focused cases passed. The earlier
1,150-line count describes the integration before these review changes.

### Combined qualification, 30 December 2026

Commit `4b246f64f05645d3598cc4f8a0e8575b1af37c79` on main `1eee26a` has tree
`2bbcb49006590afbb21b5609fdd21a5cf4f92f38`. Local formatting, format checks,
lint, type checking, tests, audit, Markdown, spelling and Nixie passed. The
`make nixie` transcript lists 22 Markdown inputs and ends with all diagrams
validated successfully. Staged CodeScene reported no issues. Both the ordinary
and SlipCover runs passed 466 tests. Instrumentation covered 2,346 of 2,440
measured lines in 24 tracked files including tests. This excludes the virtual
environment and does not establish branch coverage. Hosted CI run 52695922624
and Act Validation run 52695922627 passed.

Build the wheel with `uv build --wheel --offline`. Export locked runtime
requirements without development tools or the project, install offline with
hash checks in a fresh CPython 3.14.7 environment and install the wheel with
`--no-deps`. The wheel SHA-256 was
`f341c937a314c3afd6cd02842a1c3a3ffff914e9f28aa9aeec511701184f8f10`. All ten
installed Python modules matched both archive and source. Package compatibility
and installed CLI help passed.

An isolated interpreter loaded the supplied workspace fixture outside the
checkout. Both queries agreed on the graph, selected roots, source twins, empty
leaves and read-only adjacency. Missing capture, selection mismatch, changed
bytes, blank feature, malformed JSON and a disconnected extra node each
produced their distinct diagnostic. All six returned unknown through
`bind_metadata`. The leased `69-wheel-4b246f6` evidence contains the probe,
checksums and gate transcripts. This local wheel remains unpublished.

### Lifecycle integration, 30 December 2026

The new base is main 1cf1732. Both guide edits appended to the same original
bytes. Keeping the main text followed by the Cargo section retained both
contracts. The first combined run passed 502 tests but measured 2,583 of 2,691
tracked lines, below the line floor. The revised diagnostic table now checks
both public queries for every reason. The precedence test combines malformed
JSON with a missing capture, a different platform or a stale digest. None may
fall through to parsing.

Tree `6d7233313523f2abf2892fe4935bdc30a99763c6` passed all nine Make gates
including Nixie, staged CodeScene and 503 tests twice. Excluding untracked
environment files, SlipCover measured 2,598 of 2,702 lines including tests. The
vendored gate was absent. Branch coverage remains unverified. Only this receipt
changed after the full run.

The unpublished wheel from the first combined tree has SHA-256
`388e847589f8ea4931b769c4303aa70acaa4c52de22a399d7431341989e60327`. All eleven
modules matched the installed files and final source. The offline CPython
3.14.7 installation passed dependency checks and CLI help. The read-only graph,
source twins and all six diagnostic and compatibility cases passed again. This
verifies supplied observations only.

### Domain separation, 30 December 2026

The architecture review at `dfc857c` found that importing a graph record also
loaded the capture decoder. Move the four existing records and graph invariants
to `cargo_domain`. Preserve the original class objects through imports in
`cargo_graph`. Keep digest, text, path and JSON validation at the adapter. The
caller must enforce the byte limit before either query. No new decoder, record
hierarchy or dependencies are needed.

For a typed selection and unique decoded package IDs, compare the exact
identities and adjacency keys, check workspace membership and reject any edge
outside those keys. Snapshot the adapter dictionary before exposing a read-only
view. A new test mutates that dictionary after construction and then checks
rejection of an extra node with no expected identity.

The focused suite passed 122 cases. In CPython 3.14 with `-I -S`, importing the
domain alone loaded none of `cargo_graph`, `cargo_json`, `json`, `hashlib` or
`pathlib`. The four original imports returned the very same classes. Two
disposable downstream previews moved the existing ancestry alias into the
domain in place of its graph declaration. Cargo and ancestry tests passed at
`0a84d7a` (129) and `ffadc52` (223). Those previews do not qualify a merged
downstream branch.

Count this change against the integrated base `1cf1732`, which excludes the
inherited policy and lifecycle work. The original task limits still apply.
Reuse the existing selection checks for early diagnostics and final graph
validation.

CodeScene flagged the combined selection and graph check. Separate workspace
admission from identity comparison. Keep the node inventory and destination
closure check private to graph construction, with no second representation.

All nine Make gates passed after extracting the inventory closure check. Staged
CodeScene reported no issues. Both runs passed 504 cases. SlipCover measured
2,625 of 2,729 tracked lines including tests, excluding the unmeasured vendored
script. Branch coverage remains unverified.

An offline CPython 3.14.7 installation from 362f97c matched all 12 modules. The
unpublished wheel SHA-256 was
`613d8ba0098e194634ba81c2ef1b8596707701014e447c0589963bded7d891dd`. All 122
archived Cargo cases and the dependency compatibility check passed.

### Permanent installed boundary check, 30 December 2026

Assessment 8214250368 could not resolve the local wheel source through GitHub.
The source `362f97cec045581c61e0af57ed1769bebf8710e4` is a Git tree, not a
published commit. Comparing it with commit
`f842d232c204e8ff5a476005ee48111b6297835e` using `git diff --numstat` showed
just ten added lines in this plan. Both use package tree
`d33475d7d95f570d61d062a48bf67eba1502375e` and test tree
`da0477d9530eda1ce5360a2574f40a25fddb3403`. The wheel evidence therefore covers
the same package and the same original 122 Cargo cases.

Reuse the installed wheel fixture and bounded Cuprum runner in
`tests/test_policy_entrypoint.py`. A fresh interpreter with `-I -S` loads only
its installed package directory in addition to the isolated standard library.
Check the domain imports before importing the adapter and require the four
class objects to match by identity. This also permits the shared ancestry graph
alias. All four installed tests passed. A separate archive probe accepted both
the unmodified package and downstream tree
`8922e53726bf840734d8d249ed1883575d6fe3d6`. Adding a hashing import or
replacing the adapter's capture class each failed the corresponding check. The
archive probes substituted the extracted package directory for the wheel
directory. They supplement the installed test.

Both runs passed 505 tests. All nine Make gates and staged CodeScene passed.
SlipCover measured 2,630 of 2,734 tracked lines including tests, excluding the
unmeasured vendored script. Branch coverage remains unverified. Only the
installed entry-point tests and this plan changed.

### Deep metadata decoding control

The saved Testing (Overall) row requested a control for decoder recursion.
Reuse the binding reason table and a matching digest so earlier checks cannot
hide parser failures. A balanced array with 10,000 levels decoded on CPython
3.14.7 and correctly failed schema validation. An incomplete array with 100,000
opening delimiters instead reached the recursion guard. In an isolated archive,
removing only the recursion handler caused the test to raise `RecursionError`.
The unmodified binder returned no graph and the fixed `malformed_json` reason.
This test adds two lines with no runtime changes. Against the landed
predecessor 1cf17324, the totals are 1,363 code and fixture lines, 74
documentation lines and no configuration changes.

Tree 8ff2e4c4 passed the sequential Make gates, release build and staged
CodeScene. Both runs passed 505 tests. SlipCover measured 2,632 of 2,736
tracked lines with the existing rewrite warning and missing vendored script.
The wheel retained the SHA-256 digest recorded above. All twelve installed
modules matched and all 122 Cargo cases passed, including the new input in the
existing diagnostic table.

### Selection checks at the domain boundary

The
[architecture review](https://github.com/leynos/jobsworth/pull/69#issuecomment-8185293585)
at `dec92d5` found a remaining gap after `f842d23` moved graph closure and
workspace checks into the domain. The earlier separation and the subsequent
request for import isolation are recorded in
[assessment 8214250368](https://github.com/leynos/jobsworth/pull/69#issuecomment-8214250368).
Commit `b4d94a0` added the installed isolation and class identity test. Commit
`dec92d5` covered the separate JSON recursion concern.

Given a closed graph and identical package records, changing only a selection
fact to a malformed value must prevent publication. Three direct tests for a
non-hexadecimal digest, blank platform and blank feature failed before repair.
Move those checks into the same domain operation used to admit both receipt
contexts. Raise `CargoBindingError` on invalid context, workspace or inventory.
Decode JSON separately so schema failures cannot be mistaken for malformed
JSON. Keep the existing public failure reasons.

The focused Cargo and installed isolation run passed 126 cases. Focused Ruff
and ty checks passed. Reuse the selection fixture and the graph snapshot
pattern, remove the adapter validator and keep one context rule set. Relative to
`1cf1732` this uses 1,425 net code and fixture lines, 79 documentation lines
and no configuration changes.

CodeScene flagged a complex context check. Isolate the canonical digest
predicate and apply one non-blank rule to the platform and feature labels. Tree
`fc55d7dc596d33aa44547e367d85d96e5e97565e` passed the sequential gates, release
build and staged CodeScene without findings. Both runs passed 508 tests.
SlipCover measured 2,656 of 2,760 tracked lines with the existing rewrite
warning. The fresh CPython 3.14.7 installation matched all 12 module digests
and passed 125 Cargo cases. The wheel SHA-256 was
`04e768b2b36ae312219ef9d94695568aec86524c6ff8d26692b327783a256523`.

## Explain the supplied metadata API on 30 December 2026

The refreshed review of `c65a816` requested module relationships and consumer
guidance. Use the actual domain operation `require_context`, which replaced
`admits_context`. Explain the independent capture, caller byte limit, unknown
result and six stable diagnostics. Link to the developer contract for the
detailed field rules. This pre-release library adds no invocation or stored
data migration. No release or tag establishes a version transition.

The existing 79 guide lines leave one line under the previous ceiling. Under
the owner's standing instruction double that ceiling from 80 to 160. Reuse the
existing API section in the developer guide by reference. Keep the compact
diagnostic list in the users' guide, without duplicating implementation code, a
second example workspace or a new document. The test documentation names the
existing fixture. No executable statement, dependency or schema changes.

Review 6559723402 requested matching receipt and selection controls for the
digest syntax. Reuse the valid Cargo metadata and receipt factory, changing
only the lock digest. Each case must return `invalid_context` and no graph. All
70 binding tests passed. In a disposable copy admitting uppercase letters
failed one new case. Allowing arbitrary lengths failed both length cases. This
brings the cumulative change to 1,447 code and feature lines and 103 guide
lines relative to `1cf1732`.

Tree `dbd76bf736c3b8417ea56b5d9a98d6e93ab17e8f` passed the sequential local
gates, release build and staged CodeScene. Both runs passed 511 tests.
SlipCover measured 2,663 of 2,767 tracked lines with the existing rewrite
warning. All 12 installed modules matched and 128 Cargo cases passed against
the fresh CPython 3.14.7 installation. The wheel SHA-256 was
`b7f70edf5168b49ef1a71714bd7f303e81296ea98996f0d03b15e2855fb9e38b`.

## Runtime graph annotations

Assessment 8220055978 identified a public annotation that only static tools
could resolve. On CPython 3.14, calling `typing.get_type_hints(CargoGraph)`
raised `NameError` for `cabc`. The new regression reproduced the failure. Bind
the existing edge mapping type once at module import. This retains the same
mapping contract and immutable projection and needs no lint exemption. Verify
the concrete hint through the public class in the installed wheel. Reverting
the change restores the introspection failure without changing any stored data.

Tree `2e6db954b6105537cf4ec34c70bae1f5df982cc5` passed the sequential gates,
release build and staged CodeScene. Both runs passed 512 tests. SlipCover
measured 2,671 of 2,774 tracked lines with the existing rewrite warning. All 12
installed modules matched. All 129 Cargo tests passed on CPython 3.14.7,
including resolution of the lazy alias. The wheel SHA-256 was
`5600208ae08aeede6af740bd5b914e87d6580942974523775a4aa3cf5eabd405`.

## Integration after the authority and scope landings

Main advanced to `67179a1` with authority acquisition (#66) and exact scopes
(#67). The merge conflicted in two places. The developers' guide keeps the
Cargo binding section and both landed sections. `tests/conftest.py` keeps the
landed authority fixtures and adds the module-scoped `cargo_metadata` fixture.
The production modules are byte-identical to `2202e6f`.

This change is the first Cargo dependency of the local audit slice in
[issue 117](https://github.com/leynos/jobsworth/issues/117). The lock binding
from #79 builds on it directly, without the ancestry predicate from #68.
