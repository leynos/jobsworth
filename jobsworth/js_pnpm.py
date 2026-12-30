"""Translate pnpm generation nine importers and exact snapshot keys.

The public inventory adapter uses this pnpm v9 reader to reconcile importers
and plain snapshots. It validates metadata through js_wire and js_workspace
before passing resolved edges to js_graph.
"""

from jobsworth import js_workspace as workspace_rules
from jobsworth.js_graph import Graph, Inventory, Package, require
from jobsworth.js_wire import Document, integrity, mapping, package, source, text


def _records(graph: Graph, lock: Document) -> Document:
    """Bind package resolution metadata to its unique same-key snapshot.

    Returns
    -------
    Document
        The exact snapshot adjacency documents.
    """
    packages = workspace_rules.bindings(lock, "packages")
    snapshots = workspace_rules.bindings(lock, "snapshots")
    # Peer-context keys deliberately differ from plain metadata keys.
    require(not any("(" in key for key in snapshots), "unsupported-feature")
    require(packages.keys() == snapshots.keys(), "conflict")
    for key, value in packages.items():
        name, _, actual = text(key).rpartition("@")
        row = mapping(value)
        workspace_rules.supported(row)
        require(row.get("version", actual) == actual, "conflict")
        require(row.get("name", name) == name, "conflict")
        resolution = workspace_rules.bindings(row, "resolution")
        require(resolution.keys() <= {"integrity", "tarball"}, "unsupported-feature")
        graph.register(
            Package(
                key,
                package(name),
                workspace_rules.version(actual),
                source(resolution.get("tarball")),
                integrity(resolution.get("integrity")),
            )
        )
    return snapshots


def _target(graph: Graph, name: str, actual: object) -> str | None:
    """Resolve plain version keys, rejecting peer contexts and aliases.

    Returns
    -------
    str | None
        The snapshot key or None for a missing slot.
    """
    key = f"{package(name)}@{workspace_rules.version(actual)}"
    return key if key in graph.packages else None


def _direct(graph: Graph, path: str, manifest: Document, importer: Document) -> None:
    """Require exact specifiers for every workspace declaration."""
    workspace_rules.supported(importer)
    for field, category in workspace_rules.CATEGORIES.items():
        declared = workspace_rules.bindings(manifest, field)
        locked = workspace_rules.bindings(importer, field)
        require(locked.keys() == declared.keys(), "conflict")
        for name, spec in declared.items():
            entry = mapping(locked[name])
            require(entry.get("specifier") == spec, "conflict")
            actual = workspace_rules.version(entry.get("version"))
            workspace_rules.satisfies(actual, spec)
            graph.add((path, category), _target(graph, name, actual))


def pnpm_inventory(
    manifests: dict[str, Document], lock: Document, workspace: Document
) -> Inventory:
    """Reconcile supplied importers and their selected pnpm snapshot graph.

    Parameters
    ----------
    manifests : dict[str, Document]
        Decoded manifest map indexed by workspace path.
    lock : Document
        Decoded pnpm-lock.yaml with importers and snapshots.
    workspace : Document
        Decoded pnpm-workspace.yaml with ownership selectors.

    Returns
    -------
    Inventory
        The inventory for this pnpm workspace.
    """
    require(lock.get("lockfileVersion") == "9.0", "unsupported-version")
    workspace_rules.supported(lock)
    require(workspace.keys() <= {"packages"}, "unsupported-feature")
    require("workspaces" not in manifests.get(".", {}), "ownership")
    importers = mapping(lock.get("importers"))
    workspace_rules.reconcile(manifests, workspace.get("packages", []), set(importers))
    graph = Graph()
    for key, data in _records(graph, lock).items():
        row = mapping(data)
        workspace_rules.supported(row)
        for name, actual in workspace_rules.bindings(row, "dependencies").items():
            graph.add(key, _target(graph, name, actual))
    for path, manifest in manifests.items():
        _direct(graph, path, manifest, mapping(importers[path]))
    return graph.inventory()
