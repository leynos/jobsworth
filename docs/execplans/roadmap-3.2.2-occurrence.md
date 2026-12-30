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
- [ ] M2. Add the application call, behavioural tests and negative controls.
- [ ] M3. Verify the installed wheel and document the public and internal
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
