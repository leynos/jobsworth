"""Compare the ancestry predicate with exhaustive simple path enumeration."""

import itertools
import typing as typ

import pytest
from pytest_bdd import given as given_step
from pytest_bdd import scenario, then

from jobsworth.ancestry import Decision, Verdict, all_paths_through_any


class Example(typ.NamedTuple):
    """Supply opaque package IDs in place of the Cargo producer."""

    roots: frozenset[str]
    edges: dict[str, frozenset[str]]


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


def _paths(graph: Example, target: str) -> list[tuple[str, ...]]:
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


def _compare(graph: Example, target: str, subsets: tuple[frozenset[str], ...]) -> None:
    """Check every witness against the independent list of simple routes."""
    paths = _paths(graph, target)
    for approved in subsets:
        result = all_paths_through_any(graph, target, approved)
        surviving = [path for path in paths if approved.isdisjoint(path[:-1])]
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
            _compare(Example(roots, edges), target, subsets)


@scenario("features/ancestry.feature", "A second source survives")
def test_source_twins() -> None:
    """Demonstrate exact source matching."""


@given_step("two sources of the same dependency", target_fixture="diamond")
def source_graph() -> Example:
    """Both intermediate nodes lead to the selected library.

    Returns
    -------
        A graph with two distinct sources.
    """
    return Example(
        frozenset({"app"}),
        {
            "app": frozenset({"git#mid@1", "registry#mid@1"}),
            "git#mid@1": frozenset({"lib"}),
            "registry#mid@1": frozenset({"lib"}),
            "lib": frozenset(),
        },
    )


@then("one approval leaves a route through the other source")
def check_route(diamond: Example) -> None:
    """Preserve the complete surviving path."""
    result = all_paths_through_any(diamond, "lib", frozenset({"git#mid@1"}))
    assert result == Decision(Verdict.DISPROVEN, ("app", "registry#mid@1", "lib")), (
        "The other source must survive"
    )


@then("both approvals cut every route")
def check_cut(diamond: Example) -> None:
    """Confirm complete approval before removing evidence."""
    assert all_paths_through_any(diamond, "lib", diamond.edges["app"]) == Decision(
        Verdict.PROVEN
    ), "Both branches are covered"


@then("a missing record prevents proof")
def check_partial(diamond: Example) -> None:
    """Missing adjacency invalidates the proof even for approved branches."""
    for node in diamond.edges:
        partial = Example(
            diamond.roots, {k: v for k, v in diamond.edges.items() if k != node}
        )
        assert all_paths_through_any(partial, "lib", diamond.edges["app"]) == Decision(
            Verdict.UNKNOWN
        ), f"Missing node {node} should prevent proof"


@pytest.mark.parametrize("graph", [None, Example(frozenset({""}), {"": frozenset()})])
def test_unbound(graph: Example | None) -> None:
    """Missing selection or blank identity fails closed."""
    assert all_paths_through_any(graph, "", frozenset()) == Decision(Verdict.UNKNOWN), (
        "Unbound input must remain unknown"
    )
