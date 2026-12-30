# Deferred extension recommendations

The [roadmap](roadmap.md#6-deferred-decisions) requires task 5.3.5 before these
decisions close. The [wheel preview][preview] does not establish release
qualification. These provisional recommendations retain the
[existing boundary](adrs/adr-0001-scanner-and-policy-boundary.md). Reassess
each one against the qualified release and consumer evidence before closing its
task.

[preview]: https://github.com/leynos/jobsworth/blob/483741539a9c128d9749e9efd6d06ac2f25ee515/docs/wheel-preview.md

## Evidence index

- [Podbot at 700a171][podbot] supplied one lock with 508 rows.
- [Axinite at 994fea6][axinite] supplied nine lock inventories and no
  authenticated graph capture.
- [Wildside at 7365676][wildside] supplied six historical ledger entries.

[podbot]: https://github.com/leynos/jobsworth/blob/09621aadc9c9574de0533a571ea8450d6dcdb318/docs/podbot-inventory.md
[axinite]: https://github.com/leynos/jobsworth/blob/b2348f954c488c566b0245f8fc15393d982566d1/docs/axinite-inventory.md
[wildside]: https://github.com/leynos/jobsworth/blob/83c47aad500a675d76b9935cda542c404bfe9f84/docs/wildside-ledger-witness.md

## 6.1.1. Third-party action dependencies

**Keep this capability deferred.** The [workflow profile][profile] checks
supplied evidence for local definitions. The [reference example][reference]
shows why a local check cannot certify dependencies of an action. A caller can
retain identical bytes while code behind a mutable reference changes. A commit
pin identifies a revision but supplies no inventory of its contents. A local
reusable workflow needs its own records. Remote workflows and the
implementation of a local composite action remain outside that result.

The [Ansible profile][playbook] shares the attribution mechanism but supplies
no additional workflow evidence. The Podbot, Axinite and Wildside comparisons
in the evidence index concern lock inventories or historical exceptions. None
documents an owner request for an action dependency decision or supplies a
repeatable source of revision-bound dependency evidence. This leaves demand
unknown.

Two consumer records help distinguish the requests. [Axinite #675][axinite675]
asks how to update a pinned action while preserving cache fallback behaviour.
[Wildside #381][wild381] calls for reviewed commit pins and deliberate updates.
Neither requests an inventory of dependencies inside referenced actions. These
issue records cannot substitute for owner consultation.

[axinite675]: https://github.com/leynos/axinite/issues/675
[wild381]: https://github.com/leynos/wildside/issues/381

Reopen when a named consumer identifies a decision blocked by this gap,
provides a reproducible mapping from a reference to the exact implementation
and its dependencies, and shows how missing or contradictory evidence stays
visible. Measure refresh time, storage and maintenance for that consumer. Keep
any resulting proposal separate from local configuration coverage.

[profile]: https://github.com/leynos/jobsworth/blob/0d0213f7b71c35e735129d31c3bd57794d638b49/docs/users-guide.md#local-workflow-definitions
[reference]: https://github.com/leynos/jobsworth/blob/731951f6e9a3ec4ba37f1b2f5cd5f698091f46cb/docs/actions-coverage.md
[playbook]: https://github.com/leynos/jobsworth/blob/88c7ea180c7c61d92451fd814d9e86828b844967/docs/execplans/roadmap-4.2.4.md

## 6.2.1. Native ignore export

**Keep enforcement export deferred.** The [Wildside comparison][wildside]
preserves all six entries before the wrapper projects advisory identifiers.
Four entries use an application label. It cannot establish the exact dependency
source and version. The Bun candidate rejected the lock generation, so no
occurrence comparison follows from the ledger replay.

Consider an active grant restricted to one repository, one root, one profile,
one source and one version. Hold the advisory and package fixed. Changing any
one of these five selectors outside its allowed value prevents that grant
matching. The advisory identifier remains unchanged. A global scope could still
cover another repository and a second listed version could still match. The
collision disproves equivalence for the restricted example and this projection
alone.

A separate model held one raw finding and its pointer fixed. Two matching
grants yielded four withdrawal states. With complete coverage, both grants or
either surviving grant accepted the finding. With both withdrawn, it remained
unaccepted. Incomplete coverage failed in all four states. All eight records
shared one advisory identifier. That identifier alone cannot recover the
surviving grants, coverage, raw bytes or pointer. Three distinct JSON documents
also returned the same identifier at two different pointer locations. For file
findings, changing one byte changed the whole-file digest while rule and path
stayed fixed. These are model comparisons. No native export or scanner ran.

In the date model, rows 4 and 5 still pass the Wildside date check at
`2027-01-01T23:59:59.999999Z`. The next microsecond fails even without
findings. Jobsworth stops authorizing at the exact expiry instant. Neither a
review instant nor an authorization interval can be recovered from an advisory
identifier. Keep the independent expired-ledger failure and application removal
checks.

The comparison inspected application removal controls statically.

Reopen for a specific format only after replay preserves every exact selector
and record, raw report bytes and pointers, the review and expiry boundaries and
independent coverage. With two overlapping grants, withdraw one and check the
other remains visible. Withdraw both and require the finding to remain visible
and unaccepted. A missing check must still fail coverage even with an active
grant. Include the operating cost of replaying and revalidating the mapping
after each format change.

## 6.2.2. Portfolio integrations

**Keep both integrations deferred.** The
[design](jobsworth-design.md#9-prior-art-and-decisions) identifies a service
option and a shared resolution option. The evidence index measures local
inputs. It records no cross-repository operating requirement, authorized
service owner or measured cost for either option. Unknown costs cannot be
entered as zero.

### Dependency-Track

Reopen if a named portfolio owner identifies an existing reporting function to
retire and the repositories that need it. Measure the cost of operating the
service, ingesting and retaining evidence, controlling access and recovering
from outages. Specify what can leave each repository and who can read it.
Compare end-to-end delay and staff time with the reporting function it would
replace. Podbot's 508 rows establish no such saving.

### ORT

Reopen if an owner identifies duplicate resolution maintenance that a shared
resolution process could retire. Measure migration, review, synchronization and
ongoing reconciliation effort against that baseline. Demonstrate which
authority owns each resolution, how withdrawal propagates and how evidence
remains available under retention restrictions. Specify which people and
service accounts can read, propose or approve shared resolutions and which can
read or export the underlying evidence. Define repository boundaries, access
revocation and deletion deadlines for each class of data. Replay the exact
scope and expiry controls above before proposing any enforcement change.

Neither comparison justifies retiring Axinite's separate graph and health
controls or Wildside's expiry and removal tests. Local command timings cannot
stand in for portfolio costs.
