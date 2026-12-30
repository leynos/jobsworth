# Bind a selected policy to one package occurrence (3.2.2)

## Purpose and status

Approved for execution under the roadmap mandate. Build on #75 at 7224d5b,
which integrates #101. Roadmap tasks 2.1.3, 3.1.2 and 3.2.1 supply normalized
facts, selection and scope. See the terms of reference G1 through G4, design
sections 4 and 5, ADR 0001 and the selection and package evaluation plans.

Wyvern identified the existing selection and package evaluation paths.
Independent review found a risk in passing a completed composition between
them. A caller could use an earlier result with a different target. Bind the
trusted selection to each occurrence inside the evaluator. Do not expose a
caller-provided composition, target scope, group list or override for central
controls. Keep the existing supplied package API working.

## Proof sketch

Assume verified acquisition results, admitted local ledgers, a trusted local
repository identity and a caller-supplied aware instant after scanning.
Preserve the occurrence and normalize time to UTC exactly once. Derive scope
from this occurrence and the local repository, then use the existing selection
adapter. If it withholds composition, return its diagnostic and provenance
without a package decision. A valid empty policy must still produce a decision.
Successful admission must reuse the same evidence validation, grant assessment
and lifecycle logic as the existing evaluator.

A grant cannot survive a change of target merely because it matched a prior
occurrence. Disabled local exceptions and named withdrawals remain visible. An
overlap retains independent decisions. At exact expiry the grant cannot
authorize. Missing occurrence evidence remains a separate gap. Policy errors
must not become incomplete acquisition or trigger a fallback.

## Milestones and tolerances

- [x] M1. Review the design, verify the integrated predecessor and checkpoint
  this plan.
- [x] M2. Add the application call, behavioural tests and negative controls.
- [x] M3. Verify the installed wheel and document the public and internal
  contracts, including the limits of the evidence.

Allow 650 net code lines in six files, 140 prose lines in four files and no
configuration change relative to 7224d5b. Exclude this plan. Reuse the private
admission and decision stages. No new dependencies, policy defaults, transport,
consumer change, scanner execution, report publication or CLI change. Do not
change accepted ADRs. Revert the implementation commit to restore separate
calls. Escalate a new trust assumption.

## Verification

Use the disposable Git fixtures, fixed instants and normalized package
examples. Cover a failed live selection with eligible local policy, pending
publication, explicit local-only, valid empty, movement and historical pin,
local repository mismatch, target mutation, invalid pointer, exact expiry and
naive time. Check malformed policy and preserve the private admission tests.
Use an independent property over target or time changes. Mutate the scope or
permission check in isolation and require a regression failure.

Run make fmt, make check-fmt, make lint, make typecheck, make test, make audit,
make markdownlint, make spelling and make nixie sequentially. Run staged
CodeScene and SlipCover. Compare installed modules with the tested tree and
replay the new cases from an isolated archive. For documentation checkpoints
run formatting, Markdown, spelling and diagram gates. Stop publication on any
failed required gate. Record hosted and local outcomes separately.

## Implementation evidence

The four-argument interface groups local ledgers with their repository in
`LocalPolicy`. Both entry points reuse UTC normalization, evidence admission
and grant evaluation. The new path derives scope before each composition,
addressing the review concern about reusing a previous target. The change adds
389 net lines across four code and feature files without dependencies. Nine
focused tests passed. Replacing only the target used for composition with the
repository root failed the nested case one microsecond before expiry. The
restored implementation passed focused lint and type checks.

Vulture could not identify the behavioural step through its decorator. A tenth
test now calls the same acquisition helper directly and evaluates the root, a
nested target and the root again. The initial unrestricted global fixture
matched both targets. Restricting its paths and profiles made the test
discriminate correctly. The duplication gate identified two repeated Git
setups. Extracting those in the selection tests lets both suites use identical
pending and revision evidence without a suppression.

All nine Make gates and staged CodeScene passed. Both runs passed 744 tests.
SlipCover measured 6712 of 6969 tracked lines including tests, excluding
scripts/uv_gate.py. The pytest rewrite warning leaves branch coverage
unverified. A fresh CPython 3.14.7 installation matched all 31 package modules
and passed 129 cases. The wheel SHA-256 was
`03ca6d0200d16ac648bf540a31e23fe42ee47564c931dd0ca289c3caaa5a7479`. Hosted
review and qualification remain separate.

## Hosted qualification

At 3395c0d on 7224d5b, [lint and tests][ci], [Act validation][act] and
[CodeScene][health] passed. The [plan assessment][assessment] found no
implementation defect and identified the outdated roadmap status. The roadmap
now records library acceptance for 3.2.2. The Git overlap case retains both
grants after a named withdrawal and the revision test checks disabled local
grants. No remote transport, scanner or consumer qualification is inferred.
Formal review remains separate.

[ci]: https://github.com/leynos/jobsworth/actions/runs/52711329244/job/163134029542
[act]: https://github.com/leynos/jobsworth/actions/runs/52711329751/job/163134031243
[health]: https://codescene.io/projects/89744/delta/results/9120148
[assessment]: https://github.com/leynos/jobsworth/pull/102#issuecomment-8214994085
