"""Check category closure against a fixed-point oracle and exact limits."""

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.js_graph import MAX_EDGES, MAX_STATES, Graph, Inventory, Package
from jobsworth.js_inventory import admit_npm
from jobsworth.js_wire import MAX_BYTES, InventoryError


@given(st.sets(st.tuples(st.integers(0, 4), st.integers(0, 4)), max_size=25))
def test_closure(edges: set[tuple[int, int]]) -> None:
    """Compare every returned owner and category against bounded relaxation."""
    packages: dict[str, object] = {
        "": {"dependencies": {"p0": "*"}, "devDependencies": {"p1": "*"}}
    }
    for i in range(5):
        packages[f"node_modules/p{i}"] = {
            "version": "1.0.0",
            "dependencies": {f"p{b}": "*" for a, b in edges if a == i},
        }
    encoded = json.dumps({"lockfileVersion": 3, "packages": packages}).encode()
    result = admit_npm({".": json.dumps(packages[""]).encode()}, encoded)
    expected = set()
    for start, category in enumerate(("runtime", "development")):
        reachable = {start}
        for _ in range(4):
            reachable.update({b for a, b in edges if a in reachable})
        expected.update((".", category, f"p{i}") for i in reachable)
    assert {
        (row.owner, row.category, row.package.name) for row in result.rows
    } == expected, "reachability differs from oracle"
    assert len(result.rows) == len(expected), "duplicate category row"
    assert "missing-source" in result.errors, "source gap lost"
    assert "missing-integrity" in result.errors, "integrity gap lost"


def test_byte_bounds() -> None:
    """Exercise exact aggregate byte admission without a large parse tree."""
    payload = b"{}".ljust(MAX_BYTES - 2)
    assert admit_npm({".": b"{}"}, payload).errors == ("unsupported-version",), (
        "exact byte bound rejected"
    )
    assert admit_npm({".": b"{}"}, payload + b" ").errors == ("limit",), (
        "input over budget"
    )


def test_edge_bounds() -> None:
    """A repeated edge still costs one unit of the parsing budget."""
    graph = Graph()
    for _ in range(MAX_EDGES):
        graph.add("a", "b")
    assert graph.edges == {"a": {"b"}}, "unexpected graph edge"
    with pytest.raises(InventoryError, match=r"^limit$"):
        graph.add("a", "b")


def test_state_bounds() -> None:
    """Owners can amplify a small graph up to but never past the state cap."""
    graph = Graph()
    for index in range(1000):
        slot = str(index)
        graph.register(Package(slot, "pkg", "1.0.0", None, None))
        graph.add(slot, str((index + 1) % 1000))
    for owner in range(MAX_STATES // 1000):
        graph.add((str(owner), "development"), "0")
    assert len(graph.inventory().rows) == MAX_STATES, "exact traversal bound failed"
    graph.add(("extra", "runtime"), "0")
    with pytest.raises(InventoryError, match=r"^limit$"):
        graph.inventory()


def _workspace_graph(edges: set[tuple[int, int]]) -> Inventory:
    """Supply two owners with distinct installed copies of every dependency.

    Returns
    -------
    The result of public npm admission.
    """
    root = {"workspaces": ["apps/*"]}
    manifests = {".": json.dumps(root).encode()}
    packages: dict[str, object] = {"": root}
    for owner in ("alpha", "beta"):
        path = f"apps/{owner}"
        index = int(owner == "beta")
        manifest = {
            "name": owner,
            "dependencies": {f"p{index}": "*"},
            "devDependencies": {f"p{1 - index}": "*"},
        }
        packages[path] = manifest
        manifests[path] = json.dumps(manifest).encode()
        packages[f"node_modules/{owner}"] = {"resolved": path, "link": True}
        for i in range(5):
            packages[f"{path}/node_modules/p{i}"] = {
                "version": f"1.0.{index}",
                "dependencies": {f"p{b}": "*" for a, b in edges if a == i},
            }
    return admit_npm(
        manifests, json.dumps({"lockfileVersion": 3, "packages": packages}).encode()
    )


@given(st.sets(st.tuples(st.integers(0, 4), st.integers(0, 4)), max_size=25))
def test_workspace_closure(edges: set[tuple[int, int]]) -> None:
    """Cross-check two owners, independently seeded categories and nested slots."""
    result = _workspace_graph(edges)
    expected = set()
    roots = [
        ("apps/alpha", "runtime", 0),
        ("apps/alpha", "development", 1),
        ("apps/beta", "runtime", 1),
        ("apps/beta", "development", 0),
    ]
    for owner, category, start in roots:
        closure = {start}
        for _ in range(4):
            closure |= {b for a, b in edges if a in closure}
        version = "1.0.0" if owner == "apps/alpha" else "1.0.1"
        expected.update(
            (owner, category, f"{owner}/node_modules/p{i}", version) for i in closure
        )
    actual = {
        (row.owner, row.category, row.package.slot, row.package.version)
        for row in result.rows
    }
    assert actual == expected, (
        "workspace-local closure crossed an owner or slot boundary"
    )
    assert len(result.rows) == len(expected), "workspace inventory duplicated a slot"
