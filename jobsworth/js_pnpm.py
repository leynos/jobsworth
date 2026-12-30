"""Translate pnpm generation nine importers and exact snapshot keys.

The public inventory adapter uses this pnpm v9 reader to reconcile importers
and plain snapshots. It validates metadata through js_wire and js_workspace
before passing resolved edges to js_graph.
"""

from jobsworth import js_manifest as manifest_fields
from jobsworth.js_graph import Graph, Inventory, Package, require
from jobsworth.js_values import Dependency, integrity, package, source, text
from jobsworth.js_wire import Document, mapping
from jobsworth.js_workspace import satisfies, version


def _snapshots(packages: Document, lock: Document) -> Document:
    """Check package and snapshot key equality without changing the graph.

    Returns
    -------
    Document
        The exact snapshot adjacency documents.
    """
    snapshots = manifest_fields.bindings(lock, "snapshots")
    # Peer-context keys deliberately differ from plain metadata keys.
    require(not any("(" in key for key in snapshots), "unsupported-feature")
    require(packages.keys() == snapshots.keys(), "conflict")
    return snapshots


def _register_packages(graph: Graph, packages: Document) -> None:
    """Register every validated package before binding any snapshot edges."""
    for key, value in packages.items():
        name, _, actual = text(key).rpartition("@")
        row = mapping(value)
        manifest_fields.supported(row)
        require(row.get("version", actual) == actual, "conflict")
        require(row.get("name", name) == name, "conflict")
        resolution = manifest_fields.bindings(row, "resolution")
        require(resolution.keys() <= {"integrity", "tarball"}, "unsupported-feature")
        graph.register(
            Package(
                key,
                package(name),
                version(actual),
                source(resolution.get("tarball")),
                integrity(resolution.get("integrity")),
            )
        )


def _target(graph: Graph, name: str, actual: object) -> str | None:
    """Resolve plain version keys, rejecting peer contexts and aliases.

    Returns
    -------
    str | None
        The snapshot key or None for a missing slot.
    """
    key = f"{package(name)}@{version(actual)}"
    return key if key in graph.packages else None


def _bind_importers(
    graph: Graph, path: str, manifest: Document, importer: Document
) -> None:
    """Record graph.add edges after matching importer and manifest specifiers."""
    manifest_fields.supported(importer)
    for field, category in manifest_fields.CATEGORIES.items():
        declared = manifest_fields.bindings(manifest, field)
        locked = manifest_fields.bindings(importer, field)
        require(locked.keys() == declared.keys(), "conflict")
        for name, spec in declared.items():
            entry = mapping(locked[name])
            require(entry.get("specifier") == spec, "conflict")
            actual = version(entry.get("version"))
            request = Dependency(name, text(spec), category)
            satisfies(actual, request.spec)
            graph.add(
                (path, request.category.value), _target(graph, request.name, actual)
            )


def pnpm_inventory(
    manifests: dict[str, Document], lock: Document, workspace: Document
) -> Inventory:
    """Register packages and record snapshot and importer edges.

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
    manifest_fields.supported(lock)
    require(workspace.keys() <= {"packages"}, "unsupported-feature")
    require("workspaces" not in manifests.get(".", {}), "ownership")
    importers = mapping(lock.get("importers"))
    manifest_fields.check_workspace(
        manifests, workspace.get("packages", []), set(importers)
    )
    graph = Graph()
    packages = manifest_fields.bindings(lock, "packages")
    snapshots = _snapshots(packages, lock)
    _register_packages(graph, packages)
    for key, data in snapshots.items():
        row = mapping(data)
        manifest_fields.supported(row)
        for name, actual in manifest_fields.bindings(row, "dependencies").items():
            graph.add(key, _target(graph, name, actual))
    for path, manifest in manifests.items():
        _bind_importers(graph, path, manifest, mapping(importers[path]))
    return graph.inventory()
