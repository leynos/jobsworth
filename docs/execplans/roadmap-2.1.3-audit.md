# 2.1.3 Audit one Cargo repository with local policy

This ExecPlan (execution plan) is a living document. The sections `Constraints`,
`Tolerances`, `Risks`, `Progress`, `Surprises & discoveries`, `Decision log`,
`Outcomes & retrospective`, `Conformance basis` and `Verification plan` must be
kept up to date as work proceeds.

Status: IN PROGRESS

Branch: `roadmap-2.1.3-audit`

Roadmap items: 2.1.2 (binding native findings) and 2.1.3 in `docs/roadmap.md`.

## Purpose / big picture

This change gives an operator the first complete Jobsworth workflow. One
command scans a Cargo workspace, applies its reviewed exceptions, keeps the
evidence and returns a status that a gate can trust:

```plaintext
jobsworth audit jobsworth.toml --source SRC --evidence STORE --trivy BIN --trivy-db DB --cargo BIN --cargo-home HOME
```

The inputs are a version 1 configuration with `mode = "local-only"`, the local
exception ledger that it names, a source tree, a private evidence directory,
Trivy 0.77.0 with its database, and a real Cargo toolchain with its cache.

Success is observable through the exit status:

- 0: evidence is complete, and there are no findings or every one is accepted.
- 1: evidence is complete, and at least one finding is not accepted.
- 2: evidence is incomplete, whatever was or was not found.
- 3: the request, configuration or policy is invalid.
- 4: an internal error occurred.
- 130: the operator interrupted the run.

A grant must not accept a finding whose package source is ambiguous, one
outside its scope, or any finding at its exact expiry instant.

## Constraints

- Return 0 only when every configured capability has complete evidence.
- Accept a finding only through the existing package evaluation. Add no second
  policy path.
- Never infer a source for a name and version that the lock holds twice.
- Keep native report bytes unchanged, and store them before any decision that
  refers to them.
- Read the clock after the scan, and offer no option to change it.
- Reject live and pinned authority. They must not fall back to local policy.
- Write only to the evidence directory, never to the source tree.
- Print no exception text or host path. Follow ADR 0001, and add no dependency.

## Tolerances (exception triggers)

ExecPlan files are excluded. Compare with `roadmap-2.1.1-collector`. Stop
beyond 1,100 net lines of production code (first set at 900), 900 net lines of
tests, 250 lines of documentation, 10 lines of configuration or 18 files. The
collector (#125) set the scale: 982 production lines for five modules, of which
documentation strings were a large part, after a first estimate of 800 proved
too low.

## Risks

- A grant names one source, but Trivy names none. Mitigation: take the source
  from the lock only when one row has that name and version.
- An evidence failure late in the run could follow a finished scan. Mitigation:
  report it as incomplete and never print a clear status.
- Tests cannot use the pinned scanner. Mitigation: inject the pin and clock
  below the command line, test the real command's refusals, and qualify the
  installed command with real tools.

## Progress

- [x] 2026-12-31. EP-M1. Admit policy for an audit.
- [x] 2026-12-31. EP-M2. Bind native findings to locked sources.
- [x] 2026-12-31. EP-M3. Evaluate, retain and summarize.
- [ ] EP-M4. Command, guides, installed qualification and gates.

## Surprises & discoveries

- A stand-in Cargo can interrupt its parent process, so the interrupt test
  needs no second Python process.
- Python's `shlex` keeps the newline after a line continuation, unlike a shell.

## Decision log

- Resolve the ledger relative to the configuration, not the source tree. A gate
  can then keep both on a protected base while it scans proposed source.
- Treat inputs that the profile cannot use as incomplete, not as ignored. A
  missing `Cargo.toml` or `Cargo.lock` declaration makes the policy invalid.
- Treat an unsupported profile or capability as failed coverage. The policy may
  be valid for a later version, but this run did not perform the check.
- Evaluate and retain findings even when evidence is incomplete, because they
  help diagnosis. The status stays 2.
- Store Cargo's metadata as a second native report object, named by digest in
  the coverage record. A decision's source can then be checked later.
- Print one versioned JSON summary for every result that the audit reaches,
  which covers statuses 0 to 2 and refused policy. A malformed command line and
  an internal error print only a fixed name on standard error, as the other
  private commands do. An interrupt prints nothing. The first wording promised
  a summary for these too, but none of them has a result to describe. The
  summary holds the record digests that `jobsworth explain` needs. It names
  dependencies and advisories, so operators must treat it as private.
- The first implementation reached about 1,070 production lines and breached the
  900-line tolerance. The estimate assumed one coordinating module, but it
  exceeded the 400-line file limit and was split in two. Grouping the native
  evidence removed some repetition. Scope did not change, so the limit became
  1,100. The owner's standing instruction to continue without pausing covers
  this revision, which the pull request reports.
- Replace the scanner pin and clock in tests through the command module. Every
  behavioural test can then run the real command from its arguments to its exit
  status.
- The first assessment found two faults. Cargo's home could be inside the source
  tree but outside a nested workspace, so the capture now takes the whole tree.
  A manifest that became unreadable during a scan discarded the evidence, so it
  is now a named problem beside the evidence that was kept.
- Take the test policy and command from the users' guide, so its examples are
  always the ones tested.
- The owner's instruction to continue issue 117, whose slice S1 defines this
  scope and its acceptance, serves as approval to implement.

## Outcomes & retrospective

An installed `jobsworth audit` now scans one Cargo workspace, binds each
finding to its locked source, applies local policy, retains the evidence and
returns the real status. The change has 1,075 net production lines and 821 test
lines.

At commit `2e118d0`, all eight gates passed with 1,515 tests, and `cs delta`
found no issues. The wheel (SHA-256 `d1a9e07a…`) passed 54 audit tests in a
fresh CPython 3.14.7 environment, and all 51 modules matched the commit.

The same wheel ran outside the source tree on Axinite at
`e5e477b8ee915361491aa20ccda42a531bc7cda5`, with Trivy 0.77.0, its pinned
database and Cargo 1.100.1. All grants were synthetic. Results:

| Input                                                         | Exit |
| ------------------------------------------------------------- | ---- |
| Three findings, each accepted exactly                         | 0    |
| Clean workspace with an existing `target` directory           | 0    |
| Three findings with no grants, or with one grant missing      | 1    |
| Grants that had expired, or named another path or source      | 1    |
| Malformed or missing lock, or a same-version source twin      | 2    |
| Another scanner, or a declared input that no scanner executed | 2    |
| Live authority, or an invalid ledger                          | 3    |
| Interrupt during the scan                                     | 130  |

`jobsworth explain` reproduced the decision for every retained finding, and
both source trees were unchanged. Exact expiry and status 4 are proved only by
tests, because the real run cannot fix the clock or cause an internal fault.
The native evidence manifest is
`627c211c5e94bd75c9b8881f4ea2e8d2ce3873b96e66b4f12cca29568fc0ed59`.

The native run used the wheel from `9d7f670`. Only a test for status 4 followed
it, and the wheel built at `2e118d0` is byte-identical.

The slice's main lesson is that a scanner's zero exit says little. The status
is trustworthy only because coverage is checked separately from the findings.

## Context and orientation

- `jobsworth/toml_adapter.py` admits the configuration and ledger.
- `jobsworth/trivy_collection.py` and `jobsworth/cargo_capture.py` collect
  native evidence and name its problems.
- `jobsworth/cargo_lock.py` binds a package reference to one capture.
- `jobsworth/package_publication.py` evaluates one occurrence and retains it.
- `jobsworth/package_outcomes.py` chooses the status from coverage and
  decisions.
- `jobsworth/cli.py` registers commands and hides private errors.

New modules:

- `jobsworth/audit_policy.py` reads and admits the policy for one audit.
- `jobsworth/cargo_findings.py` gives each native finding its locked source.
- `jobsworth/audit.py` coordinates collection and chooses the status.
- `jobsworth/audit_evaluation.py` retains evidence and evaluates each finding.
- `jobsworth/audit_records.py` encodes the coverage record and the summary.
- `jobsworth/audit_command.py` defines the command.

## Conformance basis

- `docs/roadmap.md` 2.1.2: an ambiguous name and version cannot inherit a grant
  -> EP-M2, INV-2.
- `docs/roadmap.md` 2.1.3: native evidence stays intact, and coverage and
  findings give distinct statuses -> EP-M3, EP-M4, INV-1.
- `docs/jobsworth-design.md` sections 2, 4 and 7: trust, expiry and exit
  statuses -> all milestones.
- [Issue 117](https://github.com/leynos/jobsworth/issues/117), slice S1.

## Verification plan

Axioms: the collectors meet the contract proved in
`docs/execplans/roadmap-2.1.1-collector.md`. The evaluation, retention and
outcome modules meet theirs. The host clock is correct.

- INV-1. Status 0 implies complete evidence and no unaccepted finding. Method:
  one passing arrangement for each of statuses 0 and 1, then single faults in
  each collector, input, capability and store.
- INV-2. A finding has a source only if exactly one lock row has its name and
  version. Method: a Hypothesis property over generated lock rows, with
  generated twins, compared with an independent count.
- INV-3. A grant that accepts an occurrence stops doing so when only the
  source, scope, advisory, version, state or instant changes. Method: change
  one field of an accepting ledger, and evaluate one microsecond before, at and
  after expiry.
- INV-4. Every printed record replays. Method: pass each printed occurrence and
  record to the real `explain` command and compare its result.
- INV-5. Authority other than local-only never reaches a scanner. Method: use
  live and pinned configurations with tools that record whether they ran.

Every negative case differs from an accepting or clean witness in one respect.

Suggested scenario, in `tests/features/audit.feature`:

```gherkin
Feature: Audit a Cargo workspace
  Scenario: An accepted finding stops the gate again when its grant expires
    Given a workspace whose only finding has a reviewed local exception
    When it is audited just before and exactly at the expiry
    Then the first audit is clear and the second one blocks
    And both decisions can still be explained
```

## Milestones

Each milestone starts with failing tests. They land in one pull request,
because only the command gives the parts a user.

EP-M4 installs the wheel in a fresh environment and runs the command outside
the checkout, with real Trivy and Cargo. On Axinite `e5e477b8` it expects
status 1 with no exceptions, 0 with one exact grant for each finding, 1 with
one grant removed, and 2 with a changed lock. It also expects 3 for live
authority and 130 after an interrupt.

## Interfaces and dependencies

```python
load_policy(path: Path) -> AuditPolicy
bind_findings(findings, lock: bytes, graph: CargoCapture) -> tuple[BoundFinding, ...]
run_audit(policy: AuditPolicy, source: Path, store: ReportStore, tools: AuditTools) -> AuditResult
```
