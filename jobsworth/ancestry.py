"""Evaluate ordered ancestor cuts on admitted source-qualified dependency graphs.

The producer binds the exact context. This module checks paths only and
returns a witness to the caller when a route survives.
"""

import collections.abc as cabc
import dataclasses
import enum
import typing as typ
from collections import deque


@dataclasses.dataclass(frozen=True, slots=True)
class DependencyGraph:
    """Selected roots and complete outgoing edges, including empty leaves.

    Attributes
    ----------
    roots : frozenset[str]
        Selected workspace package IDs from the trusted request.
    edges : Mapping[str, frozenset[str]]
        Outgoing package IDs for every node, including leaves. The Cargo
        binder supplies a read-only mapping.
    """

    roots: frozenset[str]
    edges: cabc.Mapping[str, frozenset[str]]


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


def _route(
    graph: DependencyGraph, target: str, removed: frozenset[str]
) -> tuple[str, ...]:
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
    graph: DependencyGraph | None, target: str, approved: frozenset[str]
) -> Decision:
    """Check that every route passes through an approved proper ancestor.

    The caller must admit the graph for the exact selection before relying on
    either a proven cut or a surviving path. This operation cannot verify it.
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
