"""Translate package-lock version three installed paths into exact edges.

The public inventory adapter uses this package-lock v3 reader to reconcile
workspace links and nearest installed slots. It validates metadata through
js_wire and js_workspace before passing edges to js_graph.
"""

import dataclasses
import itertools
from pathlib import PurePosixPath

from jobsworth.js_graph import Graph, Inventory, Package, require
from jobsworth.js_manifest import CATEGORIES, bindings, check_workspace, supported
from jobsworth.js_values import Dependency, directory, integrity, package, source, text
from jobsworth.js_wire import Document, mapping
from jobsworth.js_workspace import satisfies, version

LOCK_VERSION = 3


@dataclasses.dataclass(slots=True)
class _Installed(Graph):
    """Distinguish workspace links from absent installed package slots."""

    links: set[str] = dataclasses.field(default_factory=set)


def _installed_path(path: str) -> bool:
    """Distinguish installation markers from workspace name suffixes.

    Returns
    -------
    bool
        Whether a complete component marks an installed slot.
    """
    if not path:
        return False
    # Reject aliases before pathlib can discard empty or current segments.
    bounded = f"/{path}/"
    require(all(token not in bounded for token in ("//", "/./", "/../")), "ownership")
    return "node_modules" in PurePosixPath(path).parts


def _slot(path: str, owners: set[str]) -> str:
    """Check all ancestors of a nested installed path and return its name.

    Returns
    -------
    str
        The canonical leaf package name.
    """
    components = PurePosixPath(path).parts
    first = components.index("node_modules")
    if first:
        require(directory("/".join(components[:first])) in owners, "ownership")
    start = first + 1
    for index in range(start, len(components)):
        if components[index] == "node_modules":
            package("/".join(components[start:index]))
            start = index + 1
    return package("/".join(components[start:]))


def _resolve_slot(parent: str, name: str, graph: _Installed) -> str | None:
    """Use Node's nearest installed ancestor, never a sibling workspace.

    Returns
    -------
    str | None
        The nearest installed slot or None.

    Notes
    -----
    Workspace alias keys raise unsupported-feature.
    """
    location = PurePosixPath(parent)
    for current in itertools.chain((location,), location.parents):
        if current.name == "node_modules":
            continue
        key = (current / "node_modules" / name).as_posix()
        require(key not in graph.links, "unsupported-feature")
        if key in graph.packages:
            return key
    return None


def _record_edges(graph: _Installed, parent: str, row: Document, field: str) -> None:
    """Record graph edges after checking each nearest slot and its range."""
    for name, spec in bindings(row, field).items():
        request = Dependency(package(name), text(spec), CATEGORIES[field])
        slot = _resolve_slot(parent, request.name, graph)
        actual = graph.packages[slot].version if slot is not None else None
        satisfies(actual, request.spec)
        if parent in graph.packages:
            graph.add(parent, slot)
        else:
            graph.add((parent or ".", request.category.value), slot)


def _owner(path: str, manifest: Document, row: Document) -> None:
    """Reject stale ownership and missing or extra direct declarations."""
    supported(row)
    fallback = PurePosixPath(path).name if path else None
    require(manifest.get("name") == row.get("name", fallback), "ownership")
    require(manifest.get("version") == row.get("version"), "ownership")
    if path:
        require("workspaces" not in row, "ownership")
    else:
        require(
            manifest.get("workspaces", []) == row.get("workspaces", []), "ownership"
        )
    for key in CATEGORIES:
        require(bindings(manifest, key) == bindings(row, key), "conflict")


def _register(
    graph: _Installed, manifests: dict[str, Document], installed: Document
) -> None:
    """Record external packages and check workspace link metadata."""
    owners = set(manifests)
    for path, data in installed.items():
        name = _slot(text(path), owners)
        row = mapping(data)
        supported(row)
        if row.get("link") is True:
            _check_link(path, name, row, manifests)
            graph.links.add(path)
            continue
        _register_external(graph, path, name, row)


def _check_link(
    path: str, name: str, row: Document, manifests: dict[str, Document]
) -> None:
    """Verify that a local link points at the named workspace."""
    target = text(row.get("resolved"))
    require(path == f"node_modules/{name}", "ownership")
    require(
        target != "." and manifests.get(target, {}).get("name") == name,
        "ownership",
    )


def _register_external(graph: _Installed, path: str, name: str, row: Document) -> None:
    """Register the external package and its evidence at this slot."""
    require("link" not in row and row.get("name", name) == name, "unsupported-feature")
    require("devDependencies" not in row, "unsupported-feature")
    graph.register(
        Package(
            path,
            name,
            version(row.get("version")),
            source(row.get("resolved")),
            integrity(row.get("integrity")),
        )
    )


def npm_inventory(manifests: dict[str, Document], lock: Document) -> Inventory:
    """Reconcile a supplied npm root and installed lock slots.

    Parameters
    ----------
    manifests : dict[str, Document]
        Decoded manifest map indexed by workspace path.
    lock : Document
        Decoded package-lock.json with its installed path table.

    Returns
    -------
    Inventory
        The inventory for this npm workspace.
    """
    records = _packages(lock)
    installed = {key: value for key, value in records.items() if _installed_path(key)}
    owners = {key or "." for key in records if key not in installed}
    _check_members(manifests, records, owners)
    graph = _Installed()
    _register(graph, manifests, installed)
    for path in graph.packages:
        _record_edges(graph, path, mapping(records[path]), "dependencies")
    _seed_roots(graph, manifests, records)
    return graph.inventory()


def _check_members(
    manifests: dict[str, Document], records: Document, owners: set[str]
) -> None:
    """Bind the owner table and every required workspace link."""
    require("" in records and "." not in records, "ownership")
    check_workspace(manifests, manifests.get(".", {}).get("workspaces", []), owners)
    for owner, manifest in manifests.items():
        if owner != ".":
            link = records.get(f"node_modules/{manifest['name']}", {})
            require(mapping(link).get("resolved") == owner, "ownership")


def _packages(lock: Document) -> Document:
    """Check the lock generation before decoding any owner rows.

    Returns
    -------
    Document
        The installed path table.
    """
    require(
        type(lock.get("lockfileVersion")) is int
        and lock["lockfileVersion"] == LOCK_VERSION,
        "unsupported-version",
    )
    supported(lock)
    return mapping(lock.get("packages"))


def _seed_roots(
    graph: _Installed, manifests: dict[str, Document], records: Document
) -> None:
    """Record root edges independently for runtime and development."""
    for owner, manifest in manifests.items():
        path = "" if owner == "." else owner
        _owner(path, manifest, mapping(records[path]))
        for field in CATEGORIES:
            _record_edges(graph, path, manifest, field)
