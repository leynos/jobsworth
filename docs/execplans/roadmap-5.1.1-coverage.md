# Bind package coverage to accepted targets (5.1.1)

## Purpose and limits

Approved under the roadmap mandate. Build on #106 at c6160c5, which brings the
PR 82 inventory contract to PR 105. Goals G2 and G4, ADR 0001, design sections
2, 3 and 7 and the batch plan for 2.1.3 require a new or missing input to
remain visible even with no occurrences. This pure integration consumes
supplied observations and admitted inputs. It cannot establish authenticity,
collect reports, authorize consumer changes or qualify execution. No new CLI,
transport, scanner, dependency, grant or default. Keep 5.1.1 unchecked.

## Assumptions and proof sketch

The caller admits configuration, acquires the exact authority repository,
reference and index, provides verified local ledgers and supplies every
observed path, traversal gap, capability observation and normalized package
occurrence at one aware instant. Authority selection alone cannot authenticate
its upstream. Wyvern pack `pk_6s4uoy7b` and expert review `pk_zp5ii2pk`
identified the need to check authority, ownership and zero-row behaviour.

Derive requirements from configuration alone. Encode repository, root, profile
and capability as a canonical JSON tuple, never a joined string or display ID.
Preserve multiplicity. Reconcile all paths and traversal gaps independently.
Keep private details in the inventory and project only safe codes. The package
boundary cannot satisfy unrelated capabilities.

Check every keyed occurrence against its configured scope and ecosystem. Never
repair a mismatched identity or evaluate it for a grant. Retain the original
evidence. Withhold on authority mode, pinned revision or local repository
mismatch. Preserve diagnostics for missing observations, duplicate coordinates
and missing evidence. Delegate precedence to the existing aggregator. A valid
acceptance cannot clear any inventory discrepancy.

## Milestones

- [x] Reconcile the contracts and checkpoint the reviewed plan.
- [x] Exercise missing and extra inputs, duplicate ownership, empty reports,
  bad row coordinates and authority substitution before implementation.
- [x] Implement the integration and verify permutation and negative controls.
- [x] Document assumptions and validate the installed package on #106.

## Acceptance and recovery

Use pytest, BDD and Hypothesis. Verify mixed accepted and rejected rows,
unavailable live policy, a wrong pin, interruption and preservation of
secondary causes. Compare canonical keys under independent field mutations. Run
make fmt, check-fmt, lint, typecheck, test, audit, markdownlint, spelling,
nixie and build-release sequentially, then staged CodeScene and SlipCover. Use
the five prose gates for documentation checkpoints. Record hosted checks and
review separately.

Allow 800 net code lines in eight files and 120 guide lines in three files.
Reuse the existing evaluator, canonical encoder, discovery and aggregate
diagnostics. Revert the integration to return to separate library calls.

## Progress

Initial collection failed on the missing inventory integration. Forty focused
cases passed after implementation. Use the existing selected package policy
pair to avoid another authority input type. Add sorted input paths to the
versioned key so changes to the accepted file list also invalidate old
observations. Reuse the canonical encoder and digest function. Preserve
multiplicity while mapping only uniquely owned target roots and profiles.
Shared coordinate accounting checks withheld rows against evaluated rows.

## Candidate verification

Use a typed set of complete claim tuples for membership and share one positive
package fixture. This eliminated all three duplication reports without
suppressions. The change adds 520 net code and feature lines across four files
and 38 guide lines. Removing the inventory veto broke three tests. Disabling
claim binding broke eight. Ignoring authority conflicts when admitting rows
broke the mode-substitution test.

At tree `4a033a52d89eb1b5986f0fd66f908d164ccd636f` the fresh CPython 3.14.7
wheel matched all 54 Python modules and passed 704 installed checks. Its
SHA-256 was `2e8a7f9ba97582c562c47c3d613472fa0bdc1e85aa5fdc83a4b595d58f49f3f2`.
Coverage.py 7.18.1 passed 88 focused cases and measured 21/22 inventory outcome
branches, 23/24 package outcome branches and 8/8 aggregate branches. Only the
type-checking imports remained unmeasured in these three modules.

## Consumer inventory negative controls

Feed the regular paths from `git ls-tree -rz REV` to the installed library.
Count each other mode as a non-regular traversal gap. Use the root manifest and
lock pair only, local-only mode, no grants, no occurrences and UTC midnight on
30 December 2026. Compare missing observations with a synthetic complete
package observation. All six results returned two. The second probe removed the
missing observation diagnostic and retained inventory gaps. These intentionally
narrow declarations are disposable test inputs. Neither probe establishes
native execution, actual consumer policy or audit parity. Counts may overlap.
The digest covers the raw Git inventory stream.

| Repository     | Revision                                   | SHA-256                                                            | Regular paths | Candidates | Unexpected | Unsupported | Other modes |
| -------------- | ------------------------------------------ | ------------------------------------------------------------------ | ------------- | ---------- | ---------- | ----------- | ----------- |
| Ghillie        | `c5ef8f02139440b57bda5f9dcd87271016dcc667` | `e0f643e0a04c6ef5ce6d4eb6a7074f5ba347968dcd467e1fef6fdff72b9828d8` | 460           | 31         | 29         | 23          | 0           |
| Simulacat Core | `a3acf2dcafd956bc4406ba266b27f4c977e9e56b` | `debb190493bb8a1b979254762d0b4d553feafeee37dfac72e48a213bdea65ca7` | 243           | 5          | 3          | 1           | 0           |
| Axinite        | `994fea6d4870eaf15fc4d11981464cd6426986ab` | `d163dcd472012758500ecc8db060ff8f18649da393a5195557cbdf4a564a8cc1` | 2687          | 62         | 60         | 9           | 1           |

All sequential Make gates and staged CodeScene passed. The normal and
instrumented runs each passed 1,255 cases with two snapshots. SlipCover
measured 11,749 of 12,180 tracked lines including tests. Its pytest rewrite
warning remains and the vendored gate is absent from that report. The later PR
106 head fba4014 changes tests and plans only. Verify combined results
separately on the draft.

## Review verification

The combined tree 828f6241 passed 708 installed checks before this repair.
Assessment 8217390777 identified matrix gaps. Reuse the active local grant and
the two-revision Git fixture. Check nine combinations covering Python, Go with
and without a sum file, npm, pnpm and Bun. Change the grant spelling and then
the occurrence ecosystem independently. With a matching row, verify a changed
pin, a different local repository and an unavailable live selection each retain
the evidence, emit only the expected cause and withhold the decision. All 32
focused tests passed. These additions follow implementation. The original
collection failure cannot establish a prior failing assertion for each case.
The revised change uses 605 net code and feature lines across four files.

Tree ff4ed38c passed the sequential Make gates including release build and
staged CodeScene. Both test runs passed 1,267 cases with two snapshots.
SlipCover measured 11,799 of 12,230 tracked lines with the same exclusions and
warning. The shared selection fixture module is imported once by name after the
duplication gate rejected repeating the individual imports.

Preview 1864e5e6364ae6a586a7703c64526dce40cb5678 overlays this test and plan on
828f6241 with the package matrix and supporting documents from 22093a1. The
recorded wheel digest and all 54 installed modules matched. An initial harness
leaked its temporary index into Git fixtures. Discard that run. With the index
unset the combined installed selection passed 833 cases and one snapshot. Help
succeeded for discovery, policy check, policy explain and historical explain.
This preview still lacks the audit command.
