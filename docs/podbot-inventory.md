# Podbot inventory witness

This [5.3.2](roadmap.md) witness establishes agreement on 508 package
identities. Keep the existing Podbot gate. The replay measured lock decoding
only. No native report, feed, scanner pin, policy snapshot, evaluation time,
accepted occurrences or audit decisions were available for comparison.

## Inputs and result

The
[consumer](https://github.com/leynos/podbot/tree/700a171b9d0d3be9fc0e64dd4e8471ca9e1a4e58)
has one tracked Cargo manifest and one tracked lock. Both are at repository
root. The manifest declares package `podbot` version `0.1.0` and no
`[workspace]` table. There are no explicit member, default-member or exclusion
lists and no other tracked Cargo roots. Metadata membership remains unverified.

| Input or projection | Size          | SHA-256                                                            |
| ------------------- | ------------- | ------------------------------------------------------------------ |
| Cargo.toml          | 4,652 bytes   | `3bfbab1d6155b06a0a8223ac93e7f6a1d06cfdb29d9b313cf612c812b22dddfd` |
| Cargo.lock          | 128,009 bytes | `3af654e400ef5ee1e059169958f1a2bee5a55c31cf96f94d7a58e68c178db7f9` |
| Package rows        | 508           | `b8b536b58827a688979e283fd4ef9eb4ae8c2e3d6b68c299eb9f8734c6ccf42b` |
| Unused patches      | 0             | `4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945` |

The
[candidate](https://github.com/leynos/jobsworth/tree/2784fed26298b9c5f4be18293517e6a77936896a)
returned 507 registry rows and one source-free row matching the root name and
version. That match alone cannot prove a local manifest path. Version-four lock
records cannot establish which features or platform were selected.

## Repeat the comparison

Use clean checkouts at the linked commits. Export `PODBOT` and `CANDIDATE` to
their absolute directories. From outside both trees, use a prepared CPython
3.14.7 candidate environment. Compare the tracked file list and byte digests
with the table before reading either file.

```sh
set -eu
test "$(git -C "$PODBOT" rev-parse HEAD)" = 700a171b9d0d3be9fc0e64dd4e8471ca9e1a4e58
test "$(git -C "$CANDIDATE" rev-parse HEAD)" = 2784fed26298b9c5f4be18293517e6a77936896a
git -C "$PODBOT" ls-files -- Cargo.toml Cargo.lock '*/Cargo.toml' '*/Cargo.lock'
sha256sum "$PODBOT/Cargo.toml" "$PODBOT/Cargo.lock"
"$CANDIDATE/.venv/bin/python" -I -B - <<'PY'
import collections, hashlib, json, os, sys, tomllib
from pathlib import Path

root = Path(os.environ["CANDIDATE"])
sys.path.insert(0, str(root))
from jobsworth import cargo_lock

assert Path(cargo_lock.__file__).resolve() == root / "jobsworth/cargo_lock.py"
raw = (Path(os.environ["PODBOT"]) / "Cargo.lock").read_bytes()
def project(data):
    result = cargo_lock.inventory(data)
    assert result and result.rows and result.digest == hashlib.sha256(data).hexdigest()
    doc = tomllib.loads(data.decode())
    unused = doc.get("patch", {}).get("unused", [])
    for records, rows in [(doc["package"], result.rows), (unused, result.unused_patches)]:
        expected = collections.Counter((r["name"], r["version"], r.get("source")) for r in records)
        actual = collections.Counter((r.name, r.version, r.source) for r in rows)
        assert actual == expected
        if data == raw:
            encoded = json.dumps(sorted(actual.elements()), separators=(",", ":")).encode()
            print(len(rows), hashlib.sha256(encoded).hexdigest())
    return result

result = project(raw)
header, *blocks = raw.split(b"[[package]]")
assert len(blocks) == len(result.rows) == 508 and not result.unused_patches

def assemble(parts):
    return b"[[package]]".join([header, *parts])

reverse = project(assemble(blocks[::-1]))
assert reverse.rows == result.rows and reverse.digest != result.digest
drop = project(assemble(blocks[:-1]))
assert len(drop.rows) == 507 and drop.digest != result.digest
assert cargo_lock.inventory(raw[:raw.rindex(b"[[package]]") + 9]) is None
assert cargo_lock.inventory(assemble(blocks + blocks[:1])) is None
row = next(block for block in blocks if b"registry+" in block)
source = tomllib.loads(row.decode())["source"].encode()
variant = row.replace(source, b"registry+https://example.invalid/index", 1)
changed = project(raw.replace(row, variant, 1))
assert len(changed.rows ^ result.rows) == 2
both = project(assemble([*blocks, variant]))
assert len(both.rows) == 509 and both.rows == result.rows | changed.rows
print("all six controls passed")
PY
```

Compare both printed digests with the table. The projection preserves
multiplicity. Both decoders use `tomllib`, so this cannot independently
establish parser correctness.

Six in-memory controls exercised the same bytes. Reversing package blocks
preserved identities and changed the raw digest. Removing the last complete
block produced a valid 507-row inventory with a different digest. Truncating
inside the last package header and duplicating the first block each rejected
the whole input. Substituting `registry+https://example.invalid/index` in one
registry row changed exactly one identity. Appending that variant beside its
original admitted both distinct sources with the same name and version.

## Retained controls

The
[consumer contract tests](https://github.com/leynos/podbot/blob/700a171b9d0d3be9fc0e64dd4e8471ca9e1a4e58/tests/make_audit_target.rs)
use fake Cargo. The following comparison is static. No consumer executable or
workflow ran.

| Contract         | Existing witness                                                | Candidate evidence                                               |
| ---------------- | --------------------------------------------------------------- | ---------------------------------------------------------------- |
| Root selection   | One `cargo audit` invocation at the workspace root              | One root lock decoded. No invocation parity measured.            |
| Membership       | Manifests absent from workspace metadata do not add invocations | No metadata capture. Root inventory cannot replace this control. |
| Metadata failure | Make fails before invoking the audit                            | No metadata failure status measured.                             |
| Audit failure    | Make propagates failure after the single invocation             | No audit status or finding comparison.                           |

A complete shadow run still requires matching workspace selection, native
evidence, decisions and failure behaviour. Nothing here changes required checks
or authorizes an exception.
