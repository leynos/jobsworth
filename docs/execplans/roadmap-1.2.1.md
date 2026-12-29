# Implement strict policy document validation (1.2.1)

Status is APPROVED under the owner's standing execution authorization. Branch is
`roadmap-1.2.1`. Roadmap task is 1.2.1.

## Purpose and context

Jobsworth currently exposes a scaffold greeting. Maintainers need to reject
malformed configuration and exception ledgers before any policy is trusted.
`jobsworth policy check FILE...` will validate TOML documents and emit stable
JSON diagnostics without scanning. Exit zero means structurally valid policy.
Exit three means invalid policy. This does not authorize a grant.

CodeGraph's module summary found no existing policy implementation. The
existing wheel includes `jobsworth/`. Cyclopts is a development dependency and
must become a locked runtime dependency for the installed CLI. Standard library
TOML parsing and explicit pure validators suffice for this schema. No
comparable implementation ExecPlan exists in the scaffold.

## Conformance basis

Baseline is main `560fa5531d3811a729c886aab216474a6fc1c8cc`. Terms of reference
G1 and G3 require accountable and bounded acceptance. Design revision 0.3
sections 3–5 define document fields and exact selectors. ADR 0001 fixes Python
3.14 and the scanner boundary. Roadmap 1.2.1 maps to milestones M1 and M2
below. This task does not implement scanning or authority resolution. No
accepted ADR changes are needed.

## Constraints

Keep validation pure behind a TOML/CLI adapter. Reject unknown nested fields,
wrong types, missing required fields, unsupported versions, duplicate IDs and
empty selectors. Never echo untrusted values or TOML parser excerpts into
public diagnostics. Do not execute document content or resolve remote policy.
Drafts are valid documents and grant nothing. Do not adopt lifetime ceilings.
Every code file stays under 400 lines. Preserve independent dependency work.

## Tolerances (exception triggers)

Compare against baseline with `git diff --numstat 560fa553` and classify Python
source/tests as code, manifest/lock hunks as configuration, and prose as
documentation. Count additions minus deletions separately. Limits are 900 code
lines, 150 configuration lines and 200 documentation lines, across 12 non-plan
files. ExecPlan files are excluded from all these limits. These budgets cover
explicit validators, CLI, finite negative cases and BDD witnesses. Exceeding
any limit requires escalation before further edits.

## Risks

The design leaves central scope field spelling implicit. Define repository and
group selector arrays explicitly in the design. Validation cannot prove source
identity or scanner coverage. Future profiles require schema updates. Temporal
ordering belongs to task 1.2.2 and is deliberately unevaluated here.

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
- [ ] M1 plan checkpoint gated and pushed.
- [ ] M2 red evidence, implementation, full gates and wheel evidence.

## Surprises & discoveries

`docs/repository-layout.md` referenced by AGENTS.md is absent. The design has
no exact central scope schema. This plan documents the chosen field shapes.

## Decision log

Use standard-library validators with immutable document data and Cyclopts at
the boundary. Central index cross-file/group resolution stays in 3.1.1.
Qualified IDs are namespace plus ID. Consumer config has no document_type in
the design example, so classify it by the absence of that ledger discriminator.

## Outcomes & retrospective

Implementation has not begun. Acceptance evidence remains pending.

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
