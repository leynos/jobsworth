"""Select finite Python dependency graphs without consulting the host.

The Source types GitSource and RegistrySource identify resolved dependencies.
The lock adapter builds Node and Edge values, and python_profile calls select
to compute group memberships without reading the host environment.
"""

import dataclasses as dc
import typing as typ
from collections import defaultdict, deque

if typ.TYPE_CHECKING:
    import collections.abc as cabc


class AdmissionError(ValueError):
    """Report one stable admission failure without untrusted details."""


@dc.dataclass(frozen=True, slots=True)
class GitSource:
    """A pinned repository, independent of any requirement syntax."""

    repository: str
    revision: str


@dc.dataclass(frozen=True, slots=True)
class RegistrySource:
    """One exact index endpoint, including its registry path."""

    url: str


type Source = GitSource | RegistrySource


@dc.dataclass(frozen=True, slots=True)
class Edge:
    """One conditional requirement, for example a Windows-only dependency."""

    name: str
    extras: frozenset[str]
    predicate: cabc.Callable[[str], bool] | None
    marker_text: str | None = None

    def applies(self, extra: str | None) -> bool:
        """Evaluate the bound predicate, e.g. for an extra activation.

        Returns
        -------
        bool
            Whether this edge is active in the specified context.
        """
        return self.predicate is None or self.predicate(extra or "")


@dc.dataclass(frozen=True, slots=True)
class Node:
    """One uniquely bound package and its outgoing requirements."""

    name: str
    version: str
    source: Source | None
    dependencies: tuple[Edge, ...]
    optional: dict[str, tuple[Edge, ...]]


@dc.dataclass(frozen=True, slots=True)
class Package:
    """A selected dependency with its direct and transitive memberships."""

    name: str
    version: str
    source_identity: Source
    groups: frozenset[str]
    direct_groups: frozenset[str]
    extras: frozenset[str]

    @property
    def source(self) -> str:
        """Preserve the exact source spelling, e.g. for inventory comparison.

        Returns
        -------
        str
            The registry URL or fully pinned uv Git source.
        """
        identity = self.source_identity
        if isinstance(identity, RegistrySource):
            return identity.url
        return f"{identity.repository}?rev={identity.revision}#{identity.revision}"


@dc.dataclass(slots=True)
class _Membership:
    """Accumulate distinct paths before projecting immutable records."""

    groups: set[str] = dc.field(default_factory=set)
    direct: set[str] = dc.field(default_factory=set)
    extras: set[str] = dc.field(default_factory=set)


def _freeze(membership: _Membership, node: Node) -> Package:
    """Freeze provenance, e.g. two runtime paths produce one group.

    Returns
    -------
    Package
        The exact package and all reachable memberships.

    Raises
    ------
    AdmissionError
        If a local root was selected as a dependency.
    """
    if node.source is None:
        raise AdmissionError("local_dependency")
    return Package(
        node.name,
        node.version,
        node.source,
        frozenset(membership.groups),
        frozenset(membership.direct),
        frozenset(membership.extras),
    )


@dc.dataclass(slots=True)
class _Traversal:
    """Track reached states for a single explicit target environment."""

    nodes: dict[str, Node]
    reached: dict[str, _Membership] = dc.field(
        default_factory=lambda: defaultdict(_Membership)
    )
    pending: deque[tuple[str, str, str]] = dc.field(default_factory=deque)
    seen: set[tuple[str, str, str]] = dc.field(default_factory=set)
    remaining_work: int = 65_536

    def enqueue(self, edge: Edge, group: str, extra: str | None) -> None:
        """Record an applicable edge, e.g. a direct dev requirement.

        Raises
        ------
        AdmissionError
            If the selection exceeds the supported number of states.
        """
        # Charge before marker checks and set updates, even on repeated paths.
        self.remaining_work -= 1 + len(edge.extras)
        if self.remaining_work < 0:
            raise AdmissionError("work_limit")
        if not edge.applies(extra):
            return
        membership = self.reached[edge.name]
        membership.groups.add(group)
        membership.extras.update(edge.extras)
        if extra is None:
            membership.direct.add(group)
        for activation in edge.extras | {""}:
            state = (edge.name, group, activation)
            if state not in self.seen:
                self.seen.add(state)
                self.pending.append(state)

    def expand(self) -> None:
        """Follow reachable dependencies, terminating even on a self-cycle."""
        while self.pending:
            name, group, extra = self.pending.popleft()
            node = self.nodes[name]
            edges = node.dependencies + node.optional.get(extra, ())
            for edge in edges:
                self.enqueue(edge, group, extra)


def select(
    nodes: dict[str, Node], roots: dict[str, tuple[Edge, ...]]
) -> tuple[Package, ...]:
    """Project a closure, e.g. runtime plus the requested dev group.

    Returns
    -------
    tuple[Package, ...]
        Selected packages in canonical name order.

    Raises
    ------
    AdmissionError
        If an explicit selection has no applicable direct dependencies.
    """
    traversal = _Traversal(nodes)
    for group, edges in roots.items():
        before = len(traversal.pending)
        for edge in edges:
            traversal.enqueue(edge, group, None)
        if len(traversal.pending) == before:
            raise AdmissionError("empty_selection")
    traversal.expand()
    return tuple(
        _freeze(traversal.reached[name], nodes[name])
        for name in sorted(traversal.reached)
    )
