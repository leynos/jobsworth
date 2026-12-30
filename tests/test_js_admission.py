"""Check workspace ownership and wire limits through both public adapters.

Use dependency-free roots so the empty inventory diagnostic witnesses
successful admission before any reachability or registry concerns.
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.js_graph import Inventory, InventoryError
from jobsworth.js_inventory import admit_npm, admit_pnpm
from jobsworth.js_workspace import satisfies
from tests.test_js_inventory import encode


def _npm(packages: dict[str, object]) -> bytes:
    """Encode the supplied package-lock v3 table.

    Returns
    -------
    A JSON lock for the npm adapter.
    """
    return encode({"lockfileVersion": 3, "packages": packages})


@pytest.mark.parametrize(("size", "error"), [(1024, "empty"), (1025, "malformed")])
def test_name_boundary(size: int, error: str) -> None:
    """Check that the root package name reaches the text length guard."""
    root = {"name": "a" * size}
    result = admit_npm({".": encode(root)}, _npm({"": root}))
    assert result == Inventory(errors=(error,)), "package name length changed"


def test_item_limits() -> None:
    """Keep the byte count small enough to isolate the item count."""
    payload = [0] * 100_001
    manifests = {".": b"{}"}
    expected = Inventory(errors=("limit",))
    result = admit_npm(manifests, _npm({"": {}, "payload": payload}))
    assert result == expected, "JSON traversal admitted too many values"
    yaml = encode({"lockfileVersion": "9.0", "payload": payload})
    assert admit_pnpm(manifests, yaml) == expected, "YAML event cap was lost"
    # Empty sequences cost two parse events but only one decoded value.
    events = encode({"payload": [[]] * 50_000})
    assert admit_pnpm(manifests, events) == expected, "YAML parsing exceeded its budget"


def test_root_link() -> None:
    """A matching root name does not authorize a self-link."""
    root = {"name": "app"}
    lock = _npm({"": root, "node_modules/app": {"link": True, "resolved": "."}})
    result = admit_npm({".": encode(root)}, lock)
    assert result == Inventory(errors=("ownership",)), "root became its own member"


def test_workspace_version() -> None:
    """A lock owner with another version cannot stand for this manifest."""
    root = {"workspaces": ["web"]}
    manifest = {"name": "web", "version": "1.0.0"}
    lock = _npm({
        "": root,
        "web": {**manifest, "version": "2.0.0"},
        "node_modules/web": {"link": True, "resolved": "web"},
    })
    result = admit_npm({".": encode(root), "web": encode(manifest)}, lock)
    assert result == Inventory(errors=("ownership",)), "owner version was ignored"


def test_pnpm_metadata() -> None:
    """Keep mismatched names distinct from unsupported workspace keys."""
    key = "app@1.0.0"
    lock = {"lockfileVersion": "9.0", "importers": {".": {}}}
    manifests = {".": b"{}"}
    mismatch = encode({
        **lock,
        "packages": {key: {"name": "wrong"}},
        "snapshots": {key: {}},
    })
    result = admit_pnpm(manifests, mismatch)
    assert result == Inventory(errors=("conflict",)), "snapshot name mismatch"
    extra = admit_pnpm(manifests, encode(lock), b'{"unknown": true}')
    assert extra == Inventory(errors=("unsupported-feature",)), "unknown workspace key"


@given(
    labels=st.lists(st.integers(1, 10), unique=True, min_size=2, max_size=5),
    mode=st.sampled_from((
        "exact",
        "wildcard",
        "overlap",
        "repeat",
        "missing",
        "duplicate",
        "nested",
    )),
)
def test_unique_owner(labels: list[int], mode: str) -> None:
    """Check both formats against an independent count of member claims."""
    paths = [f"apps/pkg{i}" for i in labels]
    names = [f"pkg{i}" for i in labels]
    patterns = {
        "wildcard": ["apps/*"],
        "overlap": ["apps/*", paths[0]],
        "repeat": [*paths, paths[0]],
        "missing": paths[1:],
    }.get(mode, paths)
    if mode == "duplicate":
        names[-1] = names[0]
    members: dict[str, dict[str, object]] = {
        path: {"name": name} for path, name in zip(paths, names, strict=True)
    }
    if mode == "nested":
        members[paths[0]]["workspaces"] = []
    _assert_ownership(members, patterns, _expected(members, patterns))


def _expected(members: dict[str, dict[str, object]], patterns: list[str]) -> Inventory:
    """Count ownership claims independently of the lock readers.

    Returns
    -------
    The rejection or the admitted workspace's empty diagnostic.
    """
    claims = {patterns.count(path) + patterns.count("apps/*") for path in members}
    names = {row["name"] for row in members.values()}
    flat = all("workspaces" not in row for row in members.values())
    valid = claims == {1} and len(names) == len(members) and flat
    return Inventory(errors=("empty" if valid else "ownership",))


def _assert_ownership(
    members: dict[str, dict[str, object]], patterns: list[str], expected: Inventory
) -> None:
    """Compare equivalent npm and pnpm workspace declarations."""
    files = {path: encode(member) for path, member in members.items()}
    pnpm = encode({
        "lockfileVersion": "9.0",
        "importers": {key: {} for key in [".", *members]},
    })
    workspace = encode({"packages": patterns})
    pnpm_result = admit_pnpm({".": b"{}", **files}, pnpm, workspace)
    assert pnpm_result == expected, "pnpm ownership disagreed with the claim counts"
    root = {"workspaces": patterns}
    links = {
        f"node_modules/{row['name']}": {"link": True, "resolved": path}
        for path, row in members.items()
    }
    npm = _npm({"": root, **members, **links})
    npm_result = admit_npm({".": encode(root), **files}, npm)
    assert npm_result == expected, "npm ownership disagreed with the claim counts"


@given(major=st.integers(1, 100), minor=st.integers(0, 100))
def test_simple_ranges(major: int, minor: int) -> None:
    """Verify exact, caret and tilde admission at their upper boundaries."""
    start = f"{major}.{minor}.0"
    for prefix, end in (
        ("", f"{major}.{minor}.1"),
        ("~", f"{major}.{minor + 1}.0"),
        ("^", f"{major + 1}.0.0"),
    ):
        satisfies(start, prefix + start)
        with pytest.raises(InventoryError, match=r"^conflict$"):
            satisfies(end, prefix + start)
