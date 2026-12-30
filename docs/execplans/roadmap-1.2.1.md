# Implement strict policy document validation (1.2.1)

Status is LOCALLY QUALIFIED for permanent diagnostic and boundary controls
under the owner's standing execution authorization. The lead owns hosted
qualification and PR lifecycle. Branch is `roadmap-1.2.1`. Roadmap task is
1.2.1.

## Purpose and context

At the comparison base Jobsworth exposes a scaffold greeting. Maintainers need
to reject malformed configuration and exception ledgers before any policy is
trusted. `jobsworth policy check FILE...` will validate TOML documents and emit
stable JSON diagnostics without scanning. Exit zero means structurally valid
policy. Exit three means invalid policy. This does not authorize a grant.

CodeGraph's module summary found no existing policy implementation. The
existing wheel includes `jobsworth/`. Cyclopts is a development dependency and
must become a locked runtime dependency for the installed CLI. Standard library
TOML decoding and explicit pure validators establish the document boundary.
Locked Packaging and semantic-version parsers admit exact ecosystem versions.
No comparable implementation ExecPlan exists in the scaffold.

## Conformance basis

Baseline is main `560fa5531d3811a729c886aab216474a6fc1c8cc`. Terms of reference
G1 and G3 require accountable and bounded acceptance. Design revision 0.3
sections 3–5 define document fields and exact selectors. The implemented schema
elaboration is recorded in design revision 0.4. ADR 0001 fixes Python 3.14 and
the scanner boundary. Roadmap 1.2.1 maps to milestones M1 and M2 below. This
task does not implement scanning or authority resolution. No accepted ADR
changes are needed.

## Constraints

Keep validation pure behind a TOML/CLI adapter. Reject unknown nested fields,
wrong types, missing required fields, unsupported versions, duplicate IDs and
empty selectors. Never echo untrusted values or TOML parser excerpts into
public diagnostics. Do not execute document content or resolve remote policy.
Drafts are valid documents and grant nothing. Do not adopt lifetime ceilings.
Each code file may contain at most 400 lines. Preserve independent dependency
work.

## Tolerances (exception triggers)

Compare against baseline with `git diff --numstat 560fa553` and classify Python
source/tests as code, manifest/lock hunks as configuration, and prose as
documentation. Count additions minus deletions separately. Limits are 4,150
code lines, 150 configuration lines and 200 documentation lines, across 20
non-plan files. ExecPlan files are excluded from all these limits. These
budgets cover explicit validators, CLI, finite negative cases and BDD
witnesses. Exceeding any limit requires escalation before further edits.

## Risks

The design now records exact central repository and group selector arrays.
Validation cannot prove source identity or scanner coverage. Future profiles
require qualification. Temporal ordering belongs to task 1.2.2 and is
deliberately unevaluated here.

## Milestones

M1 commits this reviewed plan after Markdown gates and pushes a checkpoint. M2
introduces failing tests, implements validation and the installed CLI, updates
guides and schema details, then passes sequential full repository gates and
installed-wheel checks before committing and pushing. Recovery is a new
corrective commit. No existing deployed policy format needs migration.

## Verification plan

The representation relation maps TOML tables to version-one validated policy
records. Invariant V1 requires every admitted field and selector to be known,
nonempty and correctly typed. V2 requires unique namespace-qualified IDs. V3
requires timezone-aware timestamps and exact file digests. TOML parsing is a
standard-library axiom, exercised through duplicate-key and malformed input
cases. Named pytest cases cover valid config, package/file ledgers and each
scope, then one-field negative controls for every rejection class. A generated
unknown-field test demonstrates nested-field closure. An end-to-end subprocess
runs the wheel CLI from outside the repository. No formal proof is claimed.

Proposed `tests/features/policy_check.feature` specifies the observable CLI.

```gherkin
Feature: Validate policy before use
  Scenario: Invalid fields cannot enter policy
    Given a ledger with an unknown field
    When policy check validates the ledger
    Then the exit status is three
    And diagnostics identify the field location without its value
```

Run focused pytest before production changes to observe missing behaviour, then
after implementation. Run `make fmt`, `make check-fmt`, `make lint`,
`make typecheck`, `make test`, `make audit`, `make markdownlint` and
`make nixie` sequentially through the scrutineer, preserving logs in `/tmp`.
Each gate must exit zero. Build and install a wheel in a fresh environment and
validate a valid and invalid document. Tests witness valid states before
negative mutations, so rejecting every document cannot satisfy acceptance.

## Progress

- [x] 2026-12-29 reconciled baseline, roadmap and design.
- [x] 2026-12-29 policy and verification reviewers identified scope boundaries.
- [x] M1 plan checkpoint gated and pushed.
- [x] 2026-12-29 M2 red evidence, implementation, full gates and wheel evidence.
- [x] 2026-12-29 qualify the hosted coverage repair with contractual tests.
- [x] 2026-12-29 repair domain boundaries, names and hosts; qualify all guards.
- [x] 2026-12-29 qualify permanent exact diagnostic and package/DNS controls.
- [x] Revisions 36–37 cover metadata, closed choices and CLI diagnostics.
- [x] Revisions 38–39 address formal review and propagated diagnostics.
- [x] Revisions 40–41 cover scope boundaries and private exception details.
- [x] Revision 42 checks closed tables, identity vocabularies and versions.
- [x] Revision 43 verifies digest, pin, rule, grant and target identities.

## Surprises & discoveries

`docs/repository-layout.md` referenced by AGENTS.md is absent. The design has
no exact central scope schema. This plan documents the chosen field shapes.

## Decision log

Use immutable domain models, a dedicated TOML adapter, established version
parsers and Cyclopts at the boundary. Central index cross-file/group resolution
stays in 3.1.1. Qualified IDs are namespace plus ID. Consumer config has no
document_type in the design example, so classify it by the absence of that
ledger discriminator.

## Outcomes & retrospective

Task 1.2.1 implements strict structural validation, static safe diagnostics,
cross-document qualified-ID uniqueness and the installed Cyclopts command.
Temporal eligibility remains assigned to 1.2.2. Source validation is pure and
the CLI performs filesystem reads at its adapter boundary. The review repair
uses 2,618 net code lines, 150 configuration lines and 174 documentation lines
across 20 non-plan files against main 560fa553. No Python file exceeds 400
lines. Earlier receipts below retain their exact historical candidates. The
original 900-line estimate and later 1,100-line ceiling were revised by the
owner through 1,650, 1,900 and 1,950 to 2,075. Revision 36 applied the owner's
standing doubling rule to reach the current limit of 4,150.

Initial `qualified3` receipts show passing formatting, full lint, type
checking, 80 tests, dependency audit, Markdown/spelling, Mermaid and release
build. All four changed Python files score 10.00 in CodeScene, and the staged
delta reports no issues. Logs use `/tmp/*-jobsworth-policy121-qualified3.out`.
The earlier Red receipt is `/tmp/red-jobsworth-policy-121.out`.

The actual Make-built candidate wheel has SHA-256
`0b376ba099f189fbd8f4d1fc80af05d255746d391831270fd113738608262a43`. It was
installed with the runtime lock constraints on CPython 3.14.7. Running from
`/tmp` with Python path overrides removed imports Jobsworth from the fresh
environment's `site-packages`. Help exits zero. Valid configuration exits zero
and emits the following response.

```json
{"diagnostics": [], "schema_version": 1, "valid": true}
```

Changing only the schema version to a boolean exits three and emits this static
diagnostic, with empty stderr.

```json
{
  "diagnostics": [{
    "code": "unsupported_schema",
    "document": 0,
    "location": "/schema_version"
  }],
  "schema_version": 1,
  "valid": false
}
```

The bounded wheel receipt is `/tmp/wheel-jobsworth-policy121-qualified3.out`.
Build tooling uses locked development dependency `build` 1.6.1 and isolated
Hatchling 1.33.0. This qualifies the local candidate wheel. The lead records
publication, hosted checks, review and merge receipts separately.

Revision 1 on 2026-12-29 establishes the reviewed task boundary and tests.

Revision 2 records reviewer clarifications. V3 admits ISO-8601 offset
timestamps with at most six fractional digits, rejecting greater precision
instead of rounding. It checks SHA-256 lexical representation, leaving all
temporal ordering to 1.2.2. Schema versions must be integers, excluding
booleans.

CLI stdout is one JSON object with `schema_version`, `valid`, and
`diagnostics`. Each diagnostic has an integer `document` position, a
schema-owned `location` and static `code`, sorted by those fields. Arbitrary
keys and values are never printed. Known fields may identify a location. Stderr
is reserved for CLI usage errors. Repeated namespace and ID pairs across
supplied ledgers fail. Namespaces and IDs use ASCII letters, digits, dot,
underscore and hyphen.

Consumer fields are exactly the section 3 example. Authority modes are live,
pinned and local-only. Target IDs, paths, inputs, profiles and capabilities are
mandatory. Ledgers use the section 4 fields. All records, including draft and
withdrawn, require the same metadata. Scope kind is local, global, repository
or group. Local requires target_paths and profiles. Repository requires
repositories. Group requires groups. Central target_paths/profiles are optional
restrictions, and every present array must be nonempty. Only central-exceptions
accepts central scopes. Subject types are package and file. Package fields are
ecosystem, name, source and versions. File fields are path and content_digest.
Match contains identifier and subject. Empty selectors are invalid. Central
index cross-file resolution remains deferred.

M1 runs `make fmt`, `make check-fmt`, `make markdownlint` and `make nixie`
sequentially. The BDD text above will be an executable pytest-bdd scenario. The
focused Red test must fail with missing policy validation import on the
scaffold before production files are introduced. No prior implementation-plan
budget history was found during orientation.

Revision 3 on 2026-12-29 records M1 passing all four gates and pushed checkpoint
`6670b8ee`. M2 observed Red through a missing policy-module import
(`/tmp/red-jobsworth-policy-121.out`) before implementation. Thirty focused
unit and BDD cases now pass (`/tmp/green-jobsworth-policy-121.out`). Native
TOML datetimes are explicitly rejected because the parser can truncate
submicrosecond digits. Quoted offset timestamps retain the exact admission
contract. Full gates and installed-wheel acceptance remain pending.

Revision 4 records lead negative-control review. Authority is mandatory, with
explicit local-only mode containing only `mode`; live/pinned require all Git
selector fields. Category must agree with package/file subject. File paths
cannot be `.`, rule IDs cannot have an empty Checkov suffix, repository scopes
use canonical host/owner/repository identity, and wildcard versions fail.
Offset hours/minutes are checked before datetime parsing to prevent its
normalization of malformed offsets. Recursion errors from deeply nested TOML
produce static parser diagnostics. These are structural refinements consistent
with design sections 3–5. Full gates remain pending.

Revision 5 records 46 passing focused unit, property and executable BDD tests.
Ruff and interrogate passed before the final lead refinements. Pylint found
seven empty-sequence comparisons in tests, now simplified. Pure field
validation lives in `jobsworth/policy_values.py`, keeping document composition
and field contracts readable and under the 400-line file limit. Pinned
configuration refs require full lowercase Git object IDs. File selectors reject
`.` and metadata rejects control characters. Full gates remain pending.

Revision 6 records owner approval to raise the code limit from 900 to 1,100 net
lines for CLI failure handling, regression tests and mandatory lint fixes.
Configuration and documentation limits remain unchanged. The original estimate
missed the installed runtime failure envelope and detailed DF12 test diagnostic
requirements. Consolidated ledger mutation cases recover space without dropping
negative controls. Code accounting includes all new Python modules, tests and
feature specifications against baseline, excluding this ExecPlan. Record final
counts at acceptance. The CLI sanitizes unexpected command execution errors to
status four. Cyclopts invocation syntax errors retain its usage behaviour.

Revision 7 records clean Ruff, interrogate, Pylint, DF12 Python lint,
Ambrleaks, Skylos and Vulture checks. The duplication detector flagged only a
shared import block with the existing documentation-refresh tests. Use qualified
`hypothesis.given` to distinguish property generation from the BDD `given`
decorator and avoid the duplicate import pattern. No duplication suppression or
lint rule waiver was introduced. Remaining gates and wheel checks are pending.

Revision 8 records Vulture evidence for qualified BDD registrations. It marked
`policy_check_exit`, `invalid_policy_status` and `safe_policy_diagnostic` as
unused after decorator qualification. Register `@bdd.when` and `@bdd.then`
alongside the existing pytest-BDD decorator entries. Function bodies remain
checked, and no function-name suppression is added. This reflects the runtime
registration mechanism demonstrated by the executable feature test.

Revision 9 records all sequential code gates passing in run m2m, including 79
tests, full lint, type checking and dependency audit. Markdown syntax passed;
the spelling gate found one US spelling in this plan, now corrected. Nixie,
installed-wheel acceptance and final documentation gates remain pending.

Revision 10 records passing documentation and Mermaid gates. The release Make
target failed because `build` was absent from the scaffold's development
requirements. Owner direction includes the development-only `build` dependency
and its locked transitive requirements within this task's configuration budget,
because installed-wheel delivery is an explicit acceptance criterion. Runtime
dependencies remain limited to Cyclopts and its locked runtime requirements.
The changed lockfile requires fresh sequential gates before acceptance.

Revision 11 records CodeScene's thirteen new complexity/readability findings.
Passing Make gates and the installed-wheel replay did not clear these findings.
Separate scope and subject field admission from record composition, authority
from target inventories, and metadata from selector validation. Canonical path
validation now compares PurePosixPath's normalized representation, still
rejecting parent traversal and backslashes. The timestamp grammar admits only
explicit valid UTC offsets before datetime conversion, so its awareness follows
from that grammar and the standard-library parser contract. UTC conversion
still rejects overflow. All 49 focused tests pass after these changes. The
previous wheel digest remains historical evidence and will be rebuilt after
this source revision is qualified.

Revision 12 records all four changed Python files at CodeScene health 10.00
with no warnings. The remaining aggregate issue was repeated lexical grammar
checking. The shared `matching_text` helper removes that repeated decision and
diagnostic construction. Its expressions are defined by implementation call
sites, and policy cannot supply expressions. Scope composition remains with
records and ledgers. Pure field admission retains exact subject identities.
CodeGraph found no existing equivalent grammar helper. Final Make, wheel and
staged CodeScene delta evidence remain pending for this source revision.

Revision 13 records local completion with final Make, installed-wheel and
CodeScene receipts. The roadmap marks only 1.2.1 as implemented with local
acceptance evidence. Publication and hosted review remain the lead's work.

Revision 14 records PR 64 run 52456392183 failing the shared coverage ratchet.
At pinned shared-actions revision `872f59f53717b5bebe8e24b2f4a7496b089a939a`,
line coverage may fall by at most one percentage point from 97.04. The gate
compares two-decimal percentages, giving a 96.04 floor. Local characterization
reproduces 858 covered lines of 898, or 95.55 percent. The combined line/branch
JSON percentage is a different metric. SlipCover 1.1.0 warns about pytest's
branch-rewriting signature in both CI and the local replay; preserve that
limitation. Additional tests exercise unreadable policy inputs, interruption
priority, valid and invalid withdrawal references, forbidden central
withdrawals, metadata types and canonical paths. The implementation and all
coverage settings remain unchanged. The repair must fit the remaining 39 net
code lines under the approved 1,100 ceiling.

Revision 15 records the faithful project-environment coverage replay after the
37-line test-only repair. All 88 tests pass. XML reports 892 covered lines of
917, or 97.27 percent, above the 96.04 floor. The prior 95.55 percent was
reproduced before edits. Fifteen previously missed production lines are now
exercised. Raw reports are `/tmp/jobsworth-coverage-after.json` and
`/tmp/jobsworth-coverage-after.xml`. Both retain the SlipCover pytest hook
warning. No coverage baseline, source scope, skips or required checks changed.
Final sequential Make gates and CodeScene qualification remain pending before
publication of the repair commit.

Revision 16 records all sequential repair gates passing with 88 tests,
CodeScene scores of 10.00 on all four Python files, and no staged delta issues.
The repair adds 37 net code lines, reaching 1,098 of the approved 1,100
ceiling. Gate logs use `/tmp/*-jobsworth-pr64repair.out`. Production code,
runtime requirements and the qualified wheel are unchanged. The final repair
commit omits a CI-skip marker so hosted qualification can assess the new
candidate.

Revision note, 2026-12-29. The owner raised the net code ceiling from 1,100 to
1,650 lines for schema review repairs and CLI regression tests. Current usage
is 1,098 lines. The non-plan file limit rises from 12 to 18. Other limits
remain unchanged. Resume implementation and requalify the revised candidate.

Revision 17 records review repairs under the owner-approved 1,650 code-line and
18-file limits. The former 1,100-line ceiling remains historical accounting.
Review identified wildcard versions admitted as exact selectors and oversized
TOML integers escaping the parser boundary. The Red receipt
`/tmp/pr64-schema-red.out` reproduces both wildcard variants and the integer
failure. Immutable domain records now sit behind a dedicated TOML adapter.
`decode_document` returns a typed configuration or ledger and `check_documents`
returns static diagnostics. Established Packaging and semantic-version parsers
provide explicit ecosystem grammars as locked runtime dependencies. No unknown
ecosystem receives a fallback grammar.

Independent generated timestamp cases exposed normalization of hour 24. The
lexical grammar now rejects it before datetime parsing. Focused replay passes
77 cases, including exact diagnostic oracles, valid and invalid BDD scenarios,
authority declarations and complementary subject/category rejection. New
offline installed-wheel tests build and install into a fresh environment and
invoke help, valid policy and invalid policy outside the source tree. Shared
TOML witnesses move to declarative fixture files within the separate
configuration budget without dropping cases. Full gates, coverage and current
wheel evidence remain pending. Earlier wheel hashes and acceptance counts above
describe their exact historical candidates. No release version has been
selected for this repair. The release-scoped migration-guide requirement does
not justify inventing a version or claiming publication. Existing refinements
and current guidance remain recorded here and in the design. Exact JSON
assertions cover the small CLI contract directly, making snapshots redundant.

Revision 18 records lint remediation without suppressions. The installed-wheel
runner now uses the adopted Cuprum 0.2.0b2 executable catalogue with a replaced
clean environment and a 180-second deadline. Cuprum is a locked development
requirement for qualification, not an application runtime dependency. A shared
validated match constructor replaces duplicate file/package assembly. The
single-caller text-normalization wrapper is inlined into the existing text
validator, preserving admission checks and its documented contract. Timestamp
properties now generate invalid minutes, seconds and offset components as well
as hours. Final formatted accounting and full gates remain pending.

Revision 19 records passing sequential `make fmt`, `make check-fmt`,
`make lint`, `make typecheck`, `make test` (135 passed), `make audit`,
`make markdownlint`, `make nixie` and `make build-release`. Logs use the suffix
`-jobsworth-final4.out`. All seven admitted ecosystem spellings have real
version-parser witnesses, including PyPA prereleases and Go's leading `v`.
Unknown ecosystem rejection has an exact static-code assertion. The established
field-table validator now defaults to a root location and no optional fields,
removing the redundant required-only wrapper. No suppression was introduced.
The current Make-built wheel has SHA-256
`c282eef4d3e908f42c802d17892bee00df6c12e09c09cc12efccbb3fe3cc924d`. Automated
offline installation verifies help, valid policy and safe invalid policy from
outside the checkout. The first coverage attempt found a stale qualification
environment missing newly locked requirements. Refresh that environment and
preserve the failed attempt as setup evidence. Coverage and CodeScene remain
pending before publication.

Revision 20 records final local acceptance after the control-character
simplification. The previous predicate checked exactly Unicode category `Cc`.
The equivalent C0/C1 range grammar preserves that contract with less branching.
Both U+0001 and U+0085 rejection witnesses remain. No additional Unicode
categories were rejected. All sequential Make gates pass, including 136 tests,
dependency audit, Markdown/spelling, Mermaid and actual release build. Logs use
`/tmp/*-jobsworth-csfix.out`. SlipCover 1.1.0 XML reports 1,284 covered lines
of 1,320, or 97.272727 percent, above the 96.04 floor. The pytest branch-hook
activation warning remains explicit. Raw XML is
`/tmp/jobsworth-coverage-csfix.xml`. No baseline, coverage scope, required
check or skip was changed.

All eight checked Python files score 10.00 in CodeScene and staged delta
reports no issues. Receipts are `/tmp/cs-check-jobsworth-csfix2.out` and
`/tmp/cs-delta-staged-jobsworth-csfix2.out`. The final Make-built wheel has
SHA-256 `c6a74c1495e8769ef09f51df33dea5175850155d8e69c774e7786a243db998be`. The
offline installed-wheel tests verify help, valid policy and safe invalid policy
outside the checkout. Final accounting is 1,650 net code lines, 108
configuration lines, 97 documentation lines and 18 non-plan files against main
560fa553. Every code file remains below 400 lines. These receipts qualify the
local candidate. Hosted review, CI, merge and descendant stack integration
remain the lead's responsibilities. No scanner qualification or consumer
migration is claimed by this task.

Revision 21 records hosted runs 52521114169 and 52521114046 failing the
installed-wheel fixture. Both logs show packaging 26.3 missing from the
runner's uv runtime cache during the offline dependency-resolving install.
Local warm-cache qualification did not establish that prerequisite. The repair
explicitly provisions the complete exported runtime lock with retained hashes
and `--require-hashes`, then installs the built wheel offline with `--no-deps`.
`uv pip check` verifies wheel metadata against that installed dependency set.
There is no network fallback or skipped test. Dependency provisioning is the
named index-using setup step. Build backend cache qualification remains
separate. Reproduce the old missing-runtime-cache failure, then validate the
new preparation from the same empty runtime cache before publication. Final
full gates and exact accounting remain pending.

Revision 22 records successful cold-runtime qualification. The empty-cache
negative control fails the old offline installation because Cyclopts is the
first uncached dependency, confirming the same mechanism as the hosted
Packaging failure. No selective cache seeding was used to force a package name.
The revised fixture itself starts with a new disposable runtime cache on each
invocation. Explicit hash-verified provisioning succeeds, followed by offline
wheel installation and a successful metadata consistency check. The focused
three installed-wheel cases and all 136 repository tests pass.

All sequential Make gates and release build pass. Logs use
`/tmp/*-jobsworth-coldtest.out`. SlipCover XML reports 1,279 covered lines of
1,315, or 97.262357 percent, above the 96.04 floor. The existing pytest
branch-hook warning remains. All eight CodeScene files score 10.00 and staged
delta has no issues. Final accounting is 1,645 code lines, 108 configuration
lines, 101 documentation lines and 18 non-plan files. Production code and
requirements did not change. The rebuilt wheel retains SHA-256
`c6a74c1495e8769ef09f51df33dea5175850155d8e69c774e7786a243db998be`. The
owner-controlled hosted requalification remains pending publication of this
repair. No checks, tests or cache-miss failures were hidden or skipped.

Revision 23 records explicit owner approval to raise the code ceiling from
1,650 to 1,900 net lines and the non-plan file ceiling from 18 to 20. The
configuration and documentation ceilings remain 150 and 200. Current published
usage is 1,645 code lines across 18 files. This exception covers the confirmed
canonical-name and DNS-label gaps, Authority and Configuration construction
invariants, removal of vendor parser dependencies and diagnostic provenance
from the domain, direct-domain and missing scope-matrix tests, and module-level
explanations. No lifecycle representation or accepted ADR changes are included.

The pure domain will expose static violations with logical field coordinates.
Adapters map those coordinates to existing JSON pointers and diagnostic codes.
Authority owns mode-dependent presence and pinned full-object-ID constraints.
Configuration owns nonempty inventory and unique target IDs. A concrete match
adapter owns ecosystem grammars and established third-party parsers. Canonical
names remain ecosystem-specific, including Cargo's private-source name grammar
rather than crates.io-only publishing restrictions. Module documentation and
user/developer guidance will name these boundaries. Preserve all earlier
negative controls and add direct construction, scope-authority, invalid name
and host-label cases. Independently disable each relevant guard in a disposable
copy and observe the corresponding negative control fail. Full Make gates, raw
DF12 lint, CodeScene, coverage and current wheel qualification are required
before the final repair is committed and pushed.

Revision 24 records the independent Red characterization at e43c241. Pinned
branch refs, empty Configuration inventories, a Cargo `***` name and a
repository with an empty hostname label were admitted. The probe log is
`/tmp/jobsworth-pr64-domain-red.out`. Its second label is imprecise: the actual
expression passed `targets=()` to Configuration; the local exception path
itself is valid. The new constructors and field codecs reject those inputs.
Lexical admission stays in adapters; semantic constructor errors use logical
coordinates and become existing pointer diagnostics at the boundary. The domain
now imports only the standard library. The bounded test artisan added missing
scope and direct-construction controls. Existing mutation rows and the new
scope matrix move to a declarative fixture without dropping cases. The first
focused replay passes 123 cases and finds a diagnostic mismatch for an absolute
Go module path. Empty path elements now produce `invalid_name`, matching other
malformed-name cases. Full qualification remains pending.

Revision 25 records owner approval to raise the code ceiling from 1,900 to
1,950 net lines while retaining the 20-file limit and the 150/200 configuration
and documentation ceilings. At the trigger, code used 1,898 lines. Focused
behaviour passes all 124 cases and the domain imports under `python -S` without
external parsers. Raw DF12 requires a match dispatch and CodeScene identifies
constructor and module complexity. Source edits paused before the exception.
The approved repair separates pinned-reference validation, exact text admission
and PyPA-name parsing into meaningful pure functions. No rule or coverage
suppression is authorized. The final exception class is `PolicyViolationError`,
following the enforced Error suffix convention.

Revision 26 records local completion of the domain-boundary repair. Authority,
Configuration, Scope and Ledger constructors own their semantic invariants. The
domain imports under `python -S` without vendor parsers. Concrete codecs retain
exact name spelling and validate ecosystem names and DNS host labels. Static
logical fields become JSON pointers only at the adapter boundary.
Pinned-reference validation remains directly in the constructor: extracting an
otherwise unneeded helper produced dead-code diagnostics, so the final explicit
branch avoids that helper without suppressing a rule.

All ten independently disabled guards are killed by selected negative controls
in disposable copies. The primary domain source digest remains unchanged. The
matrix covers scope exclusions and required selectors, ledger direction, three
authority guards, empty and duplicate inventories, names and hostnames. Raw
matrix and individual failures are retained in the leased evidence area.

Sequential formatting, checks, full lint including raw DF12, type checking,
audit, Markdown/spelling, Mermaid and release build pass. All ten CodeScene
files score 10.00 without warnings. The default 24-worker test run encounters
an existing docs-refresh Hypothesis wall-clock deadline on shared storage; its
failure and retry logs remain retained. Six workers on shared storage pass 158
tests, but an independent replay reproduces the timing sensitivity. A private
mode-0700 `/dev/shm` directory used only for disposable test temporary files
passes the unchanged six-worker suite (158 tests in 6.47 seconds) and coverage
suite (158 tests in 5.81 seconds). Build outputs remain on disk. No workers,
deadline, test, coverage scope or required check was weakened.

SlipCover XML reports 1,426 of 1,477 lines, or 96.547055 percent, above the
96.04 floor. The existing pytest branch-hook warning remains visible. Raw
receipts use `/tmp/*-jobsworth-boundary9*` and are copied into leased scratch.
The Make-built wheel has SHA-256
`a9ebc5388665a07d7554c6035de2a0ffcd8710af5ba418abc40e64c2bad44a6f`.
Fresh-runtime tests retain hash-verified provisioning, offline wheel install
and installed metadata consistency checks. Final usage is 1,939 code lines
(including the BDD feature), 150 configuration lines, 139 prose lines and 20
non-plan files. Hosted qualification and stack integration remain with the
lead; this receipt makes no scanner or consumer-adoption claim.

Revision 27 investigates review assessment 8190014921 against published
62c74b2. Disposable, offline `cargo metadata --no-deps` manifests using Cargo
1.101.0 reject `123crate`, `-crate`, `1` and `123`, while accepting `_crate`,
`Private_Name`, `µname` and `name-123`. No package was installed, built or run.
The raw version, command, names, statuses and native errors are retained as
`domain-boundary-repair/cargo-name-probe.json`. Add the two missing rejection
controls and valid underscore/hyphen witnesses before changing the codec.

The renewed architecture warning correctly identifies representation choices:
timestamp text and qualified withdrawal strings remain validated by the codec,
while direct domain construction does not enforce those lexical contracts.
Changing Grant timestamp types and Ledger withdrawal types is a public API
migration affecting the downstream lifecycle/composition stack. It requires
coordinated approval and does not fit the remaining 11-code-line tolerance. The
supported Match vocabulary/required identity constructor proposal has the same
remaining-budget constraint. Report those limits to the lead rather than
silently changing the model. Correct the inaccurate primitive-module summary
and clarify that cross-ledger uniqueness is relative to the supplied seen set.
Do not invent a release version or a migration between unpublished versions.

Cargo's Unicode continuation rule also admits combining marks, zero-width
non-joiner and zero-width joiner. Independent manifests reject leading joiners
and a superscript-digit start; Roman numeral and private-case starts are valid.
The codec checks the first identifier character separately and maps only
hyphens and continuation joiners to underscores during identifier validation.
It retains the original name byte-for-byte. The corpus does not prove Unicode
table equivalence across all Cargo and Python versions; profile qualification
must bind those toolchain versions. Native results are retained in
`cargo-xid-probe.json` and `cargo-joiner-probe.json` beside the first probe.

The focused Red test admits both newly forbidden starts: two failures and 23
passes, recorded in `/tmp/cargo-name-red.out`. Six new parameter witnesses
include starts, continuation marks/joiners and a retained private-source name.
Forecast after formatting is 1,949 code lines, 150 configuration lines and 20
non-plan files. The renewed Testing finding identifies valid missing exact
oracles and boundary witnesses. A disposable validation replay confirms all 26
mutation pairs yield a static diagnostic and deeply nested arrays raise native
RecursionError before the decoder emits exactly `(0, "/", "invalid_toml")`. Raw
results are `exact-oracle-assessment.json`. Adding every requested witness
cannot fit the remaining one-code-line allowance; the lead is informed before
any further scope increase. Cargo and documentation qualification proceeds
independently. No direct-constructor representation change is included.

Revision 28 records successful Cargo repair qualification: all sequential Make
gates and release build pass, with 164 tests under the unchanged six-worker
private test-TMPDIR configuration. SlipCover XML reports 1,428 of 1,479 lines,
or 96.551724 percent; the branch-hook warning remains visible. All ten
CodeScene files score 10.00. Raw DF12 lint scores 10.00 and duplication passes.
Logs use `/tmp/*-jobsworth-cargo-repair.out`; XML is
`/tmp/jobsworth-coverage-cargo-repair.xml`. The rebuilt wheel SHA-256 is
`13a64550f5023584bab7182d2587f727ec102f7f4e6373c65e3d9a07696d08e2`. Formatted
accounting is exactly 1,950 code lines, 150 configuration lines, 141 prose
lines and 20 non-plan files. The user's guide also explains exit four without
inventing a release version. Additional Testing findings remain reported for a
scope decision; this receipt qualifies the Cargo repair rather than claiming
those missing regression tests have been implemented.

Revision 29 records the independent mutation finding and its repair. Removing
Cargo's first-character check fails two cases. Removing continuation checking
initially passes all 27 name cases, demonstrating a missing oracle. Retain the
original `***` witness and add `name***` through the same declarative parameter
row. Both guard removals now fail selected tests in disposable copies. The
production codec digest remains unchanged; initial surviving-mutant and final
killed-mutant receipts are retained separately.

The final candidate passes all sequential Make gates, 165 tests and the release
build. Raw DF12 lint and duplication pass, and all ten CodeScene files remain
10.00. Logs use `/tmp/*-jobsworth-cargo-fix.out`. SlipCover reports 1,455 of
1,506 lines, or 96.613546 percent, in `/tmp/jobsworth-coverage-cargo-fix.xml`.
The parameter generator makes 27 more source positions in the parameter table
executable; coverage scope and tools are unchanged, and the preceding 96.551724
percent receipt also clears the 96.04 floor. The branch-hook warning remains
retained. The final wheel digest remains
`13a64550f5023584bab7182d2587f727ec102f7f4e6373c65e3d9a07696d08e2`. Usage
remains exactly 1,950/150/141 lines and 20 non-plan files. Additional Testing
gaps remain reported; publication does not claim their completion.

Revision 30 addresses the verified Go defect independently of the pending
larger Testing preview. Offline Go 1.26.10, with proxy, sum database and
workspaces disabled and local toolchain selected, rejects `-example/pkg` as a
leading dash. It accepts `example/pkg`, `example/-pkg` and a case-preserving
remote module path. No dependency was downloaded, built or installed. The raw
`go list -m -json` receipts and current policy's incorrect admission are
retained in `domain-boundary-repair/go-path-probe.json`.

The lead authorizes this minimal repair within the existing 1,950-line ceiling.
A concise supplied-set uniqueness docstring recovers three code lines without
changing its contract. Add one invalid and two valid local Go controls, keeping
all prior cases. Before the one-line grammar repair, the focused test must fail
for the leading-dash input alone. Afterwards, full gates and an independent
removed-guard control must pass. Forecast is exactly 1,950 code lines, 150
configuration lines and 20 files. The larger preview and typed-model changes
remain unapplied pending their separate budget and compatibility decisions.

Revision 31 records final Go qualification. The focused Red has one failure and
30 passes. The repaired candidate passes all sequential Make gates, 168 tests
with six workers and private test TMPDIR, and `build-release`. SlipCover XML
reports 1,458 of 1,509 lines, or 96.620278 percent, above the 96.04 floor. The
branch-hook warning remains retained. All ten CodeScene files score 10.00; raw
DF12 lint scores 10.00 and duplication passes. Gate logs use
`/tmp/*-jobsworth-go-dash*.out`; XML is `/tmp/jobsworth-coverage-go-dash2.xml`.
The rebuilt wheel SHA-256 is
`a47cfa5d865c5d4e2814133086c662674cc3df4298f11bd139a8d37a6c0b481c`.

Removing only the Go leading-dash grammar in a disposable copy fails the
specified negative case; import origin is verified and the primary source hash
is unchanged. Raw receipts are `/tmp/jobsworth-go-mutant/leading-dash.out` and
`/tmp/jobsworth-go-mutant-matrix.out`. All existing controls remain. Code usage
is exactly 1,950 lines, configuration 150 lines and the non-plan file count 20.
The larger precise-oracle preview is still unapplied pending its own budget;
this repair does not claim those outstanding tests are complete.

Revision 32 records owner approval to raise the code ceiling from 1,950 to
2,075 net lines for permanent diagnostic, package and DNS boundary controls.
The 20-file, 150-configuration-line and 200-prose-line ceilings remain. The
current published base is 5ef975c, with exactly 1,950 code lines. Reconcile the
preview against that base; retain the Go repair, its three controls and the
concise supplied-set contract. No runtime, public API, typed representation or
release-version change is included.

Every fixture mutation must identify one field exactly and assert its static
code and pointer, rather than merely some failure. Isolate owner and reviewer
control characters. Retain all original mutations and add independent reviewer
cases without increasing fixture lines. Commit native RecursionError and exact
structural-diagnostic regression, npm-family leading/reserved-name controls, Go
reserved extensions, and the 63/64-label and 253/254-host boundaries with valid
witnesses. Independently disable each relevant guard and corrupt a static
reason/pointer to prove those oracles fail. Run focused admission, sequential
full gates, raw CodeScene/DF12, coverage and installed-wheel qualification. The
earlier disposable replay is characterization, not permanent coverage.

Revision 33 records permanent control qualification against 5ef975c. All
runtime, manifest and lockfile bytes are unchanged. Reconciliation retains all
Cargo and Go cases. Each of 28 fixture rows identifies exactly one field and
asserts its exact diagnostic reason and pointer. Owner and reviewer
control-character cases are independent. Keeping each mutation on its own row
and compacting the literal opening and separator preserves 67 fixture lines.
The focused suite passes 149 tests; the full suite passes 190.

All sequential Make gates, including the fresh installed-wheel checks and
release build, pass. CodeScene scores all ten checked files 10.00, staged delta
reports no issues, and raw DF12 lint scores 10.00 with duplication passing.
Gate logs follow
`/tmp/ACTION-5037cf71-fb6c-475d-bd22-0e13fb571487-roadmap-1.2.1.out`. SlipCover
XML `/tmp/jobsworth-coverage-rev60.xml` reports 1,484 of 1,539 lines, or
96.426251 percent, above the 96.04 floor. The branch-hook warning remains
visible. Tests retain six workers and a private mode-0700 test TMPDIR on
`/dev/shm`; no build output is placed there and the temporary directory is
removed. No deadline, coverage scope, baseline or required gate changes.

Eight independent single mutations are killed by selected tests in disposable
copies: npm leading characters, npm reserved names, DNS label length, DNS total
length, Go reserved prefixes before extensions, parser recursion normalization,
static diagnostic reason and static diagnostic pointer. Every replacement
occurs once, copied import origins are verified, and primary source hashes stay
unchanged. No collection error is credited as a kill. Matrix and raw failures
are `/tmp/jobsworth-pr64-diagnostic-mutants/matrix.tsv` and adjacent logs. The
reason and pointer failures demonstrate that an unrelated rejection can no
longer satisfy the mutation oracle. All owned copies are removed after exit.

Final accounting is 1,995 net code lines, 150 configuration lines, 141 prose
lines and 20 non-plan files; all Python files stay below 400 lines. The wheel
retains SHA-256
`a47cfa5d865c5d4e2814133086c662674cc3df4298f11bd139a8d37a6c0b481c`, consistent
with unchanged runtime bytes. The earlier permanent-test gaps are now addressed
rather than represented only by disposable probes. Hosted qualification, review
equilibrium and descendant integration remain with the lead. No release version
or typed public API migration is introduced.

## Revision 34. Scoped npm package starts

The native offline oracle in npm 10.9.9 (`validate-npm-package-name` 6.0.2)
rejects `@scope/.pkg` for both legacy and new packages. It accepts both
`@scope/_pkg` and `@.scope/pkg`. Reproduce with
`NODE_PATH=$(npm root -g)/npm/node_modules node` and evaluate
`require("validate-npm-package-name")("@scope/.pkg")`. A leading period is
forbidden at the package boundary even after a valid scope. Preserve the
existing legacy alphabet and scope spelling.

The three new negative rows for npm, pnpm and Bun failed before repair (48
passed). After repair all 51 package identity cases pass, including the two
positive witnesses. Each rejection checks the exact diagnostic and pointer. Run
`uv run --locked pytest tests/test_policy_properties.py` with
`-k test_package_name_identity` to replay. Revert this repair commit to restore
the previous grammar if the native contract changes.

The differential probe combined scopes `scope`, `.scope`, `_scope`, `Scope` and
`-scope` with package components `pkg`, `.pkg`, `_pkg`, `pkg.name`, `pkg_`,
`LegacyPkg`, `-pkg`, `.` and `..`. All 45 results agreed with the native
`validForOldPackages` output (30 accepted, 15 rejected).

All sequential Make gates passed with 195 tests including three installed CLI
scenarios. SlipCover measured 1,488 of 1,543 lines (96.44%) with the same file
set as revision 33. Branch instrumentation remains unverified. The staged
CodeScene delta is clear and all ten Python files scored 10.00. The rebuilt
wheel matches the eight runtime modules byte for byte. Its SHA-256 is
`f27dddf3aa3e4eef49ad726c33ac8434f2586eee9b3f5c0104a4a25ec7ed4a44`. Raw logs use
`/tmp/*-jobsworth-roadmap-1.2.1-npm.out` and
`/tmp/jobsworth-coverage-npm64-omit.xml`. Totals are 1,998 net code lines, 150
configuration lines and 143 documentation lines in 20 non-plan files.

Coverage scope matters. The 17-file comparison above uses SlipCover 1.1.0 with
`--branch --xml --omit '.venv/*'`. No tracked path is excluded. Without the
virtual environment exclusion, installed dependencies contribute to the 41,883
of 83,985 result (49.87%). The separate `--source jobsworth,scripts,tests`
experiment counts the unexecuted vendored `scripts/uv_gate.py` too, yielding
1,488 of 1,956 (76.07%). Only the first scope matches the preceding local
receipt. Hosted checks remain separate.

## Revision 35. Exact configuration rejection witnesses

Each supplied configuration mutation must produce exactly one diagnostic at
document zero, with the expected location and reason. A TOML literal keeps the
backslash path distinct from a backspace escape. Both live and pinned
authorities exercise each bad path and both repository whitespace boundaries.
Version and source tests now require the exact rejection pair, including
`empty_selector` for the empty version list.

All 43 focused cases passed on the unchanged implementation. In disposable
copies, removing the target path, profile, capability and input checks failed
four, one, one and one cases respectively. Removing authority path validation
failed four cases. Removing text padding validation failed four more. Replacing
the versions pointer in its three validation paths and the source pointer in a
separate run each failed all 28 ecosystem cases. The driver asserted the copied
package origin before running pytest. All eight runs exited 1 with the expected
failure counts. Revert this test commit to restore the previous test scope
without changing the shipped wheel.

All sequential Make gates passed with 210 tests. The rebuilt wheel retains the
revision 34 digest. The same 17-file SlipCover scope measured 1,530 of 1,587
lines (96.41%). Branch instrumentation remains unverified. All ten CodeScene
scores were 10.00 with a clear staged delta. Logs use
`/tmp/*-jobsworth-config64-rev35.out` and
`/tmp/jobsworth-coverage-config64-rev35.xml`. Totals are 2,066 code lines, 150
configuration lines and 143 documentation lines in 20 non-plan files.

## Revision 36. Metadata and document shape controls

Assessment 8202570520 identified missing field-specific checks. At 2,066 code
lines the previous 2,075 limit leaves nine lines. Apply the owner's standing
doubling authorization to 4,150 before edits. Retain 20 non-plan files, 150
configuration lines and 200 prose lines. This is a ceiling. Limit work to tests
on the existing public validation boundary. Reuse the admitted ledger,
parametrization and diagnostic tuple assertions. Add no new fixture file,
parser, runtime API, dependency, helper module or duplicate validation
implementation. Check guards by mutating disposable imports and preserving
primary hashes. Keep the existing wheel unchanged.

The shared ledger witness now supplies invalid calendar and missing offset
cases for both later timestamps. Empty text and an escaped control character
exercise every requested metadata field. Empty withdrawal components report
`expected_nonempty_text`, embedded spaces report `invalid_field`, and the
second duplicate document reports `duplicate_id` at `/exceptions`. Non-table
scopes and non-array exceptions report their container locations. The targeted
run passed 17 cases, including the strengthened duplicate test.

The first duplication check identified two similar assertion blocks. One
test-local assertion now checks all three groups through `check_documents`. The
duplication gate passed without an exception. Eleven disposable changes failed
their targeted assertions. Bypassing each of five metadata fields and each of
two withdrawal components failed two cases each. Weakening each container
diagnostic and altering the duplicate document index or location failed one
case each. The driver verified copied imports and unchanged runtime hashes. The
leased rev36 directory holds the driver and raw logs.

All sequential Make gates passed with 226 tests on two workers. The release
wheel retained the revision 34 digest and all eight packaged modules matched
source bytes. Both Pylint runs scored 10.00. The staged CodeScene delta was
clear. SlipCover 1.1.0 measured 1,575 of 1,629 lines (96.69%) on the prior
scope. Branch coverage remains unverified. Final accounting against 560fa553 is
2,141 net code lines, 150 configuration lines and 143 prose lines in 20
non-plan files. Only two existing test modules and the plan changed. The lead
owns hosted checks, review and delivery.

## Revision 37. Closed choices and complete CLI diagnostics

Assessment 8203538123 confirms the revision 36 controls. The remaining cases
need exact ledger discriminator and CLI list assertions. Reuse the single-field
replacement and exact diagnostic checks across document type, subject type,
scope kind, state and category. Compare an unsupported string, empty string and
integer for each with exactly one error. Check the whole response for missing
and unreadable documents and a mixed sequence with independent schema failure
between two unreadable inputs. Rename the offset test to state its actual
acceptance check. No fixture or runtime edits.

The first DF12 run flagged large inline literals. One shared test oracle now
generates the exact response from ordered location and code pairs. All 29
focused cases passed. Removing unreadable filtering failed three cases.
Filtering all errors after any unreadable document failed the mixed case.
Changing the missing document index failed one. Admitting the unknown ledger or
subject type and changing each of the three other discriminator diagnostics
failed one case per mutation. The leased rev37 directory holds the disposable
driver, copied import checks and all eight failures.

All sequential Make gates passed with 242 tests on two workers. Both Pylint
passes scored 10.00. Staged CodeScene was clear. The wheel digest remained
unchanged. SlipCover measured 1,603 of 1,655 lines (96.86%). Branch coverage
remains unverified. Totals against 560fa553 are 2,203 code lines, 150
configuration lines and 143 prose lines in 20 non-plan files. The lead owns
hosted qualification and reassessment.

## Revision 38, formal review

The guide marks lifecycle evaluation as planned for task 1.2.2. Public command,
admission and decoder docstrings describe inputs and failure contracts. The
installed-wheel helper now uses pathlib containment for PATH entries. No
runtime validator was added or copied. The dependency rule in
`.rules/python-pyproject.md` requires exact or bounded requirements. Bound the
three minimum-only declarations below their next major releases. Offline
resolution changed only three metadata specifiers and preserved the locked
versions and hashes. The change fits all existing limits.

CodeScene flagged repeated parameter documentation and command complexity.
Describe array-specific validation and isolate file reading in a private CLI
helper. It preserves unreadable document positions for the existing decoder.
NumPy Notes describe propagated errors. Explicit SystemExit retains status
three and the same JSON output. No second decoder or output path is needed.

All Make gates including the release build passed, with 242 tests and a clear
staged CodeScene delta. The first coverage run hit a documentation refresh
deadline (562 ms then 38 ms on the same input). Fresh temporary storage
preserved the deadline and all 242 tests passed. SlipCover measured 1,606 of
1,658 lines (96.86%). Branch instrumentation remains unverified. Wheel
`103c2179e66311d5d4c8d85c30b6c2f78cc67c07a198512c9b11d318797ba2b3` matched all
module bytes. Its metadata admits the locked versions and excludes the next
major versions. Hosted review remains separate.

## Revision 39, propagated diagnostics

Formal follow-up on 409123a identified two public validators whose delegated
failure contracts were implicit, a missing pointer parameter description, and a
verbose private text-validator docstring. Document delegated failures in NumPy
Notes so they remain distinct from direct raises. Keep the helper summary
concise subject to the enforced documentation rules. Verify the executable
syntax trees are unchanged and run the complete local gates.

CodeGraph confirmed that both validators delegate their rejection paths. The
exact reviewed source and this revision have identical executable syntax trees
after removing docstrings. The one-line private helper alone failed Ruff's
required return and exception documentation checks. Its single summary now
carries only the minimum required Returns and Raises sections. No dependencies,
runtime statements or diagnostic fields changed. Against 560fa553 the totals
are 2,365 net code and feature lines, 150 configuration lines and 145 guide
lines across 20 non-plan files.

All local Make gates and staged CodeScene passed. Both one-worker runs passed
242 tests. SlipCover measured 1,606 of 1,658 lines (96.86 percent). Branch
coverage remains unverified. The rebuilt wheel matched the source module bytes
and retained dependency bounds. Its SHA-256 is
`880894d61ca01485221116159810693215170dab9a94fa05217e69d72f9c199c`. Hosted
verification remains separate.

## Revision 40. Scope boundaries and failure categories

The formal review of dbd47ee requested path and pin boundary witnesses and a
bounded operational diagnostic. Reuse the valid ledger and configuration
fixtures, the installed command matrix and the existing exception test. Check
both adjacent lengths for each accepted object identifier width. Reject four
noncanonical scope paths at the exact selector pointer. Admit a valid document
only with an empty diagnostic list and check the usage heading.

The stderr assertion failed on the unchanged CLI. Emit only the name of a fixed
built-in category, since an arbitrary subclass name can contain private text.
Keep the existing JSON and exit status unchanged. Verify interruption remains
silent. The first 16 focused cases passed after repair. Add the I/O category
witness and run all gates before publication.

All nine Make gates and staged CodeScene passed. The one-worker Make run passed
254 tests. Two supplemental instrumented runs hit the unchanged 200 ms
documentation refresh deadline. The first enumerated all sources including the
vendored gate (1,628 of 2,127 lines). The final serial replay passed all 254
tests with the same deadline, covering 1,628 of 1,681 lines in 17 tracked
files. Branch coverage remains unverified. Disabling path validation failed all
four new scope cases. The wheel matched all eight modules. Three private
exception subclasses produced the exact JSON, fixed categories and exit four.
Wheel SHA-256 is
`702046c2253bfa8f954a2f54f0e3d6e4f460424b30851c40bb801d4986ff64ec`.

Totals against 560fa553 are 2,402 code and feature lines, 150 configuration
lines and 147 documentation lines in 20 non-plan files. This change covers
document admission. Direct construction of a scope alone does not establish
lexical path validity.

## Revision 41. Preserve private exception controls

Review 8209267589 requested permanent private subclass witnesses and current
retrospective totals. Reuse the existing failure matrix and exact stdout and
stderr checks. Repeat each case with a dynamically named private subclass. The
generic exception case uses a private subclass of LookupError, itself an
Exception. Preserve silent interruption and the fixed built-in categories. No
production module, fixture or dependency changes. The previous hosted run
52672919380 passed 254 tests at 96.85 percent line coverage.

The Boolean parameter and then the argument count failed lint on the first two
attempts. Pairing each exception type with its expected status avoided another
fixture or test helper. The final candidate passed all nine Make gates. Both
the one-worker run and the serial instrumented replay passed 258 cases. The
latter covered 1,631 of 1,684 tracked lines (96.85 percent). Branch coverage
remains unverified. The rebuilt wheel digest matches revision 40.

## Revision 42. Check closed tables and identity vocabularies

Correct the missing-argument wording from review 5094211758. Exercise both
document roots, target and exception entries with the shared valid documents.
Inject one unknown field at a time and require the precise containing table.
The first probe expected an empty root location. The existing diagnostic
contract uses `/` at the root. All 70 boundary tests passed after correction.

Keep the direct authority and match constructor checks independent of TOML
admission. With the mode and subject vocabulary checks disabled in memory, all
three new discriminator cases failed. Full selectors prevent a missing field
from masking an unsupported mode. Reuse the established constructors and
fixture data without changing any production parser or dependency.

The property review requested durable coverage of name and version admission.
Reuse the existing package decoder assertion and its known valid document. The
fixed five-by-nine scoped-name matrix agrees with the 45 recorded npm results.
Fourteen generated cases exercise all seven ecosystem labels against
independent alphabets, path mutations and release spelling expectations. The
focused property module passed 123 cases, up from 64. No runtime or test
dependency was added.

The duplication gate identified the same remote constructor setup in the
mutable-pin and unsupported-mode controls. A single parameterized test now
checks both failures with independent expected field and error pairs.

Tree `ec696f61a290fc2e0fee35a9e4442069c3d22cae` passed the nine Make gates and
staged CodeScene. The one-worker suite and serial replay each passed 325 tests.
SlipCover measured 1,726 of 1,786 lines (96.64 percent) with a pytest rewrite
warning. Branch coverage remains unverified. The wheel digest matches revision
40. Only the plan receipt follows that tested tree.

## Revision 43. Verify exact identity boundaries

The previous formal review's grammar correction is present in 5fa88d6. Exercise
the existing pin width test with uppercase and non-hexadecimal letters. Reuse
the valid ledger, single-field replacement and exact diagnostic assertion for
digest length, digest case and Checkov identifiers. This adds no new
validators, dependencies, fixtures or configuration. All 92 boundary tests
passed. In disposable copies, widening the commit, digest and rule grammars
caused four, three and two expected failures respectively.

Document shared structural validators, identity codecs, uniqueness and the CLI
boundary. The users' guide gives unversioned adoption steps alongside the
version 1 output contract. The release owner still needs to confirm the release
target before a versioned migration guide can be named and indexed.

The refreshed assessment also requested grant and target ID tests. The
duplication gate found two similar assertion bodies, so one ledger matrix now
covers grant IDs, digests and rule IDs. Target IDs use the existing target
matrix. Bypassing the grant identifier check in a disposable copy let a spaced
ID through. The metadata guard still rejected an empty ID. Bypassing target ID
validation admitted both. The tests detected both mutations with field-specific
diagnostics.

This addresses the grant and target ID finding in review 6555503893. Tree
`f35faeb894ac78c69893533ed7f7beb656c96659` passed the nine Make gates and
staged CodeScene. The one-worker suite and serial replay each passed 346 tests.
SlipCover measured 1,743 of 1,803 lines (96.67 percent). Its pytest branch hook
remained unavailable. The rebuilt wheel digest matches revision 40. Only the
plan receipt follows that tested tree.

## Revision 44. Clarify the file limit

The repository's 400-line maximum includes the final line. At `4b575e2`,
`tests/test_policy_boundaries.py` and `tests/test_policy_documents.py` each
contain exactly 400 lines. This clarifies the constraint raised in assessment
8210921698. Both files retain all regression cases. The hosted lint and test
job and action validation passed at that revision.
