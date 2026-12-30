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
- [x] Reproduce missing discovery and incorporate the exact inventory files.
- [x] Check invalid options, unexpected errors, interruption, command names
  used as parameters and successful inventory reconciliation.
- [x] Run the installed CLI outside the tree for the draft on #105.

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

## Progress and design challenge

Expert review `pk_zp5ii2pk` identified that emitting an error alone does not
set the exit status. Preserve the existing dispatcher and explicitly terminate
invalid discovery requests with three. Return the registered callable before
binding so that unexpected errors also use the right format. Move the installed
discovery cases to their own module and reuse the existing wheel fixture. The
first run failed both discovery dispatch cases with an unknown command. All 29
traversal and installed discovery cases passed after wiring.

## Candidate evidence

The four discovery modules and six focused test and fixture files match 91d38ea
byte for byte. The dispatcher and new entry-point module add 139 net lines
combined, including the ported wheel tests. There are no packaging changes.
Split out the existing policy failure reporter to keep the dispatch boundary
simple. Reuse one expected envelope across installed and parser checks instead
of duplicating a large inline assertion.

Tree `dce0937c529d9bf725624153cef4a1992d1c205a` passed the sequential Make
gates and staged CodeScene. Both runs passed 1,235 cases and two snapshots.
SlipCover measured 11,483 of 11,893 tracked lines including tests, excluding
the unmeasured vendored gate. The pytest rewrite warning remains. Independent
Coverage.py 7.18.1 passed 363 focused tests. Combining those results with
explicit empty-vector help and unknown policy check option probes covered all
99 statements and 22 branches of cli.py.

The CPython 3.14.7 wheel built at 22cc9a01 has SHA-256
`749e2bd74b3ee313dbeb02585a3af41fc89a5eaf6619d3ee4eae13f7f9bf375f`. Only the
entry-point tests and prose changed afterwards. All 53 installed modules
matched and 684 installed checks passed. Outside the checkout, the same console
verified exact Cargo inventory with unverified coverage, an unexpected uv.lock,
a private invalid option, structural policy checks, local grant eligibility and
retained explanation before and at expiry followed by replay. A missing local
ledger independently returned two.

The newer #105 head 6a22ef1 changes plans, tests and a fixture only. We
verified the combined tree in hosted CI. This candidate still lacks an audit
command.

## Hosted qualification and review

All three hosted checks passed at c6160c5. The tested merge tree d06c026d
combined the original head with 6a22ef1. It passed 688 installed checks. We
integrated PR 105 at 67564c3, which adds only a receipt to that base.
Assessment 8217037757 found no implementation defect and requested explicit
nested command checks. We injected a runtime exception and a string exit before
binding policy explain, with discover as the configuration filename. Both cases
returned status four, empty stdout and exactly the private internal error token.

Commit `fba4014242d15d646ab70a6012df8a22e2ebea1d` passed the local Make
sequence, staged CodeScene and all three hosted checks. The normal and
instrumented runs passed 1,241 tests and two snapshots each, including both
pre-binding failures. SlipCover measured 11,537 of 11,947 tracked lines on the
same basis as before. The earlier installed result still applies to the
unchanged runtime. Assessment 8217230308 confirmed the nested cases and
requested this receipt. Track subsequent prose checks on PR 106.
