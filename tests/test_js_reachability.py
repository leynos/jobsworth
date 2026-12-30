"""Check category closure against a fixed-point oracle and exact limits.

Compare the inventory adapters with independent graph projections to
check which slots are reachable for each workspace and dependency group.
"""

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.js_graph import (
    MAX_EDGES,
    MAX_STATES,
    Graph,
    Inventory,
    InventoryError,
    Package,
)
from jobsworth.js_inventory import admit_npm, admit_pnpm
from jobsworth.js_wire import MAX_BYTES


def _five_slot_inventory(edges: set[tuple[int, int]]) -> Inventory:
    """Admit five npm slots seeded independently by runtime and development.

    Returns
    -------
    Inventory
        Inventory with at least two rows even for an empty edge set.
    """
    packages: dict[str, object] = {
        "": {"dependencies": {"p0": "*"}, "devDependencies": {"p1": "*"}}
    }
    for i in range(5):
        packages[f"node_modules/p{i}"] = {
            "version": "1.0.0",
            "dependencies": {f"p{b}": "*" for a, b in edges if a == i},
        }
    encoded = json.dumps({"lockfileVersion": 3, "packages": packages}).encode()
    return admit_npm({".": json.dumps(packages[""]).encode()}, encoded)


@given(st.sets(st.tuples(st.integers(0, 4), st.integers(0, 4)), max_size=25))
def test_closure(edges: set[tuple[int, int]]) -> None:
    """Compare every returned owner and category against bounded relaxation."""
    result = _five_slot_inventory(edges)
    expected = set()
    unreached = set(range(5))
    for start, category in enumerate(("runtime", "development")):
        reachable = {start}
        for _ in range(4):
            reachable.update({b for a, b in edges if a in reachable})
        unreached.difference_update(reachable)
        expected.update((".", category, f"p{i}") for i in reachable)
    assert {
        (row.owner, row.category, row.package.name) for row in result.rows
    } == expected, "reachability differs from oracle"
    assert len(result.rows) == len(expected), "duplicate category row"
    gaps = ("missing-integrity", "missing-source")
    if unreached:
        gaps += ("orphan-slot",)
    assert result.errors == gaps, "evidence gaps differ from oracle"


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
    Inventory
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


def _snapshots(edges: set[tuple[int, int]]) -> dict[str, object]:
    """Encode four vertices and their exact outgoing targets.

    Returns
    -------
    dict[str, object]
        The pnpm adjacency table.
    """
    adjacency: list[dict[str, str]] = [{}, {}, {}, {}]
    for origin, target in edges:
        adjacency[origin][f"p{target}"] = "1.0.0"
    return {f"p{i}@1.0.0": {"dependencies": row} for i, row in enumerate(adjacency)}


def _importer(index: int, starts: list[int]) -> tuple[bytes, dict[str, object]]:
    """Construct a matched manifest and importer with two independent seeds.

    Returns
    -------
    tuple[bytes, dict[str, object]]
        Manifest bytes and the corresponding lock record.
    """
    direct = {
        "dependencies": f"p{starts[index * 2]}",
        "devDependencies": f"p{starts[index * 2 + 1]}",
    }
    spec = {key: {name: "*"} for key, name in direct.items()}
    manifest = json.dumps({**spec, "name": f"workspace{index}"}).encode()
    return manifest, {
        key: {name: {"specifier": "*", "version": "1.0.0"}}
        for key, name in direct.items()
    }


def _pnpm_graph(edges: set[tuple[int, int]], starts: list[int]) -> Inventory:
    """Supply two independently seeded importers over four snapshots.

    Returns
    -------
    Inventory
        The public pnpm inventory.
    """
    snapshots = _snapshots(edges)
    manifests = {}
    importers = {}
    for index, path in enumerate((".", "apps/web")):
        manifests[path], importers[path] = _importer(index, starts)
    document = {
        "lockfileVersion": "9.0",
        "packages": {key: {} for key in snapshots},
        "snapshots": snapshots,
        "importers": importers,
    }
    return admit_pnpm(manifests, json.dumps(document).encode(), b"packages: [apps/web]")


def _warshall(edges: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """Add paths through one new pivot vertex per round.

    Returns
    -------
    set[tuple[int, int]]
        The reflexive transitive closure of the four-vertex relation.
    """
    paths = edges | {(i, i) for i in range(4)}
    for pivot in range(4):
        paths |= {(a, d) for a, b in paths for c, d in paths if b == pivot == c}
    return paths


def _expected_slots(
    starts: list[int], paths: set[tuple[int, int]]
) -> set[tuple[str, str, str]]:
    """Project abstract paths to owner, category and snapshot identifiers.

    Returns
    -------
    set[tuple[str, str, str]]
        The complete expected occurrence set.
    """
    keys = [
        (".", "runtime"),
        (".", "development"),
        ("apps/web", "runtime"),
        ("apps/web", "development"),
    ]
    return {
        (owner, role, f"p{target}@1.0.0")
        for (owner, role), start in zip(keys, starts, strict=True)
        for source, target in paths
        if source == start
    }


@given(
    st.sets(st.tuples(st.integers(0, 3), st.integers(0, 3))),
    st.lists(st.integers(0, 3), min_size=4, max_size=4),
)
def test_pnpm_closure(edges: set[tuple[int, int]], starts: list[int]) -> None:
    """Warshall closure checks each pnpm importer independently of graph traversal."""
    inventory = _pnpm_graph(edges, starts)
    expected = _expected_slots(starts, _warshall(edges))
    observed = {(row.owner, row.category, row.package.slot) for row in inventory.rows}
    assert observed == expected, "pnpm importer closure disagrees with Warshall"
    assert len(inventory.rows) == len(expected), "duplicate pnpm occurrence"


@given(st.lists(st.booleans(), min_size=1, max_size=6))
def test_nearest_ancestor(installed: list[bool]) -> None:
    """Vary shadow depth and holes above the requesting package."""
    root = {"dependencies": {"p0": "*"}}
    records: dict[str, object] = {"": root, "node_modules/leaf": {"version": "1.0.0"}}
    expected = "node_modules/leaf"
    prefix = ""
    for index, has_copy in enumerate(installed):
        prefix += f"node_modules/p{index}/"
        dependency = f"p{index + 1}" if index + 1 < len(installed) else "leaf"
        records[prefix[:-1]] = {"version": "1.0.0", "dependencies": {dependency: "*"}}
        if has_copy:
            expected = prefix + "node_modules/leaf"
            records[expected] = {"version": f"2.0.{index}"}
    lock = {"lockfileVersion": 3, "packages": records}
    result = admit_npm({".": json.dumps(root).encode()}, json.dumps(lock).encode())
    slots = [row.package.slot for row in result.rows if row.package.name == "leaf"]
    assert slots == [expected], (
        "nearest ancestor was skipped or fallback crossed a sibling"
    )


def test_inventory_does_not_change_graph_gaps() -> None:
    """An earlier query must not poison the result after adding a root."""
    graph = Graph()
    graph.register(Package("slot", "app", "1.0.0", None, None))
    gaps = graph.gaps.copy()
    initial = graph.inventory()
    assert initial.errors == (
        "empty",
        "missing-integrity",
        "missing-source",
        "orphan-slot",
    ), "missing evidence or reachability gap lost"
    assert graph.gaps == gaps, "query wrote derived gaps to the graph"
    graph.add((".", "runtime"), "slot")
    populated = graph.inventory()
    assert populated.rows, "registered slot not reached"
    assert set(populated.errors) == gaps, "stale gaps retained"
    assert graph.inventory() == populated, "repeated query changed the result"
    assert graph.gaps == gaps, "populated query changed source evidence"


def test_rejected_edge_preserves_count() -> None:
    """An over-budget attempt must not alter the accepted edge count."""
    graph = Graph(count=MAX_EDGES)
    with pytest.raises(InventoryError, match=r"^limit$"):
        graph.add("parent", "child")
    assert graph == Graph(count=MAX_EDGES), "rejected edge changed graph state"
