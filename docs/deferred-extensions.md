# Deferred extension recommendations

The [roadmap](roadmap.md#6-deferred-decisions) requires task 5.3.5 before these
decisions close. The [wheel preview plan][preview] does not establish release
qualification. These provisional recommendations retain the
[existing boundary](adrs/adr-0001-scanner-and-policy-boundary.md). Reassess
each one against the qualified release and consumer evidence before closing its
task.

[preview]: https://github.com/leynos/jobsworth/blob/0e6bda8334510ab79e2f48371c9c42e88d2db0aa/docs/execplans/roadmap-5.3.5.md

## Evidence index

- [Podbot at 700a171][podbot] supplied one lock with 508 rows.
- [Axinite at 994fea6][axinite] supplied seven lock inventories and no
  authenticated graph capture.
- [Wildside at 7365676][wildside] supplied six historical ledger entries.

[podbot]: https://github.com/leynos/jobsworth/blob/a7592905374e269ae0a4d5bfc53688b4612e7d17/docs/podbot-inventory.md
[axinite]: https://github.com/leynos/jobsworth/blob/a90acc4693e3ae3e5c3eacc885bdcfffc4fe375b/docs/axinite-inventory.md
[wildside]: https://github.com/leynos/jobsworth/blob/a7a7102e1397a8c786246db15afa22e69abd2ef9/docs/wildside-ledger-witness.md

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

Reopen when a named consumer identifies a decision blocked by this gap,
provides a reproducible mapping from a reference to the exact implementation
and its dependencies, and shows how missing or contradictory evidence stays
visible. Measure refresh time, storage and maintenance for that consumer. Keep
any resulting proposal separate from local configuration coverage.

[profile]: https://github.com/leynos/jobsworth/blob/00e71fbf69fff5fe83db8859c4742a400caf0a87/docs/users-guide.md#local-workflow-definitions
[reference]: https://github.com/leynos/jobsworth/blob/2ff0ff19bf5b87ca14749e23ed5fa90e4472e6a2/docs/actions-coverage.md
[playbook]: https://github.com/leynos/jobsworth/blob/ee29ba6b33ae8e9eb4389ee9717fe14222cb5791/docs/execplans/roadmap-4.2.4.md
