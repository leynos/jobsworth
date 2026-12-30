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
  bad row coordinates and authority substitution. Only collection failure was
  recorded before implementation.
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

## Pre-merge controls

Assessment 8217725227 correctly distinguished a failed collection from
individual failing assertions. Qualify the milestone accordingly. GitHub merge
commit d166a5d3 has tree 9f6a6252. Its tests and runtime match preview 1864e5e6
apart from the additional package matrix in that preview. Keep its 833 cases
separate from a direct replay of the current merge.

For the pre-merge findings, isolate the two capability causes on empty reports.
Replacing either diagnostic independently failed both corresponding cases.
Removing input sorting failed the generated key property. All 35 focused checks
passed without mutations. Reuse the public key constructor and the existing
evidence fixture. Document the supplied evidence boundary, result handling and
relationship between batch evaluation and exit selection. The repair uses 663
net code and fixture lines in five files and 72 guide and design lines in three
files against c6160c5. Rebuild the wheel because the package module
documentation changed.

The direct installed replay on the previous GitHub merge tree 9f6a6252 passed
720 cases without the extra package matrix. PR 93 records the separate runtime
checks. On this repair, combine the existing unsupported capability test with
the empty report case to avoid duplicate setup. Both runs passed 1,270 tests
with two snapshots. All Make gates, release build and staged CodeScene passed.
SlipCover reported 11,832 of 12,263 tracked lines with the same warning and
exclusions.

The staged tree d1c7a0a2 overlaid on 9f6a6252 produced
`940764b452c3c06d5a37488d87c63f126211eef4` before this receipt. The release
build wheel had SHA-256
`4f1796c7729705b634bbe0b0e7836d8a56d9fbc81dbe0f67b203adf3134e9333`. All 54
installed modules matched. The same selection with the generated key property
and both empty report cases passed 723 tests with one snapshot. Verify that
only this receipt differs from the next hosted merge.

## Documentation reconciliation

Response 8218013195 accepted both test changes. Name the calling and called
modules, private evidence boundary, batch alternatives, prior coordinates and
three authority comparisons. Link both guides to the same developer section.
The repository had zero tags and releases at verification. Keep the existing
pre-release compatibility statement. No release selection follows from this
work. Before wrapping, the totals are 667 net code and fixture lines and 96
guide and design lines against c6160c5. The module docstring changes the wheel.
Repeat the installed selection against the new bytes.

The only retained initial failure log has SHA-256
`9b2dcd8760680945f4a13dc8e876cf88204d6de047079d068552931c82d652b6`. Collection
stopped at the missing inventory module before any assertion ran. No earlier
individual failing assertion is evidenced.

After formatting, the documentation total is 97 lines. Tree fbc0c69e passed the
sequential Make gates and staged CodeScene. Both runs passed 1,270 tests with
two snapshots and the same tracked line count and warning. The combined tree
before this receipt is `ba7ef42c2c54502a0c3780e6a86478b46da4f035`. The fresh
wheel SHA-256 is
`9437d2227eff1b6898dbf2759b4c3c6a8dba8cf74e33ba6de248d6780a9c99b9`. All 54
installed modules matched and 723 cases passed with one snapshot.

## Integrate the current dispatch base

Preserve 1176c1a in a verified bundle. The automatic merge of 0728fdb produced
a65d6417, identical to the GitHub merge tree. This incorporates the parent's
later regressions and retained fixture without deleting any test. The inventory
scenario now creates both files on disk and repeats real enumeration after
adding an unexpected lock. Check the exact private gap, retained grant and
incomplete status. Extend the ownership control with a matching row and active
policy. Generate multiple declared roots and permute targets, paths and
observations. Remove one input or move a row to a different root while keeping
the key unchanged. All 37 focused cases passed. Use repository-relative paths
in nested input declarations. Scope against 0728fdb is 741 code and feature
lines across five files and 97 documentation lines.

Changing the unique owner check to admit multiple owners failed the new
populated case while its empty counterpart still passed. Tree 99fb2268 passed
the sequential Make gates including release build and staged CodeScene. Both
runs passed 1,278 cases with two snapshots. SlipCover measured 11,944 of 12,377
tracked lines with the existing exclusions and warning. The newly built wheel
matched the previous digest exactly. Replaying the staged tests against that
installation matched all 54 modules and passed 725 cases with one snapshot.
Only this receipt changed afterwards.

## Domain architecture reconciliation

The pre-merge check correctly identified the explanation adapter import in the
inventory evaluator. An isolated import loaded the explanation codec. Keep JSON
and hashing outside the domain. Use the existing canonical encoder and digest
unchanged in a thin adapter with the original version prefix. Keep the five
coordinates in a domain-owned immutable identity. The public entry point
supplies the fixed encoder, with no caller override or policy field. Preserve
observation key bytes across the change. Verify domain import isolation and
replay the installed library.

The 741-line revision has 59 code lines left. The module split and expanded
generated controls reach that ceiling. Apply the standing doubling rule to
1,600 net code lines. Retain the eight-file and 120 documentation line limits.
Avoid a parallel JSON implementation, a configurable provider and new
dependencies. Move the existing binding functions intact where possible. Reuse
the existing property generators and real-file scenario.

## Generated verification bounds

Generate one to five distinct roots of one to sixteen lowercase ASCII letters,
digits or hyphens. Each owns two repository-relative Cargo inputs. Permute
paths, observations and targets, remove a path, omit or duplicate an
observation, inject an extra key and substitute it for a required one. Compare
exact causes for observation errors separately from inventory gaps. Choose a
root and change each claim coordinate separately, including a borrowed key when
another root exists. Each withheld variant also lacks a source. Require the
missing-source gap independently of unbound status. The separate key property
permutes two to eight distinct inputs.

The installed isolation check now loads the domain before either inventory
adapter. A fixed pre-refactor key checks the shared encoder. The repair uses
864 net code and fixture lines in eight files and 109 guide and design lines.

Removing the unobserved capability check in a disposable archive failed both
the reconciliation and package count properties with seed 42. The duplication
gate flagged the parallel type imports in authority wiring and inventory
binding. Use module-qualified type references to show each type's owner without
adding another common module.

Tree `b1a1e8320740d41fdd237b223125fac2251674c6` passed the local gates, release
build and staged CodeScene check. Both runs passed 1,279 tests and two
snapshots. SlipCover measured 11,997 of 12,434 tracked executable lines and
emitted a pytest assertion rewrite warning. The fresh CPython 3.14.7
installation matched all 56 module digests, passed 726 selected tests and one
snapshot, and imported inventory binding without the explanation codec. The
wheel SHA-256 was
`02e37811ff2e791fbc84f0cfe76f5c84b1c234c71bea746e66e4c9e23758d1ef`.

## Unknown profile control on 30 December 2026

The refreshed testing check on `a45944c` distinguished a missing profile
mapping from an unsupported capability. Extend the existing matrix with
`yarn-locked-v1` and the supported package capability. Generate the observation
key for that exact pair. With and without a row, require the keyed
`unsupported_capability` diagnostic, incomplete status and no decisions.

All six cases passed. In an isolated archive removing the profile guard raised
a key error in both new cases. A second mutation used an empty ecosystem
fallback to avoid that error. Both cases still failed on the missing
diagnostic. The other four cases passed in both experiments.

Tree `74f98d674394774d0080e6bb417dd1cd0e57798e` passed the local gates, release
build and staged CodeScene. Both runs passed 1,281 tests and two snapshots.
SlipCover measured 12,005 of 12,442 tracked lines with the existing rewrite
warning. All 56 module digests still match the prior wheel. Its installation
passed all 40 current inventory outcome and key cases.
