"""Exercise expanded dependencies in receipt-bound Cargo graphs.

Always refresh the receipt after changes so malformed input reaches the
projection validator instead of failing its transport digest.
"""

import collections.abc as cabc
import dataclasses as dc
import json
import typing as typ

import pytest
from fixtures.cargo_workspace import (
    LEAVES,
    ROOT,
    SELECTION,
    bind_workspace,
    receipt,
)

from jobsworth.cargo_domain import CargoGraph, CargoPackage
from jobsworth.cargo_graph import bind_metadata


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
def test_invalid_edge(cargo_metadata: bytes, field: str, value: object) -> None:
    """An invalid expanded dependency invalidates the complete resolution."""
    doc = json.loads(cargo_metadata)
    doc["resolve"]["nodes"][0]["deps"][0][field] = value
    assert bind_workspace(json.dumps(doc).encode()) is None, "Invalid edge admitted"


@pytest.mark.parametrize("field", ["name", "pkg", "dep_kinds"])
def test_missing_edge_field(cargo_metadata: bytes, field: str) -> None:
    """The compact dependency list cannot supply missing expanded evidence."""
    doc = json.loads(cargo_metadata)
    del doc["resolve"]["nodes"][0]["deps"][0][field]
    assert bind_workspace(json.dumps(doc).encode()) is None, "Missing field admitted"


def test_workspace_cycle(cargo_metadata: bytes) -> None:
    """Two local roots form a cycle while sharing a dependency."""
    doc = json.loads(cargo_metadata)
    peer = CargoPackage(
        "peer", "peer", "1.0.0", None, "/work/peer/Cargo.toml", frozenset()
    )
    roots = frozenset({ROOT, peer.identifier})
    selection = dc.replace(SELECTION, roots=roots, packages=SELECTION.packages | {peer})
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
    shared = min(LEAVES)
    nodes.append({
        "id": peer.identifier,
        "features": [],
        "dependencies": [ROOT, shared],
        "deps": [
            {
                "name": "back",
                "pkg": ROOT,
                "dep_kinds": [{"kind": "dev", "target": None}],
            },
            {**nodes[0]["deps"][0], "name": "shared"},
        ],
    })
    raw = json.dumps(doc).encode()
    graph = bind_metadata(raw, selection, receipt(raw, selection))
    assert graph is not None, "Closed cyclic workspace rejected"
    assert graph.roots == roots, "Workspace root lost"
    assert graph.edges[ROOT] == LEAVES | {peer.identifier}, "Forward edge lost"
    assert graph.edges[peer.identifier] == {ROOT, shared}, "Back edge lost"


def test_alias_and_multiple_kinds(cargo_metadata: bytes) -> None:
    """An alias shares a destination, but every kind still needs evidence."""
    doc = json.loads(cargo_metadata)
    edges = doc["resolve"]["nodes"][0]["deps"]
    kinds = [{"kind": None, "target": None}, {"kind": "build", "target": "cfg(unix)"}]
    edges.append({**edges[0], "name": "renamed", "dep_kinds": kinds})
    graph = bind_workspace(json.dumps(doc).encode())
    assert graph is not None, "Alias lost"
    assert graph.edges[ROOT] == LEAVES, "Alias changed adjacency"
    del kinds[1]["target"]
    assert bind_workspace(json.dumps(doc).encode()) is None, "Later kind unchecked"


_MODES = [(False, False), (False, True), (True, False), (True, True)]


@pytest.mark.parametrize("requested", _MODES)
@pytest.mark.parametrize("recorded", _MODES)
def test_feature_receipts(
    cargo_metadata: bytes, requested: tuple[bool, bool], recorded: tuple[bool, bool]
) -> None:
    """Identical bytes and literal feature names cannot erase invocation flags."""
    raw = cargo_metadata
    literal = dc.replace(
        SELECTION,
        features=frozenset({"default", "all-features", "no-default-features"}),
    )
    expected = dc.replace(
        literal, no_default_features=requested[0], all_features=requested[1]
    )
    captured = dc.replace(
        literal, no_default_features=recorded[0], all_features=recorded[1]
    )
    result = bind_metadata(raw, expected, receipt(raw, captured))
    assert (result is not None) == (requested == recorded), "Feature mode conflated"


@pytest.mark.parametrize("field", ["no_default_features", "all_features"])
def test_integer_flags(cargo_metadata: bytes, field: str) -> None:
    """Python compares zero equal to False, but neither side may coerce it."""
    raw = cargo_metadata
    malformed = dc.replace(SELECTION)
    object.__setattr__(malformed, field, 0)
    assert bind_metadata(raw, malformed, receipt(raw)) is None, "Bad request accepted"
    assert bind_metadata(raw, SELECTION, receipt(raw, malformed)) is None, (
        "Bad receipt accepted"
    )


def test_graph_annotations() -> None:
    """Library clients can inspect the graph without private namespace injection."""
    hints = typ.get_type_hints(CargoGraph)
    edges = hints["edges"]
    if isinstance(edges, typ.TypeAliasType):
        edges = edges.__value__
    assert edges == cabc.Mapping[str, frozenset[str]], "Wrong edge contract"
