"""Check supplied Cargo graph projections independently of ancestry.

Refresh receipts after every mutation so digest disagreement cannot mask a
missing field guard. Never execute Cargo or infer a trusted capture here.
"""

import dataclasses as dc
import json
from pathlib import PurePosixPath

import pytest
from fixtures.cargo_workspace import ROOT, SELECTION, receipt
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.cargo_domain import (
    CargoBindingError,
    CargoPackage,
    CargoSelection,
    selected_graph,
)
from jobsworth.cargo_graph import bind_metadata

_BAD_PATHS = ("work", "/work/../x", "/work/./Cargo.toml", "/work/")
_NAMES = st.text(alphabet="abcd0123", min_size=1, max_size=8)


def _with_root(root: CargoPackage) -> CargoSelection:
    """Replace the root without changing any other expected identity.

    Returns
    -------
    CargoSelection
        A selection with the given package and invocation features.
    """
    packages = frozenset(
        root if p.identifier == ROOT else p for p in SELECTION.packages
    )
    return dc.replace(SELECTION, packages=packages)


def _root() -> CargoPackage:
    """Locate the original root independently of package ordering.

    Returns
    -------
    CargoPackage
        The fixture's selected root.
    """
    return next(p for p in SELECTION.packages if p.identifier == ROOT)


def test_empty_features(cargo_metadata: bytes) -> None:
    """Neither explicit requests nor resolved features are mandatory."""
    doc = json.loads(cargo_metadata)
    doc["resolve"]["nodes"][0]["features"] = []
    raw = json.dumps(doc).encode()
    expected = dc.replace(
        _with_root(dc.replace(_root(), features=frozenset())), features=frozenset()
    )
    graph = bind_metadata(raw, expected, receipt(raw, expected))
    assert graph is not None, "Empty feature selection rejected"
    assert graph.roots == expected.roots, "Root changed"


@pytest.mark.parametrize(
    ("field", "value"),
    [(key, path) for key in ("workspace_root", "manifest_path") for path in _BAD_PATHS]
    + [(key, blank) for key in ("name", "version", "source") for blank in ("", "  ")],
)
def test_matching_invalid_identity(
    cargo_metadata: bytes, field: str, value: str
) -> None:
    """Agreement with invalid fields cannot confer a valid identity."""
    doc = json.loads(cargo_metadata)
    if field == "workspace_root":
        doc[field] = value
        expected = dc.replace(SELECTION, workspace_root=value)
    else:
        root = next(p for p in doc["packages"] if p["id"] == ROOT)
        root[field] = value
        expected = _with_root(dc.replace(_root(), **{field: value}))
    raw = json.dumps(doc).encode()
    assert bind_metadata(raw, expected, receipt(raw, expected)) is None, (
        "Malformed identity admitted"
    )


@given(st.lists(_NAMES, min_size=1, max_size=6))
def test_paths_and_duplicate_names(cargo_metadata: bytes, parts: list[str]) -> None:
    """A canonical path admits the graph, while repeated node features do not."""
    doc = json.loads(cargo_metadata)
    root_path = PurePosixPath("/", *parts)
    path = str(root_path)
    doc["workspace_root"] = path
    expected = dc.replace(SELECTION, workspace_root=path)
    raw = json.dumps(doc).encode()
    assert bind_metadata(raw, expected, receipt(raw, expected)) is not None, (
        "Canonical path rejected"
    )
    malformed = str(root_path / ".." / "leaf")
    doc["workspace_root"] = malformed
    changed = dc.replace(expected, workspace_root=malformed)
    raw = json.dumps(doc).encode()
    assert bind_metadata(raw, changed, receipt(raw, changed)) is None, (
        "Parent segment admitted"
    )
    doc["workspace_root"] = path
    doc["resolve"]["nodes"][0]["features"] = [*parts, parts[0]]
    expected = dc.replace(
        expected,
        packages=_with_root(dc.replace(_root(), features=frozenset(parts))).packages,
    )
    raw = json.dumps(doc).encode()
    assert bind_metadata(raw, expected, receipt(raw, expected)) is None, (
        "Repeated feature admitted"
    )


@given(st.integers(min_value=0, max_value=1), _NAMES)
def test_malformed_records(cargo_metadata: bytes, index: int, bad_kind: str) -> None:
    """A malformed expanded record or node invalidates the entire graph."""
    doc = json.loads(cargo_metadata)
    nodes = doc["resolve"]["nodes"]
    record = nodes[0]["deps"][index]["dep_kinds"][0]
    record["kind"] = bad_kind
    raw = json.dumps(doc).encode()
    assert bind_metadata(raw, SELECTION, receipt(raw, SELECTION)) is None, (
        "Unknown kind admitted"
    )
    record["kind"] = None
    del nodes[index]["features"]
    raw = json.dumps(doc).encode()
    assert bind_metadata(raw, SELECTION, receipt(raw, SELECTION)) is None, (
        "Missing features admitted"
    )


@given(st.lists(_NAMES, min_size=2, max_size=8, unique=True))
def test_generated_resolution(cargo_metadata: bytes, names: list[str]) -> None:
    """Bind every member of a cycle with a shared leaf and mixed kinds."""
    doc = json.loads(cargo_metadata)
    members = [*names, "leaf"]
    packages = frozenset(
        CargoPackage(
            n,
            n,
            "1.0",
            None,
            str(PurePosixPath("/work") / n / "Cargo.toml"),
            frozenset(),
        )
        for n in members
    )
    roots = frozenset({names[0], names[-1]})
    expected = dc.replace(
        SELECTION, roots=roots, packages=packages, features=frozenset()
    )
    doc["workspace_members"] = members
    doc["packages"] = [
        {
            "id": p.identifier,
            "name": p.name,
            "version": p.version,
            "source": None,
            "manifest_path": p.manifest_path,
        }
        for p in packages
    ]
    edges = {n: [names[(i + 1) % len(names)], "leaf"] for i, n in enumerate(names)}
    edges["leaf"] = []
    doc["resolve"]["nodes"] = [
        {
            "id": n,
            "features": [],
            "dependencies": targets,
            "deps": [
                {
                    "pkg": dest,
                    "name": dest,
                    "dep_kinds": [{"kind": "dev" if i == 0 else None, "target": None}],
                }
                for i, dest in enumerate(targets)
            ],
        }
        for n, targets in edges.items()
    ]
    raw = json.dumps(doc).encode()
    graph = bind_metadata(raw, expected, receipt(raw, expected))
    assert graph is not None, "Closed cyclic graph rejected"
    assert graph.roots == roots, "Selection changed"
    assert graph.edges == {n: frozenset(targets) for n, targets in edges.items()}, (
        "Graph projection changed"
    )


def test_bound_adjacency_is_read_only(cargo_metadata: bytes) -> None:
    """A caller cannot replace or remove the bound root's outgoing edges."""
    import typing as typ

    raw = cargo_metadata
    graph = bind_metadata(raw, SELECTION, receipt(raw, SELECTION))
    assert graph is not None, "Valid graph rejected"
    before = dict(graph.edges)
    # Model a caller ignoring the read-only annotation at runtime.
    edges = typ.cast("dict[str, frozenset[str]]", graph.edges)
    assert before[ROOT], "Witness requires an outgoing edge"
    with pytest.raises(TypeError):
        edges[ROOT] = frozenset()
    with pytest.raises(TypeError):
        del edges[ROOT]
    assert graph.edges == before, "Failed writes changed the graph"


def test_domain_graph_snapshot() -> None:
    """Changing adapter-owned edges cannot change a validated graph."""
    edges = {pkg.identifier: frozenset[str]() for pkg in SELECTION.packages}
    graph = selected_graph(SELECTION, SELECTION.roots, SELECTION.packages, edges)
    edges["unattested"] = frozenset()
    assert "unattested" not in graph.edges, "The graph retained mutable caller state"
    with pytest.raises(CargoBindingError, match="inconsistent Cargo graph"):
        selected_graph(SELECTION, SELECTION.roots, SELECTION.packages, edges)


@pytest.mark.parametrize(
    "selection",
    [
        dc.replace(SELECTION, lock_digest="g" * 64),
        dc.replace(SELECTION, platform=" "),
        dc.replace(SELECTION, features=frozenset({" "})),
    ],
)
def test_domain_rejects_invalid_selection(selection: CargoSelection) -> None:
    """A closed graph cannot make an invalid selection admissible."""
    edges = {pkg.identifier: frozenset[str]() for pkg in selection.packages}
    with pytest.raises(CargoBindingError, match="invalid Cargo selection"):
        selected_graph(selection, selection.roots, selection.packages, edges)
