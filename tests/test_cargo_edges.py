"""Exercise expanded dependencies in receipt-bound Cargo graphs.

Always refresh the receipt after changes so malformed input reaches the
projection validator instead of failing its transport digest.
"""

import dataclasses as dc
import json

import pytest
from test_cargo_binding import (
    _LEAVES,
    _ROOT,
    _SELECTION,
    _receipt,
    selected_graph,
    workspace_bytes,
)

from jobsworth.cargo_graph import CargoPackage, bind_metadata


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("name", 3),
        ("pkg", None),
        ("dep_kinds", None),
        ("dep_kinds", []),
        ("dep_kinds", [None]),
        ("dep_kinds", [{"kind": None}]),
        ("dep_kinds", [{"target": None}]),
        ("dep_kinds", [{"kind": "unknown", "target": None}]),
        ("dep_kinds", [{"kind": [], "target": None}]),
        ("dep_kinds", [{"kind": "build", "target": "  "}]),
        ("dep_kinds", [{"kind": "dev", "target": False}]),
    ],
)
def test_invalid_edge(field: str, value: object) -> None:
    """An invalid expanded dependency invalidates the complete resolution."""
    doc = json.loads(workspace_bytes())
    doc["resolve"]["nodes"][0]["deps"][0][field] = value
    assert selected_graph(json.dumps(doc).encode()) is None, "Invalid edge admitted"


@pytest.mark.parametrize("field", ["name", "pkg", "dep_kinds"])
def test_missing_edge_field(field: str) -> None:
    """The compact dependency list cannot supply missing expanded evidence."""
    doc = json.loads(workspace_bytes())
    del doc["resolve"]["nodes"][0]["deps"][0][field]
    assert selected_graph(json.dumps(doc).encode()) is None, "Missing field admitted"


def test_workspace_cycle() -> None:
    """Two local roots form a cycle while sharing a dependency."""
    doc = json.loads(workspace_bytes())
    peer = CargoPackage(
        "peer", "peer", "1.0.0", None, "/work/peer/Cargo.toml", frozenset()
    )
    roots = frozenset({_ROOT, peer.identifier})
    selection = dc.replace(
        _SELECTION, roots=roots, packages=_SELECTION.packages | {peer}
    )
    doc["workspace_members"] = sorted(roots)
    doc["packages"].append({
        "id": peer.identifier,
        "name": peer.name,
        "version": peer.version,
        "source": None,
        "manifest_path": peer.manifest_path,
    })
    nodes = doc["resolve"]["nodes"]
    nodes[0]["dependencies"].append(peer.identifier)
    nodes[0]["deps"].append({
        "name": "peer",
        "pkg": peer.identifier,
        "dep_kinds": [{"kind": "build", "target": "cfg(unix)"}],
    })
    shared = min(_LEAVES)
    nodes.append({
        "id": peer.identifier,
        "features": [],
        "dependencies": [_ROOT, shared],
        "deps": [
            {
                "name": "back",
                "pkg": _ROOT,
                "dep_kinds": [{"kind": "dev", "target": None}],
            },
            {**nodes[0]["deps"][0], "name": "shared"},
        ],
    })
    raw = json.dumps(doc).encode()
    graph = bind_metadata(raw, selection, _receipt(raw, selection))
    assert graph is not None, "Closed cyclic workspace rejected"
    assert graph.roots == roots, "Workspace root lost"
    assert graph.edges[_ROOT] == _LEAVES | {peer.identifier}, "Forward edge lost"
    assert graph.edges[peer.identifier] == {_ROOT, shared}, "Back edge lost"


def test_alias_and_multiple_kinds() -> None:
    """An alias shares a destination, but every kind still needs evidence."""
    doc = json.loads(workspace_bytes())
    edges = doc["resolve"]["nodes"][0]["deps"]
    kinds = [{"kind": None, "target": None}, {"kind": "build", "target": "cfg(unix)"}]
    edges.append({**edges[0], "name": "renamed", "dep_kinds": kinds})
    graph = selected_graph(json.dumps(doc).encode())
    assert graph is not None, "Alias lost"
    assert graph.edges[_ROOT] == _LEAVES, "Alias changed adjacency"
    del kinds[1]["target"]
    assert selected_graph(json.dumps(doc).encode()) is None, "Later kind unchecked"


_MODES = [(False, False), (False, True), (True, False), (True, True)]


@pytest.mark.parametrize("requested", _MODES)
@pytest.mark.parametrize("recorded", _MODES)
def test_feature_receipts(
    requested: tuple[bool, bool], recorded: tuple[bool, bool]
) -> None:
    """Identical bytes and literal feature names cannot erase invocation flags."""
    raw = workspace_bytes()
    literal = dc.replace(
        _SELECTION,
        features=frozenset({"default", "all-features", "no-default-features"}),
    )
    expected = dc.replace(
        literal, no_default_features=requested[0], all_features=requested[1]
    )
    captured = dc.replace(
        literal, no_default_features=recorded[0], all_features=recorded[1]
    )
    result = bind_metadata(raw, expected, _receipt(raw, captured))
    assert (result is not None) == (requested == recorded), "Feature mode conflated"


@pytest.mark.parametrize("field", ["no_default_features", "all_features"])
def test_integer_flags(field: str) -> None:
    """Python compares zero equal to False, but neither side may coerce it."""
    raw = workspace_bytes()
    malformed = dc.replace(_SELECTION)
    object.__setattr__(malformed, field, 0)
    assert bind_metadata(raw, malformed, _receipt(raw)) is None, "Bad request accepted"
    assert bind_metadata(raw, _SELECTION, _receipt(raw, malformed)) is None, (
        "Bad receipt accepted"
    )
