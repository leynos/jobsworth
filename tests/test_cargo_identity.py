"""Check the exact Cargo name grammar through public inventory admission.

The cargo_lock adapter validates all package rows before cargo_binding can
compare a selection from cargo_graph. A malformed unrelated name invalidates
the entire inventory. Accepted names must keep their original spelling.
"""

import json

import hypothesis as hp
import pytest
from hypothesis import strategies as st

from jobsworth.cargo_binding import (
    Binding,
    Inventory,
    LocalManifest,
    SelectedPackage,
    Selection,
    State,
    select_reference,
)
from jobsworth.cargo_lock import Reference, inventory


def _lock(name: str) -> bytes:
    """Supply an unrelated package beside a known valid local record.

    Returns
    -------
    bytes
        Original UTF-8 bytes containing both records.
    """
    return f"""version=4
[[package]]
name="root"
version="1.0.0"
[[package]]
name="{name}"
version="1.0.0"
""".encode()


@pytest.mark.parametrize(
    "name",
    ["1bad", "-bad", "\u200cbad", "\u200dbad", "bad.name", "bad!", "bad²", "²bad"],
)
def test_invalid_name(name: str) -> None:
    """Reject the whole lock even if the invalid package is unrelated."""
    assert inventory(_lock(name)) is None, "Invalid Cargo name admitted"


@pytest.mark.parametrize(
    "name", ["_good", "good-1", "λ", "cafe\u0301", "a\u200cb", "a\u200db"]
)
def test_valid_name(name: str) -> None:
    """Retain the literal name after checking start and continuation rules."""
    lock = inventory(_lock(name))
    assert lock is not None, "Valid Cargo name rejected"
    assert Reference(name, "1.0.0") in lock.rows, "Name was rewritten"


@pytest.mark.parametrize(
    ("digest", "expected"),
    [
        ("a" * 64, Binding(State.SELECTED, "package")),
        ("b" * 64, Binding(State.UNKNOWN)),
    ],
)
def test_domain_selection(digest: str, expected: Binding) -> None:
    """Compare admitted identities without decoding any wire formats."""
    ref = Reference("local", "1.0.0", None, "/workspace/Cargo.toml")
    package = SelectedPackage(
        "package",
        Reference("local", "1.0.0"),
        LocalManifest("/workspace/Cargo.toml", "/workspace"),
    )
    selection = Selection(digest, (package,))
    admitted = Inventory("a" * 64, frozenset({Reference("local", "1.0.0")}))
    assert select_reference(ref, admitted, selection) == expected, (
        "Incorrect domain result"
    )


@hp.given(st.text(max_size=35))
def test_generated_name(name: str) -> None:
    """Unicode spelling survives admission, including hyphens and join controls."""
    # Probe each continuation independently using a valid identifier prefix.
    valid = name[:1].isidentifier() and all(
        char in "-\u200c\u200d" or ("a" + char).isidentifier() for char in name[1:]
    )
    quoted = json.dumps(name, ensure_ascii=False)
    raw = f'version=4\n[[package]]\nname={quoted}\nversion="1.0.0"\n'
    admitted = inventory(raw.encode())
    assert (admitted is not None) == valid, "Unexpected name grammar"
    if admitted is not None:
        names = {row.name for row in admitted.rows}
        assert name in names, "Original name lost"


@hp.given(st.integers(0, 100000), st.integers(0, 9999))
def test_version_boundaries(major: int, patch: int) -> None:
    """Preserve SemVer build digits but reject zero-prefixed core numbers."""
    version = f"{major}.1.{patch}-rc.{patch}+build.0{major}"
    template = b'version=4\n[[package]]\nname="lib"\nversion="%s"\n'
    assert inventory(template % version.encode()) is not None, "Valid version rejected"
    assert inventory(template % f"0{version}".encode()) is None, "Invalid major"


@hp.given(
    st.sampled_from(["git", "registry"]),
    st.integers(0, 65),
    st.sampled_from(["a", "-", "_"]),
    st.sampled_from([0, 1, 443, 65535, 65536]),
)
def test_authority_boundaries(kind: str, width: int, prefix: str, port: int) -> None:
    """Source authorities require complete bounded labels and a nonzero port."""
    label = prefix + "x" * width
    source = f"{kind}+https://{label}.example:{port}/index"
    if kind == "git":
        source += "#" + "a" * 40
    raw = f'version=4\n[[package]]\nname="lib"\nversion="1.0.0"\nsource="{source}"\n'
    valid = prefix == "a" and width < 63 and 0 < port <= 65535
    assert (inventory(raw.encode()) is not None) == valid, "Authority mismatch"


@pytest.mark.parametrize(
    "version",
    [
        "01.0.0",
        "1.00.0",
        "1.0.01",
        "1.0.0-01",
        "1.0.0-a..b",
        "1.0.0+build_1",
        "1.0.0+build.",
    ],
)
def test_bad_version(version: str) -> None:
    """One invalid version invalidates all otherwise valid rows."""
    _reject_alias(version)


@pytest.mark.parametrize(
    "source",
    [
        "registry+https:///",
        "registry+https://.invalid/repo",
        "registry+https://example.org:invalid/x",
        "registry+https://example.org:0/x",
        "registry+https://example.org:/x",
        "registry+https://" + ".".join(["a" * 63] * 3 + ["b" * 62]) + "/x",
        "git+https:///#" + "1" * 40,
    ],
)
def test_bad_source(source: str) -> None:
    """An empty or malformed authority must invalidate the full inventory."""
    _reject_alias("1.0.0", source)


def _reject_alias(version: str, source: str | None = None) -> None:
    """Reject the entire inventory when a second package has invalid coordinates."""
    row = f'[[package]]\nname="alias"\nversion="{version}"\n'
    if source is not None:
        row += f'source="{source}"\n'
    assert inventory(_lock("lib") + row.encode()) is None, "Malformed alias accepted"
