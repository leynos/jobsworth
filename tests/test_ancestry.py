"""Compare the ancestry predicate with exhaustive simple path enumeration."""

import itertools

import pytest
from hypothesis import example, given
from hypothesis import strategies as st
from pytest_bdd import given as given_step
from pytest_bdd import scenario, then

from jobsworth.ancestry import Decision, DependencyGraph, Verdict, all_paths_through_any


def _subsets(nodes: str) -> tuple[frozenset[str], ...]:
    """List all subsets including the empty set.

    Returns
    -------
        All choices of the supplied nodes.
    """
    return tuple(
        frozenset(group)
        for size in range(len(nodes) + 1)
        for group in itertools.combinations(nodes, size)
    )


def _paths(graph: DependencyGraph, target: str) -> list[tuple[str, ...]]:
    """Try permutations independently of the production graph traversal.

    Returns
    -------
        Simple paths ordered by length then identity.
    """
    others = sorted(graph.edges.keys() - {target})
    paths = []
    for length in range(len(others) + 1):
        for prefix in itertools.permutations(others, length):
            path = (*prefix, target)
            if path[0] in graph.roots and all(
                end in graph.edges[start] for start, end in itertools.pairwise(path)
            ):
                paths.append(path)
    return paths


def _bounded_walks(graph: DependencyGraph, target: str) -> list[tuple[str, ...]]:
    """Allow repeated vertices independently of the simple path model.

    Returns
    -------
        Walks through four edges ordered by length then identity.
    """
    frontier = [(root,) for root in sorted(graph.roots)]
    walks = []
    for _ in range(5):
        walks.extend(walk for walk in frontier if walk[-1] == target)
        frontier = [
            (*walk, child)
            for walk in frontier
            for child in sorted(graph.edges[walk[-1]])
        ]
    return walks


def _compare(
    graph: DependencyGraph, target: str, subsets: tuple[frozenset[str], ...]
) -> None:
    """Check every witness against the independent list of simple routes."""
    paths = _paths(graph, target)
    walks = _bounded_walks(graph, target) if len(graph.edges) <= 3 else None
    for approved in subsets:
        result = all_paths_through_any(graph, target, approved)
        surviving = [path for path in paths if approved.isdisjoint(path[:-1])]
        if walks is not None:
            removed = approved - {target}
            witness = next((walk for walk in walks if removed.isdisjoint(walk)), None)
            assert witness == next(iter(surviving), None), (
                "Cycle erasure changed the cut"
            )
        if surviving:
            assert result == Decision(Verdict.DISPROVEN, surviving[0]), (
                f"Wrong witness for {graph}, {target}, {approved}"
            )
        else:
            assert result == Decision(Verdict.PROVEN if paths else Verdict.UNKNOWN), (
                f"Wrong cut for {graph}, {target}, {approved}"
            )


@pytest.mark.parametrize("nodes", ["a", "ab", "abc"])
def test_all_graphs(nodes: str) -> None:
    """Cover every adjacency including cycles, loops and disconnected roots."""
    subsets = _subsets(nodes)
    for rows in itertools.product(subsets, repeat=len(nodes)):
        edges = dict(zip(nodes, rows, strict=True))
        for roots, target in itertools.product(subsets, nodes):
            _compare(DependencyGraph(roots, edges), target, subsets)


@scenario("features/ancestry.feature", "A second source survives")
def test_source_twins() -> None:
    """Demonstrate exact source matching."""


@given_step("two sources of the same dependency", target_fixture="diamond")
def source_graph() -> DependencyGraph:
    """Both intermediate nodes lead to the selected library.

    Returns
    -------
        A graph with two distinct sources.
    """
    return DependencyGraph(
        frozenset({"app"}),
        {
            "app": frozenset({"git#mid@1", "registry#mid@1"}),
            "git#mid@1": frozenset({"lib"}),
            "registry#mid@1": frozenset({"lib"}),
            "lib": frozenset(),
        },
    )


@then("one approval leaves a route through the other source")
def check_route(diamond: DependencyGraph) -> None:
    """Preserve the complete surviving path."""
    result = all_paths_through_any(diamond, "lib", frozenset({"git#mid@1"}))
    expected = Decision(Verdict.DISPROVEN, ("app", "registry#mid@1", "lib"))
    assert result == expected, "The other source must survive"


@then("both approvals cut every route")
def check_cut(diamond: DependencyGraph) -> None:
    """Confirm complete approval before removing evidence."""
    result = all_paths_through_any(diamond, "lib", diamond.edges["app"])
    assert result == Decision(Verdict.PROVEN), "Both branches are covered"


@then("a missing record prevents proof")
def check_partial(diamond: DependencyGraph) -> None:
    """Missing adjacency invalidates the proof even for approved branches."""
    for node in diamond.edges:
        partial = DependencyGraph(
            diamond.roots, {k: v for k, v in diamond.edges.items() if k != node}
        )
        result = all_paths_through_any(partial, "lib", diamond.edges["app"])
        assert result == Decision(Verdict.UNKNOWN), f"Missing node {node} accepted"


@pytest.mark.parametrize(
    "graph", [None, DependencyGraph(frozenset({""}), {"": frozenset()})]
)
def test_unbound(graph: DependencyGraph | None) -> None:
    """Missing selection or blank identity fails closed."""
    result = all_paths_through_any(graph, "", frozenset())
    assert result == Decision(Verdict.UNKNOWN), "Unbound input must remain unknown"


def _selected(nodes: str, mask: int) -> frozenset[str]:
    """Decode vertex subsets shared by adjacency, roots and approvals.

    Returns
    -------
        The selected names, for example A and C for mask five on ABCD.
    """
    return frozenset(node for bit, node in enumerate(nodes) if mask & (1 << bit))


@given(
    rows=st.lists(st.integers(0, 255), min_size=4, max_size=8),
    roots=st.integers(0, 255),
    target=st.integers(0, 7),
    approved=st.integers(0, 255),
)
@example(rows=[8, 8, 4, 0], roots=7, target=3, approved=1)
@example(rows=[7, 9, 8, 0], roots=1, target=3, approved=2)
@example(rows=[2, 1, 8, 4], roots=3, target=3, approved=1)
@example(rows=[2, 4, 8, 16, 32, 64, 128, 1], roots=1, target=7, approved=16)
def test_larger_graphs(rows: list[int], roots: int, target: int, approved: int) -> None:
    """Compare cyclic cuts, disconnected roots and tied shortest witnesses."""
    nodes = "ABCDEFGH"[: len(rows)]
    edges = {
        node: _selected(nodes, mask) for node, mask in zip(nodes, rows, strict=True)
    }
    graph = DependencyGraph(_selected(nodes, roots), edges)
    destination = nodes[target % len(nodes)]
    # Contrast the sampled cut with an unrestricted search and self-approval.
    _compare(
        graph,
        destination,
        (frozenset(), _selected(nodes, approved), frozenset({destination})),
    )


def test_deep_cycle() -> None:
    """Recover a long witness beyond the default Python recursion limit."""
    chain = tuple(f"pkg-{i}" for i in range(1500))
    cut, target = frozenset({chain[len(chain) // 2]}), chain[-1]
    edges = {node: frozenset({chain[i + 1]}) for i, node in enumerate(chain[:-1])}
    edges[target] = frozenset({chain[0]})
    graph = DependencyGraph(frozenset({chain[0]}), edges)
    open_path = all_paths_through_any(graph, target, frozenset({target}))
    expected = Decision(Verdict.DISPROVEN, chain)
    assert open_path == expected, "Self-approval hid a long surviving route"
    closed_path = all_paths_through_any(graph, target, cut)
    assert closed_path == Decision(Verdict.PROVEN), "Midpoint did not cut cycle"
    alternate = DependencyGraph(frozenset({chain[0], target}), edges)
    direct = all_paths_through_any(alternate, target, cut)
    expected = Decision(Verdict.DISPROVEN, (target,))
    assert direct == expected, "Target root must survive the midpoint cut"
