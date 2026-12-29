"""Exercise jobsworth.go_inventory against native Go declaration evidence.

Compare declared coordinates and replacements with the offline go mod edit
JSON fixture. Independently check admission boundaries, checksum attribution
and exact replacement precedence at the public inventory_go entry point.
"""

import hashlib
import json
from pathlib import Path

import hypothesis
import pytest
from hypothesis import strategies as st
from pytest_bdd import given, scenario, then, when

from jobsworth.go_inventory import Inventory, inventory_go

_FIXTURE = Path(__file__).parent / "fixtures" / "go"
_DATA = (_FIXTURE / "inventory.mod").read_bytes()
_HEADER = b"module example.org/app\ngo 1.24.0\n"
_HASH = b"h1:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
_SUM = b"example.org/fork v1.1.0 " + _HASH + b"\n"


def _read(data: bytes = _DATA, sums: bytes | None = None) -> Inventory:
    """Supply explicit standalone ownership.

    Returns
    -------
    Inventory
        Parsed standalone fixture.
    """
    return inventory_go(data, sums, ownership="standalone")


def test_native_manifest() -> None:
    """Compare every declaration with Go's offline JSON projection."""
    native = json.loads((_FIXTURE / "inventory.json").read_bytes())
    result = _read()
    assert result.manifest_digest == hashlib.sha256(_DATA).hexdigest(), (
        "manifest digest changed"
    )
    assert result.sum_digest is None, "unexpected sum provenance"
    assert result.manifest.module == native["Module"]["Path"], "module differs from Go"
    assert result.manifest.go == native["Go"], "language version differs from Go"
    assert [
        (row.original.path, row.original.version, row.indirect)
        for row in result.declarations
    ] == [
        (r["Path"], r["Version"], r.get("Indirect", False)) for r in native["Require"]
    ], "requirements differ from Go"
    assert [
        (r.old.path, r.old.version, r.new.path, r.new.version)
        for r in result.manifest.replacements
    ] == [
        (
            r["Old"]["Path"],
            r["Old"].get("Version"),
            r["New"]["Path"],
            r["New"].get("Version"),
        )
        for r in native["Replace"]
    ], "replacement pairs differ from Go"
    assert [row.gap for row in result.declarations] == [
        "missing_archive",
        "local_replacement",
        "missing_archive",
    ], "missing sums lost a gap"


def test_exact_precedence() -> None:
    """Do not chain through another directive or prefer the wildcard."""
    result = _read(sums=_SUM)
    assert result.sum_digest == hashlib.sha256(_SUM).hexdigest(), (
        "checksum digest changed"
    )
    exact, local, raw = result.declarations
    assert exact.effective.path == "example.org/fork", "wrong replacement target"
    assert exact.gap is None, "archive evidence missing"
    assert local.effective.path == "../fork", "relative path changed"
    assert local.effective.version is None, "local version fabricated"
    assert raw.original == raw.effective, "unredirected path changed"


def test_wrong_version() -> None:
    """Do not conflate an archive at another revision and manifest evidence."""
    sums = _SUM.replace(b"1.1.0", b"1.1.1") + _SUM.replace(b"1.1.0", b"1.1.0/go.mod")
    row = _read(sums=sums).declarations[0]
    assert row.manifest_sum == _HASH.decode(), "manifest sum lost"
    assert row.archive is None, "unrelated archive accepted"
    assert row.gap == "missing_archive", "missing gap"


@hypothesis.given(
    directives=st.permutations(_DATA.splitlines()[10:14]), exact=st.booleans()
)
def test_linear_lookup(directives: list[bytes], *, exact: bool) -> None:
    """Compare single-hop results with an independent linear selector."""
    version = b"v1.2.3" if exact else b"v1.2.4"
    manifest = (
        _HEADER
        + b"require example.org/Lib "
        + version
        + b"\nreplace (\n"
        + b"\n".join(directives)
        + b"\n)"
    )
    result = _read(manifest)
    applicable = [
        r
        for r in result.manifest.replacements
        if r.old.path == "example.org/Lib" and r.old.version in {None, version.decode()}
    ]
    expected = max(applicable, key=lambda r: r.old.version is not None)
    (row,) = result.declarations
    assert row.replacement == expected, "replacement differs from linear lookup"


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (b"", "missing_header"),
        (_HEADER + b"require example.org/lib v1.0.0+build", "version"),
        (_HEADER + b"replace example.org/a => example.org/b v1.0.0+build", "version"),
        (_HEADER + b"go 1.24", "header"),
        (_HEADER + b"toolchain go1.24.0", "unsupported_directive"),
        (_HEADER + b"require (", "unclosed_block"),
        (_HEADER + b"require invalid", "require_fields"),
        (_HEADER + b"require example.org/Bad v1", "version"),
        (_HEADER + b"require example.org/Foo 1.0.0", "version"),
        (_HEADER + b"require example.org/Foo v2.0.0", "major"),
        (_HEADER + b"require example.org/v1 v1.0.0", "path"),
        (_HEADER + b"require example.org/lib/v01 v1.0.0", "path"),
        (_HEADER + b"require Example.org/lib v1.0.0", "path"),
        (_HEADER + b"require gopkg.in/yaml.v2 v2.4.0", "path"),
        (_HEADER.replace(b"1.24.0", b"1.16"), "go_version"),
        (_HEADER + b"require nohost v1.0.0", "path"),
        (_HEADER + b"require example.org/.bad v1.0.0", "path"),
        (_HEADER + b"replace example.org/a => unknown", "local_path"),
        (_HEADER + b"replace a => b => c", "replace_fields"),
        (_HEADER + b"replace => x", "replace_fields"),
        (_DATA + b"replace example.org/local => ./a", "duplicate_replace"),
        (_DATA + b"require example.org/local v0.2.1", "duplicate_requirement"),
        (_HEADER.replace(b"1.24.0", b"1.27"), "go_version"),
        (b"x" * ((1 << 20) + 1), "input_limit"),
        (b"\n" * 8193, "line_limit"),
        (b" " * 4097, "width_limit"),
        (b"\x00", "encoding"),
        (b"\r", "encoding"),
    ],
)
def test_bad_manifest(data: bytes, reason: str) -> None:
    """Fail atomically with a stable rejection reason."""
    with pytest.raises(ValueError, match=f"^{reason}$"):
        _read(data)


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (_SUM + _SUM, "duplicate_sum"),
        (b"x", "sum_fields"),
        (_SUM.replace(b"h1:", b"h2:"), "sum_digest"),
        (_SUM.replace(b"A=", b"B="), "sum_digest"),
    ],
)
def test_bad_sums(data: bytes, reason: str) -> None:
    """Do not silently skip malformed supplied evidence."""
    with pytest.raises(ValueError, match=f"^{reason}$"):
        _read(sums=data)


def test_unknown_owner() -> None:
    """An unbound owner cannot produce a standalone result."""
    with pytest.raises(ValueError, match=r"^unsupported_ownership$"):
        inventory_go(_DATA, None, ownership="unknown")


@scenario("features/go_inventory.feature", "A replacement changes the archive key")
def test_replacement() -> None:
    """Exercise exact archive identity through the public entry point."""


@given("only the original archive has a sum", target_fixture="original_sum")
def original_archive() -> bytes:
    """Supply the original checksum.

    Returns
    -------
    bytes
        One unrelated checksum record.
    """
    return _SUM.replace(b"fork v1.1.0", b"Lib v1.2.3")


@when("both exact and wildcard directives apply", target_fixture="inventory")
def read_manifest(original_sum: bytes) -> Inventory:
    """Read the fixed manifest.

    Returns
    -------
    Inventory
        Selected declarations.
    """
    return _read(sums=original_sum)


@then("the exact target lacks an archive checksum")
def assert_missing(inventory: Inventory) -> None:
    """Require a separate archive for the replacement."""
    row = inventory.declarations[0]
    assert row.effective.path == "example.org/fork", "wildcard won"
    assert row.gap == "missing_archive", "original sum leaked"


@pytest.mark.parametrize("version", [b"1.17", b"1.20", b"1.21.1", b"1.26.10"])
def test_input_versions(version: bytes) -> None:
    """Preserve the exact language directive, even without dependencies."""
    header = _HEADER.replace(b"1.24.0", version).replace(b"\n", b"\r\n")
    result = _read(header, b"")
    assert result.manifest.go == version.decode(), "language version changed"
    assert not result.declarations, "phantom declarations"
    assert result.sum_digest == hashlib.sha256(b"").hexdigest(), (
        "empty sum treated as absent"
    )


def test_size_boundary() -> None:
    """Admit exactly one MiB and reject the first additional byte."""
    comment = b"//" + b"x" * 4093 + b"\n"
    data = _HEADER.ljust(4095, b" ") + b"\n" + comment * 255
    assert len(data) == 1 << 20, "incorrect boundary size"
    assert _read(data).manifest.module == "example.org/app", "boundary module changed"
    with pytest.raises(ValueError, match=r"^input_limit$"):
        _read(data + b" ")


def test_wrong_version_replacement() -> None:
    """Keep the original when only a different version was redirected."""
    data = (
        _HEADER
        + b"require example.org/Lib v1.2.3\nreplace example.org/Lib v1.2.4 => ../x\n"
    )
    (entry,) = _read(data, original_archive()).declarations
    assert entry.replacement is None, "unrelated replacement applied"
    assert entry.effective == entry.original, "original identity lost"
    assert entry.archive == _HASH.decode(), "original checksum lost"


@pytest.mark.parametrize(
    ("comment", "expected"),
    [
        (b"indirect", True),
        (b"indirect;", False),
        (b"indirect;\tabc", True),
        (b"indirect; other", True),
        (b"indirect;other", False),
        (b"indirect ; other", False),
        (b"indirect text", False),
    ],
)
def test_indirect_spelling(comment: bytes, *, expected: bool) -> None:
    """Distinguish a native indirect annotation from arbitrary prose."""
    data = _HEADER + b"require example.org/lib v1.2.3 // " + comment + b"\n"
    (entry,) = _read(data).declarations
    assert entry.indirect is expected, "indirect annotation differs from Go"


def test_line_limit_inclusive() -> None:
    """Admit exactly 8,192 physical lines including the headers."""
    data = _HEADER + b"// padding\n" * 8190
    assert _read(data).manifest.module == "example.org/app", "line limit excluded"


def test_width_limit_inclusive() -> None:
    """Admit a 4,096-character comment without counting its line ending."""
    data = _HEADER + b"//" + b"x" * 4094 + b"\n"
    assert _read(data).manifest.module == "example.org/app", "width limit excluded"
