"""Evaluate dependency ancestry over an admitted, source-qualified Cargo graph."""

import enum
import typing as typ
from collections import deque

if typ.TYPE_CHECKING:
    import collections.abc as cabc


class Graph(typ.Protocol):
    """Read-only projection of an admitted Cargo graph."""

    @property
    def roots(self) -> frozenset[str]:
        """The audited package IDs, for example frozenset({'app'})."""
        ...

    @property
    def edges(self) -> cabc.Mapping[str, frozenset[str]]:
        """Include explicit leaves, for example {'app': frozenset()}."""
        ...


class Verdict(enum.Enum):
    """Separate an unproven predicate from a concrete refutation."""

    UNKNOWN = enum.auto()
    PROVEN = enum.auto()
    DISPROVEN = enum.auto()


class Decision(typ.NamedTuple):
    """Return a path only for a refutation."""

    verdict: Verdict
    path: tuple[str, ...] = ()


def _trace(parents: dict[str, str], target: str) -> tuple[str, ...]:
    """Recover a route, for example {'b': 'a'} maps b to (a, b).

    Returns
    -------
        The root-to-target path.
    """
    path = [target]
    while path[-1] in parents:
        path.append(parents[path[-1]])
    return tuple(reversed(path))


def _route(graph: Graph, target: str, removed: frozenset[str]) -> tuple[str, ...]:
    """Find a shortest surviving route, for example (root,) for a root target.

    Returns
    -------
        A shortest path or the empty tuple.
    """
    seen = set(graph.roots - removed)
    queue = deque(sorted(seen))
    parents: dict[str, str] = {}
    while queue:
        node = queue.popleft()
        if node == target:
            return _trace(parents, target)
        for child in sorted(graph.edges[node] - removed - seen):
            seen.add(child)
            parents[child] = node
            queue.append(child)
    return ()


def all_paths_through_any(
    graph: Graph | None, target: str, approved: frozenset[str]
) -> Decision:
    """Check that every route passes through an approved proper ancestor.

    Supply None when selection or source binding failed. For example,
    all_paths_through_any(None, "lib", frozenset()) returns an unknown verdict.

    Returns
    -------
        The verdict and any counterexample.
    """
    if graph is None:
        return Decision(Verdict.UNKNOWN)
    nodes = graph.edges.keys()
    if not graph.roots <= nodes or not all(node.strip() for node in nodes):
        return Decision(Verdict.UNKNOWN)
    if any(not children <= nodes for children in graph.edges.values()):
        return Decision(Verdict.UNKNOWN)
    if not _route(graph, target, frozenset()):
        return Decision(Verdict.UNKNOWN)
    # A target cannot authorize itself, even when it also occurs as a root.
    path = _route(graph, target, approved - {target})
    return Decision(Verdict.DISPROVEN, path) if path else Decision(Verdict.PROVEN)
