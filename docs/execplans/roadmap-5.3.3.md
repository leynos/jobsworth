# Verify the Axinite inventory boundary (5.3.3)

Approved after expert challenge.

## Conformance basis

[Task 5.3.3](../roadmap.md) requires 5.3.1 (#83, base 034da30) and 5.2.2 (#68,
d195988). Follow G4 to G6 in the [terms](../terms-of-reference.md), the
[design](../jobsworth-design.md) and
[ADR 0001](../adrs/adr-0001-scanner-and-policy-boundary.md). The external Cargo
candidate is #79 at 2784fed. Use Axinite main at
`994fea6d4870eaf15fc4d11981464cd6426986ab`.

## Constraints

This evidence milestone keeps the existing dependency-health and ancestry
controls intact. No consumer execution, fetching dependencies, scanning, grant
creation, workflow or production edits. Never publish private paths, source
URLs or raw reports. Keep the task open pending real shadow parity.

## Tolerances (exception triggers)

Allow two non-plan Markdown files and 160 added guide lines. Reuse the existing
Cargo projection receipt. Record any expansion and alternatives.

## Risks

A lock inventory can overstate graph coverage. Treat unbound selections,
missing metadata and unproven workspace ownership as unknown. Do not count a
source patch as an authenticated graph edge.

## Verification plan

1. Verify the detached consumer revision with `git rev-parse HEAD`. Hash
   the root manifest and lock bytes with `sha256sum`. Compare the lock digest
   with the #79 receipt. Record any mismatch before further use.
2. Use CodeGraph to identify existing graph and removal controls. Reconcile
   declared roots and exclusions with available capture evidence. For each
   admitted graph require a unique selection and source-qualified edges. An
   absent graph cannot prove a universal path. Check an omitted capture and
   changed selection independently of the positive inventory count.
3. Record the comparison and outstanding controls in a linked pilot note.
   Run `make fmt`, `make check-fmt`, `make markdownlint` and `make nixie` in
   order. Verify links and unchanged consumer status. Revert the note and its
   link together to recover.

## Progress

- [x] 2026-12-30 03:54 UTC. Confirmed detached Axinite revision.
- [x] 2026-12-30 03:59 UTC. Verified available evidence and documented limits.
- [x] 2026-12-30 03:59 UTC. All four documentation gates passed.
- [x] 2026-12-30 04:29 UTC. Published [#92][pr] and addressed its
  [inventory assessment][review] by replaying nine locks in clean checkouts.
- [ ] Obtain review of the revised comparison before merging.

[pr]: https://github.com/leynos/jobsworth/pull/92
[review]: https://github.com/leynos/jobsworth/pull/92#issuecomment-8209856169

## Surprises & discoveries

The local bare repository lacked the current main object. Fetching the single
verified commit allowed a detached checkout.

## Decision log

Keep the witness on #83 and reference #79 externally. This avoids combining
independent implementation branches merely to record evidence.

## Outcomes & retrospective

The [comparison](../axinite-inventory.md) covers nine lock projections across
20 manifests. Nine exclusions and two additional manifests lack tracked
adjacent locks. No consumer graph receipt was supplied. Keep the prescribed
shadow comparison open.

## Revision note

Two reviewers required explicit selection multiplicities before deduplication.
Record owner, exclusions, target, flags, patches, lock digests and source twins
where known. Identify each retained control and failure consequence. Use a
successful fixture capture to check omitted or changed selections separately.
Two missing captures alone cannot establish discrimination.

## Replay commands

From a fresh, detached Jobsworth candidate checkout, export `AX` as the
absolute path to the detached consumer checkout. Set `python` to the absolute
path of CPython 3.14.7. Run in Bash. Only the candidate is imported. Both
checkouts passed the initial and final cleanliness checks. The output lists the
root manifest digest, then the owner label, row count, distinct triple count,
distinct pair count and lock digest for comparison with Table 1. The pruned
helper appears separately. Missing locks print `absent`.

```bash
set -eo pipefail
test "$(git rev-parse HEAD)" = 2784fed26298b9c5f4be18293517e6a77936896a
test "$(git -C "$AX" rev-parse HEAD)" = 994fea6d4870eaf15fc4d11981464cd6426986ab
clean() {
    state=$(git -C "$1" status --porcelain)
    test -z "$state"
}
clean .
clean "$AX"
git -C "$AX" ls-files -z -- '*Cargo.toml' '*Cargo.lock' |
  "$python" -IB -c '
import hashlib, os, sys, tomllib
from pathlib import Path
assert sys.version_info[:3] == (3, 14, 7)
sys.path.insert(0, str(Path.cwd()))
from jobsworth.cargo_lock import inventory

root = Path(os.environ["AX"])
files = {Path(os.fsdecode(p)) for p in sys.stdin.buffer.read().split(b"\0") if p}
omit = {"target", "node_modules", ".cache", ".venv", ".uv-cache", ".uv-tools"}
dirs = {p.parent for p in files if p.name == "Cargo.toml"
        and p.parts[0] != "crates" and not omit.intersection(p.parts)}
manifest = (root / "Cargo.toml").read_bytes()
print(hashlib.sha256(manifest).hexdigest())
excluded = list(map(Path, tomllib.loads(manifest.decode())["workspace"]["exclude"]))
owners = [Path("."), *excluded]
extra = sorted(dirs.difference(owners), key=lambda p: p.as_posix())
assert len(dirs) == 19 and len(extra) == 4 and len(set(owners)) == 16
for i, owner in enumerate(owners + extra):
    label = "Root" if not i else i - 1 if i <= 15 else "ABCD"[i - 16]
    assert owner / "Cargo.toml" in files
    if owner not in dirs:
        print(label, "pruned")
    lock = owner / "Cargo.lock"
    if lock not in files:
        print(label, "absent")
        continue
    raw = (root / lock).read_bytes()
    rows = tomllib.loads(raw.decode())["package"]
    expected = {(r["name"], r["version"], r.get("source")) for r in rows}
    result = inventory(raw)
    assert result and result.digest == hashlib.sha256(raw).hexdigest()
    assert {(r.name, r.version, r.source) for r in result.rows} == expected
    assert len(rows) == len(expected) == len({r[:2] for r in expected})
    print(label, len(rows), len(expected), len({r[:2] for r in expected}), result.digest)
'
clean "$AX"
clean .
```
