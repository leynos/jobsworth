# Register discovery alongside retained explanations (5.1.1)

## Purpose and constraints

Approved under the roadmap mandate. The CLI on #105 at 61fc3b8 lacks the
inventory command from #82 at 91d38ea. The second release preview included
discovery but the third lost it. Combine the two command surfaces without
changing the meaning of either. Follow ADR 0001, design sections 1, 3 and 7,
G4, the 5.1.1 inventory plan and the 2.2.2 retained command plan.

## Integration strategy

Wyvern review `pk_6s4uoy7b` confirmed competing dispatchers. A direct merge
also imports unrelated ecosystem work and an older dependency stack. Reuse only
the inventory delta from 73842da to 91d38ea. Preserve the discovery modules,
fixture and focused test files byte for byte. Integrate both sets of
entry-point tests and guide sections. Leave #82 intact and record the exact
origin so later restacking can drop shared changes.

## Proof sketch

One Cyclopts parser selects a registered command. Before binding succeeds, only
a registered command prefix can select an error format. Once bound, use the
actual callable. Discovery failures must emit its fixed JSON envelope without
argument values. Explanation failures stay private. Only historical explanation
receives the store factory. Keyboard interruption remains 130. An exact
inventory match never claims complete coverage.

## Milestones and acceptance

- [x] Reconcile the dispatcher conflict and checkpoint this plan.
- [ ] Reproduce missing discovery and incorporate the exact inventory files.
- [ ] Check invalid options, unexpected errors, interruption, command names
  used as parameters and successful inventory reconciliation.
- [ ] Run the installed CLI outside the tree and publish on #105.

Run make fmt, check-fmt, lint, typecheck, test, audit, markdownlint, spelling,
nixie and build-release sequentially, then staged CodeScene and SlipCover. Use
the five documentation gates for prose checkpoints. Confirm installed module
hashes and preserve existing snapshots. Check hosted CI and review separately.

## Tolerances and recovery

Beyond the original inventory delta allow 350 net code and test lines in five
files, 100 guide lines in three files and no dependency changes. No scanner,
audit command, policy changes, migrations or releases. Revert this integration
to recover the independent commands. Keep 5.1.1 open for trusted audit
integration.
