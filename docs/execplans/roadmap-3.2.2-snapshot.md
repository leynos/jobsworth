# Compose policy from one authority selection (3.2.2)

## Purpose and status

Approved for execution under the roadmap mandate. This follow-up to 3.2.2
builds on #74 at ab52251, combining 3.1.2 acquisition with 3.2.1 scope and
3.2.2 composition. See the terms of reference G2 and G3, design sections 4 and
5, ADR 0001 and the 3.2.3 interaction plan. The consumer is the policy
application layer. No consumer migration is claimed.

## Context and decisions

The current interaction suite assembles central ledgers, groups and limits
inside a test helper. The production composer accepts these independently. A
caller can inadvertently combine an earlier permission with a newer ledger.
Wyvern confirmed the missing boundary. Independent review identified that
absence of a selection diagnostic alone cannot establish mode consistency. Keep
acquisition, composition and lifecycle distinct. The application function takes
a completed selection, trusted scope facts and admitted local ledgers. It
returns composition with its selection provenance. The existing lifecycle
evaluator retains responsibility for the caller's single evaluation instant.

## Proof sketch

Assume a selection supplied by the existing verified acquisition path. No
arbitrary object constructor establishes Git authenticity. Check mode, commit,
diagnostic and revocation consistency first. An incomplete selection produces
no policy. Only explicit local-only selection can omit the snapshot. For a
central selection, derive every ledger from the ordered documents after the
index. Derive controls and group membership from that same snapshot. No caller
parameter can replace any one of these inputs. The existing composer therefore
receives exactly the policy at one revision. Preserve its validation failures
separately from incomplete acquisition. Do not fetch, write, read a clock,
introduce defaults, modify live policy or add dependencies.

## Milestones and tolerances

- [x] M1. Review the boundary and commit the plan before implementation.
- [ ] M2. Add the application function and behaviour tests. Reuse existing
  codecs and composition without a second TOML parser. Switch the successful
  interaction cases to the production path. Keep independent expected facts.
- [ ] M3. Verify and publish the candidate with the exact base and receipts.

Allow 650 net code lines in six files, 120 guide lines in three files and no
configuration changes against ab52251. Exclude this plan. Record reuse and any
approved expansion before exceeding a limit. Escalate any new trust assumption.
Revert the implementation commit to restore the previous helper.

## Validation and recovery

Exercise moving revisions with fixed local input, historical pin, local-only,
warm-cache outage, inconsistent commit, missing snapshot and delayed revocation
flags. Verify no fallback or caller override. Check the existing interaction
suite and a deliberate stale-policy mutation. Record provenance separately from
user-facing decisions. Update developer guidance.

Run make fmt, make check-fmt, make lint, make typecheck, make test, make audit,
make markdownlint, make spelling and make nixie sequentially. Run staged
CodeScene and SlipCover, then check an installed wheel. For documentation alone
run formatting, Markdown, spelling and diagram checks. Stop publication on a
failed gate. Keep the predecessor available until verified. No hosted
enforcement or remote transport is part of this milestone.
