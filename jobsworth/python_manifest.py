"""Bind static Python manifest declarations to decoded lock evidence.

This input adapter owns PEP 508 comparisons and manifest table keys. The
profile supplies raw bytes and receives typed graph inputs for selection.
"""

from packaging.markers import Environment, Marker
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.version import Version

from jobsworth import python_lock as lock
from jobsworth.python_inventory import Edge, GitSource, Node
from jobsworth.python_lock import require


def _check_environment(environment: Environment) -> None:
    """Require explicit marker facts, e.g. the platform before decoding edges."""
    require(set(environment) == Environment.__required_keys__, "incomplete_environment")
    for value in environment.values():
        lock.text(value)


def _check_python(environment: Environment, constraint: str) -> None:
    """Check release compatibility and consistency, e.g. 3.14 and 3.14.1."""
    full = Version(environment["python_full_version"])
    require(
        environment["python_version"] == f"{full.major}.{full.minor}",
        "inconsistent_environment",
    )
    require(full in SpecifierSet(constraint), "incompatible_python")


def _bind_requirement(req: Requirement, edge: Edge, node: Node) -> None:
    """Match declared bounds, markers, extras and Git pins, e.g. a direct URL."""
    predicate = edge.predicate
    if predicate is None:
        require(req.marker is None, "marker_mismatch")
    else:
        require(
            isinstance(predicate, lock.BoundMarker) and predicate.marker == req.marker,
            "marker_mismatch",
        )
    require({lock.name(item) for item in req.extras} == edge.extras, "extras_mismatch")
    require(Version(node.version) in req.specifier, "version_mismatch")
    expected = node.source if isinstance(node.source, GitSource) else None
    require(lock.manifest_git(req.url) == expected, "source_mismatch")


def _bind_metadata(req: Requirement, record: lock.Table, node: Node) -> None:
    """Compare locked declarations, e.g. distinguish two satisfied lower bounds."""
    require(
        record.keys() <= {"name", "extras", "marker", "git", "specifier"},
        "unsupported_metadata",
    )
    bounds = lock.text(record["specifier"]) if "specifier" in record else ""
    require(SpecifierSet(bounds) == req.specifier, "metadata_bounds")
    marker = Marker(lock.text(record["marker"])) if "marker" in record else None
    require(marker == req.marker, "metadata_marker")
    extras = {lock.name(item) for item in lock.array(record.get("extras", []))}
    require(extras == {lock.name(item) for item in req.extras}, "metadata_extras")
    expected = node.source if isinstance(node.source, GitSource) else None
    require(lock.metadata_git(record) == expected, "metadata_source")


def _records(metadata: object) -> dict[str, lock.Table]:
    """Build the unique declared requirement map for a partition, e.g. dev.

    Returns
    -------
    dict[str, lock.Table]
        Declaration records indexed by normalized distribution name.
    """
    result = {}
    for value in lock.array(metadata):
        record = lock.table(value)
        key = lock.name(record.get("name"))
        require(key not in result, "duplicate_metadata")
        result[key] = record
    return result


def _bind_partition(
    declared: object, edges: tuple[Edge, ...], nodes: dict[str, Node], metadata: object
) -> None:
    """Check one direct partition, e.g. the runtime dependency list."""
    by_name = {edge.name: edge for edge in edges}
    require(len(by_name) == len(edges), "duplicate_edge")
    records = _records(metadata)
    require(records.keys() == by_name.keys(), "metadata_names")
    for value in lock.array(declared):
        req = Requirement(lock.text(value))
        key = lock.name(req.name)
        require(key in by_name, "missing_direct")
        _bind_requirement(req, by_name.pop(key), nodes[key])
        _bind_metadata(req, records[key], nodes[key])
    require(not by_name, "unexpected_direct")


def _root(manifest: lock.Table, root: Node) -> lock.Table:
    """Bind the project to the editable root, e.g. a single local application.

    Returns
    -------
    lock.Table
        The validated project declaration.
    """
    project = lock.table(manifest.get("project"))
    require(lock.name(project.get("name")) == root.name, "root_name")
    require(lock.text(project.get("version")) == root.version, "root_version")
    require(not root.optional and "optional-dependencies" not in project, "root_extras")
    uv = lock.table(lock.table(manifest.get("tool", {})).get("uv", {}))
    require(
        uv.keys() <= {"package"} and uv.get("package", True) is True, "unsupported_uv"
    )
    require("dynamic" not in project, "dynamic_project")
    return project


def bind_inputs(
    manifest_bytes: bytes,
    lock_bytes: bytes,
    environment: Environment,
    groups: frozenset[str],
) -> tuple[dict[str, Node], lock.Partition]:
    """Bind manifest and lock bytes to typed nodes and roots, e.g. dev.

    Returns
    -------
    tuple[dict[str, Node], lock.Partition]
        Validated nodes and direct edges for each selected group.
    """
    manifest = lock.decode(manifest_bytes)
    document = lock.decode(lock_bytes)
    _check_environment(environment)
    nodes, root, partitions, metadata = lock.index_lock(document, environment)
    project = _root(manifest, root)
    constraint = lock.text(project.get("requires-python"))
    require(document.get("requires-python") == constraint, "python_mismatch")
    _check_python(environment, constraint)
    declared = lock.table(manifest.get("dependency-groups", {}))
    require(declared.keys() == partitions.keys(), "group_mismatch")
    require("runtime" not in declared and groups <= declared.keys(), "unknown_group")
    require(
        metadata.keys() <= {"requires-dist", "requires-dev"}, "unsupported_metadata"
    )
    dev = lock.table(metadata.get("requires-dev", {}))
    require(dev.keys() == partitions.keys(), "metadata_groups")
    _bind_partition(
        project.get("dependencies", []),
        root.dependencies,
        nodes,
        metadata.get("requires-dist"),
    )
    for group, edges in partitions.items():
        _bind_partition(declared[group], edges, nodes, dev[group])
    return nodes, {
        "runtime": root.dependencies,
        **{key: partitions[key] for key in sorted(groups)},
    }
