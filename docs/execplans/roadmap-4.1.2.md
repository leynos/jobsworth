# Admit npm and pnpm workspace inventories (4.1.2)

Status: Approved for execution by the owner, pending team challenge.

## Purpose / big picture

Given one complete supplied manifest map and a text lock, identify the
installed slots reachable from each workspace through runtime and development
edges. Preserve missing source evidence and reject ambiguous owners. This is a
library milestone. Keep the roadmap open for audit integration.

## Constraints

Use pure Python 3.14 and immutable outputs, no installation of fixture
dependencies, external resolution, scanner, I/O in domain code, consumer
changes or policy decisions. Support npm package-lock generation 3 and pnpm
lock generation 9 only. Explicitly reject unsupported forms. No credentials or
raw input in diagnostics. Keep each Python file below 400 lines.

## Tolerances (exception triggers)

Allow 2,500 net code lines including tests, 200 configuration lines including
lock changes, 200 prose lines excluding this plan, 22 non-plan files. Compare
against integrated 2.2.1 using git diff --numstat. Escalate before exceeding
any limit or adding dependencies beyond the existing PyYAML 6.0.3 pin.

## Risks

Limit input bytes, nesting, package and traversal counts. Reject duplicate
JSON/YAML keys, YAML aliases and unsupported tags. Avoid silently inheriting
ownership from filenames or a different importer. Require supplied exact
workspace directories or one-level terminal wildcards, a complete set of
manifests, unique names, canonical paths and matching lock owners. Unsupported
local links, aliases and peer contexts must not silently become registry
packages. Missing resolved sources must remain visible.

## Progress

- [x] 2026-12-29 22:41 UTC. Check dependencies and fast-forward to 6274add.
- [ ] Challenge and publish the checkpoint.
- [ ] Implement and qualify both inventory adapters and the shared reducer.
- [ ] Integrate the Python parent and publish the tested candidate.

## Surprises & discoveries

The referenced repository layout guide is absent. CodeGraph found policy name
checks but no reusable JavaScript inventory parser. PyYAML is locked only for
development. Promote it into runtime and verify the installed wheel.

## Decision log

Keep a common pure reachability model, separate npm nearest-installed-slot and
pnpm exact snapshot resolvers, and strict bytes decoders. Use supplied
pnpm-workspace.yaml for multi-importer ownership. Treat unresolved source as a
gap on a known package. Reject structural errors without partial rows.

## Outcomes & retrospective

Pending. No consumer parity or scanner support is claimed.

## Conformance basis

Follow roadmap task 4.1.2, G4 and G5, design sections 2 and 3 and ADR 0001.
Stack on roadmap-2.2.1 checkpoint 6274add and integrate its implemented head
before qualification. Scanner and audit integration remain separate.

## Verification plan

Assume a complete trusted selection of supplied input files. Manifest and lock
contents are untrusted. Each root category seeds a separate traversal. Visited
sets are keyed by owner, category and exact slot. Each step consumes one
pending state and adds only unseen successor states. Finiteness of slots and
categories bounds traversal. Induction on shortest path length establishes
coverage. Conversely every insertion follows an actual dependency edge. Sort
immutable outputs for deterministic replay. Verify shared, nested,
development-only and cyclic paths against an independent small-graph closure
oracle. Discrepant declarations fail admission.

First add tests in tests/test_js_inventory.py and run
`uv run --locked pytest tests/test_js_inventory.py` before implementation.
Observe missing API, then require green positive and negative contracts. Add
proposed tests/features/js_inventory.feature scenarios for shared runtime and
dev slots, missing owner and unsupported generation, backed by pytest-bdd. Use
nonempty npm and pnpm fixtures, explicit unknown registry evidence and a
manifest mismatch. Change one owner, version or path at a time. Remove the dev
seed in a disposable copy and require failure of the mixed-category test. Run
the same inputs through an isolated installed wheel. Keep fixture data inert.
Record commands, versions, digests and evidence in this plan.

## Milestones and recovery

Gate this document with make fmt, make check-fmt, make markdownlint and make
nixie. Commit and push the checkpoint. Deliver library, docs, tests and lock as
a single implementation milestone. Run make fmt, make check-fmt, make lint,
make typecheck, make test PYTEST_XDIST_WORKERS=6, make audit, make
markdownlint, make nixie and make build-release sequentially with logs and
private memory-backed test inputs. Require raw DF12, CodeScene delta and 96.04%
line coverage. Update the developers' and users' guides and design. Revert only
this milestone if recovery is needed. No persistent data changes.

## Review refinements

The caller selects a complete directory inventory including root ".". The
adapter reconciles all supplied directories against declared selectors and the
exact npm owner slots or pnpm importers. Any missing, extra or duplicate owner
fails atomically. Discovery of unreported directories is outside this pure
adapter. Reject optional, peer, alias, local dependency, override, resolution
and platform conditions explicitly with unsupported-feature instead of
inferring an operating system. Permit npm workspace link metadata only where it
points back to its sole exact owner. Use npm ancestor precedence for the named
installed path, never a global same-name fallback. Require pnpm exact snapshot
keys. Missing dependency edges and missing source or integrity remain explicit
gaps alongside known rows. Treat a mismatched declared selector as a structural
conflict. Unsupported generations fail atomically with unsupported-version.
Lock-only packages remain visible as orphan gaps.

Expect separate nonempty runtime and development witnesses sharing a transitive
package. Compare each owner and category against an independent fixed-point
oracle on graphs of up to five slots, including cycles. Bind fixtures to npm
10.9.9 and pnpm 10.33.2 format contracts. Tool version availability alone does
not prove a native replay. Limit aggregate bytes to 4 MiB, depth to 48, edges
to 20,000 and traversal states to 50,000. Exercise exact and over-limit checks.
Record wheel hashes and installed identities.

Proposed BDD acceptance text for the focused pytest command above:

- Given a workspace with runtime app and development tool both using shared
- When the supported lock is admitted
- Then shared at 1.0.0 belongs to both categories of that owner
