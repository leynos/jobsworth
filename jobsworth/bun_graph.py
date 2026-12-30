"""Model single-root Bun registry slots and cycle-safe class membership.

The bun_records adapter supplies Record values keyed by exact slot paths.
The profile adapter passes two sets of roots to reachable and publishes the
resulting closures, absent required edges and uncertain peers independently.
"""

import dataclasses
import enum


class Optionality(enum.Enum):
    """Distinguish required and optional edges from uncertain peer evidence."""

    REQUIRED = False
    OPTIONAL = True
    UNCERTAIN = None


@dataclasses.dataclass(frozen=True, slots=True)
class Package:
    """Represent a locked registry occurrence, e.g. a/b at 1.0.0."""

    path: str
    name: str
    version: str
    package_url: str = dataclasses.field(default="", kw_only=True, repr=False)


@dataclasses.dataclass(frozen=True, slots=True)
class Record(Package):
    """Keep unknown registry and peer facts explicit during graph traversal."""

    registry: str | None
    integrity: str
    edges: tuple[tuple[str, Optionality], ...]


def parent_path(path: str) -> str:
    """Remove a final package including its scope, e.g. a/@s/b becomes a.

    Returns
    -------
    str
    """
    prefix = path.rpartition("/")[0]
    if prefix.rpartition("/")[2].startswith("@"):
        return prefix.rpartition("/")[0]
    return prefix


def _resolve(path: str, name: str, slots: dict[str, Record]) -> str:
    """Look up an edge in the enclosing slot chain before the root.

    Returns
    -------
    str
    """
    while path:
        candidate = f"{path}/{name}"
        if candidate in slots:
            return candidate
        path = parent_path(path)
    return name


type MissingEdges = set[tuple[str, str]]


def _children(
    record: Record,
    slots: dict[str, Record],
    missing: MissingEdges,
    uncertain: MissingEdges,
) -> set[str]:
    """Distinguish required absences from unresolved peer optionality.

    Returns
    -------
    set[str]
    """
    children = set()
    for name, optional in record.edges:
        target = _resolve(record.path, name, slots)
        if target in slots:
            children.add(target)
        elif optional is Optionality.UNCERTAIN:
            uncertain.add((record.path, name))
        elif optional is Optionality.REQUIRED:
            missing.add((record.path, name))
    return children


def _walk(roots: set[str], graph: dict[str, set[str]]) -> set[str]:
    """Compute one class closure, e.g. a development-only cycle.

    Returns
    -------
    set[str]
    """
    pending = roots.intersection(graph)
    visited: set[str] = set()
    while pending:
        path = pending.pop()
        visited.add(path)
        pending.update(graph[path] - visited)
    return visited


def reachable(
    runtime: set[str], development: set[str], slots: dict[str, Record]
) -> tuple[set[str], set[str], MissingEdges, MissingEdges]:
    """Resolve edges once, including missing edges on unclassified slots.

    Returns
    -------
    tuple[set[str],set[str],MissingEdges,MissingEdges]
    """
    missing = {("", name) for name in (runtime | development) - slots.keys()}
    uncertain: MissingEdges = set()
    graph = {
        key: _children(record, slots, missing, uncertain)
        for key, record in slots.items()
    }
    return _walk(runtime, graph), _walk(development, graph), missing, uncertain
