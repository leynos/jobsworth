"""Check jobsworth.go_inventory against independently constructed records.

Construct expected rows before rendering their directives. Comparing original
and permuted inputs detects lost declarations and unused replacements while
allowing the raw input digests to change.
"""

import base64
import dataclasses as dc
import hashlib

import hypothesis as hyp
from hypothesis import strategies as st

from jobsworth.go_inventory import Declaration, Inventory, inventory_go
from jobsworth.go_manifest import Coordinate, Manifest, Replacement

_HEADER = b"module example.org/app\ngo 1.24.0\n"
_VERSION = "v1.0.0"


@dc.dataclass(frozen=True, slots=True)
class Case:
    """One requirement together with its expected effect and source lines."""

    row: Declaration
    required: str
    replacements: tuple[Replacement, ...]
    sums: tuple[str, ...]


def _digest(token: str) -> str:
    """Build a different h1 value per key, e.g. for a manifest and an archive.

    Returns
    -------
    str
        Synthetic canonical checksum.
    """
    return "h1:" + base64.b64encode(hashlib.sha256(token.encode()).digest()).decode()


def _evidence(
    draw: st.DrawFn, target: Coordinate
) -> tuple[list[str | None], list[str]]:
    """Construct independent archive and manifest records for one destination.

    Returns
    -------
    tuple
        Two optional checksums and the corresponding input lines.
    """
    sums = []
    evidence = []
    for suffix in ("", "/go.mod"):
        key = f"{target.path} {target.version}{suffix}"
        checksum = None
        if target.version and draw(st.booleans()):
            checksum = _digest(key)
            sums.append(f"{key} {checksum}")
        evidence.append(checksum)
    return evidence, sums


def _directives(
    draw: st.DrawFn, original: Coordinate, index: int
) -> tuple[tuple[Replacement, ...], Replacement | None]:
    """Pair candidate directives with the expected winner by construction.

    Returns
    -------
    tuple
        Ordered directives and the effective substitution, if any.
    """
    wildcard = Replacement(
        Coordinate(original.path, None), Coordinate(f"../local{index}", None)
    )
    exact = Replacement(original, Coordinate(f"example.org/fork{index}", "v1.2.0"))
    return draw(
        st.sampled_from([
            ((), None),
            ((wildcard,), wildcard),
            ((exact,), exact),
            ((wildcard, exact), exact),
        ])
    )


@st.composite
def _case(draw: st.DrawFn, index: int) -> Case:
    """Build a known decision first, then render the corresponding directives.

    Returns
    -------
    Case
        Expected row and input declarations for one unique module.
    """
    path = f"example.org/lib{index}"
    original = Coordinate(path, _VERSION)
    indirect = draw(st.booleans())
    required = f"require {path} {_VERSION}" + (" // indirect" if indirect else "")
    directives, winner = _directives(draw, original, index)
    target = original if winner is None else winner.new
    evidence, sums = _evidence(draw, target)
    row = Declaration(original, indirect, winner, evidence[0], evidence[1])
    return Case(row, required, directives, tuple(sums))


def _line(item: Replacement) -> str:
    """Render a replacement, preserving an absent wildcard version.

    Returns
    -------
    str
        One directive, e.g. replace example.org/lib => ../local.
    """
    old = f"{item.old.path} {item.old.version or ''}".strip()
    new = f"{item.new.path} {item.new.version or ''}".strip()
    return f"replace {old} => {new}"


def _check_inventory(
    lines: list[str], sums: list[str], manifest: Manifest, rows: tuple[Declaration, ...]
) -> None:
    """Compare every field, including the raw hashes of this permutation."""
    data = _HEADER + "\n".join(lines).encode()
    checksums = "\n".join(sums).encode()
    expected = Inventory(
        hashlib.sha256(data).hexdigest(),
        hashlib.sha256(checksums).hexdigest(),
        manifest,
        rows,
    )
    actual = inventory_go(data, checksums, ownership="standalone")
    assert actual == expected, "complete inventory differs from generated projection"
    used = {row.replacement for row in rows if row.replacement is not None}
    unused = set(actual.manifest.replacements) - used
    assert unused == set(manifest.replacements) - used, "unused redirects changed"
    assert len(unused) == len(manifest.replacements) - len(used), "unused count changed"


def _manifest(cases: list[Case], rows: tuple[Declaration, ...]) -> Manifest:
    """Retain a guaranteed unused directive even for an empty requirement set.

    Returns
    -------
    Manifest
        Expected declared records, ordered by construction.
    """
    redirects = [item for case in cases for item in case.replacements]
    redirects.append(
        Replacement(
            Coordinate("example.org/unused", None), Coordinate("../unused", None)
        )
    )
    return Manifest(
        "example.org/app",
        "1.24.0",
        tuple((row.original, row.indirect) for row in rows),
        tuple(redirects),
    )


@hyp.given(data=st.data(), count=st.integers(min_value=0, max_value=6))
def test_complete_projection(data: st.DataObject, count: int) -> None:
    """Verify every generated row and unused redirect before and after shuffling."""
    cases = [data.draw(_case(i)) for i in range(count)]
    rows = tuple(case.row for case in cases)
    manifest = _manifest(cases, rows)
    requirements = [case.required for case in cases]
    replacements = [_line(item) for item in manifest.replacements]
    sums = [line for case in cases for line in case.sums]
    _check_inventory(requirements + replacements, sums, manifest, rows)
    shuffled = data.draw(st.permutations(requirements)) + data.draw(
        st.permutations(replacements)
    )
    _check_inventory(shuffled, data.draw(st.permutations(sums)), manifest, rows)
