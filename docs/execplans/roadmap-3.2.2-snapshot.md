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
- [x] M2. Add the application function and behaviour tests. Reuse existing
  codecs and composition without a second TOML parser. Switch the successful
  interaction cases to the production path. Keep independent expected facts.
- [x] M3. Verify and prepare the candidate with the exact base and receipts.

Allow 650 net code lines in six files, 120 guide lines in six files and no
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

## Progress and review

The plan checkpoint c4be4a2 passed all five documentation gates. Independent
review clarified that trusted scope excludes central group membership. Include
pending publication, local-only requests with authority fields and local-only
selections carrying a snapshot as separate negative controls. Promote the
existing ledger decoder for reuse instead of duplicating its type validation.

M2 replaced the interaction helper's assembly with `compose_selection`. The
original selection travels alongside either composition or a diagnostic. A
pending publication yields no policy. Invalid local ledgers continue to raise
the existing composition error. The application adds no new ports. The first
lint run rejected a redundant future import. Removing it and adding the group
control left 219 net code lines in five files and 19 guide lines.

M3 qualified tree `724bd2cc09d5158e0ab1bd00bbf06ed7894897e2` on ab52251. All
nine Make gates and staged CodeScene passed. Both runs passed 652 tests.
SlipCover measured 5,925 of 6,153 tracked lines including tests, excluding the
unmeasured vendored script. Branch coverage remains unverified.

An offline CPython 3.14.7 installation of the unpublished wheel with SHA-256
`72890f940bbf917a060407308366c1e236a1c3f79e3823785d10f1850fe9d47e` matched all
29 modules. Dependency compatibility and 37 archived tests passed. A
process-local mutation returned the first revision's controls for the next
revision in that installation. The test failed because the fixed local grant
lost its required `local_disabled` reason. Dropping group membership also broke
the positive witness. No external authority was contacted.

## Two-ledger review witness

The published 7e2b732 tree differs from 724bd2c only in this plan. Both contain
production tree `53f82ae0b36fe658bb5ee7befbcee9922139a01c` and test tree
`a298a6332c7296716627d4356beea804723ad0df`. Hosted checks passed for 7e2b732.
The independent assessment identified a missing positive case for two indexed
ledgers. Reuse the disposable authority and verify both qualified grants
through the production selection path. All six selection tests passed. A
process-local mutation omitting the second ledger failed the new assertion.
This adds 31 net test lines without a new fixture module.

Both full runs passed 653 tests. All six selection cases also passed against
the retained wheel above. Production modules, manifest and lock match 7e2b732.
All nine Make gates and staged CodeScene passed. SlipCover measured 5,949 of
6,179 tracked lines including tests, excluding the unmeasured vendored script.
Branch coverage remains unverified.

## Selection properties and public guidance

Use an independent admission oracle for generated combinations of authority
mode, revision, cache state, failure and revocation evidence. In particular, a
matching pair of malformed revisions must fail. Exercise ledger order
independently of the canonical result order. All three properties passed with
seed 128. Removing revision validation or accepting an unknown mode broke the
oracle. Reuse Hypothesis and the existing composition fixtures. The sixth code
file brings the net code increase to 376 lines.

Replace the manual assembly recipe with the selected policy call. Record the
trust boundary in the design and document diagnostic propagation alongside the
developer example. No new release or migration version is assigned.

Both runs passed 656 cases. All nine Make gates and staged CodeScene passed.
SlipCover measured 6,032 of 6,270 tracked lines including tests, excluding the
unmeasured vendored script. Branch coverage remains unverified. All nine
selection cases passed against the previously verified installed wheel.

## Module documentation review

Expand the module summary to identify how acquisition, snapshot controls and
composition fit together. Keep the original API and the separate lifecycle
step. The roadmap still requires downstream integration beyond this library
milestone. No new release or migration guide is implied by these additions.

Both runs passed 656 tests with unchanged measured line counts. All nine Make
gates and staged CodeScene passed. Rebuilding after the module documentation
change produced wheel SHA-256
`a4c7826c1ad6729ced828f0c607e4ae6c96aa1079d763f57a3bffcf990147c8c`. All 29
installed modules matched. Dependency compatibility and 41 installed selection
and policy interaction cases passed on CPython 3.14.7.

## Roadmap reconciliation

Keep task 3.2.2 open. The local composer and the single-selection application
boundary have verification receipts. Occurrence-level integration remains an
explicit follow-up in the parent plan and roadmap. The developer, user and
design guides already use the three-file prose allowance. Apply the standing
doubling approval to permit six prose files. This adds just one roadmap note
and reuses the parent plan's status section instead of adding another guide. No
code or configuration allowance changes.
