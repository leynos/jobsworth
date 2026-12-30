"""Admit explicit Python profile inputs without environment resolution.

The public admit_python entry point binds a static manifest and explicit
marker environment to records decoded by python_lock. It calls
python_inventory.select only after direct declarations agree.
"""

import dataclasses as dc
import hashlib
import typing as typ

from packaging.markers import (
    Environment,
    Marker,
    UndefinedComparison,
    UndefinedEnvironmentName,
)
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.version import Version

from jobsworth import python_lock as lock
from jobsworth.python_inventory import AdmissionError, GitSource, RegistrySource, select
from jobsworth.python_inventory import Package as SelectedPackage
from jobsworth.python_lock import require

if typ.TYPE_CHECKING:
    from jobsworth.python_inventory import Edge, Node


AdmissionCode = typ.NewType("AdmissionCode", str)


@dc.dataclass(frozen=True, slots=True)
class Package(SelectedPackage):
    """Expose the input source spelling alongside the selected typed identity."""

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


def _project(record: SelectedPackage) -> Package:
    """Expose an inventory record, e.g. for comparison with the supplied lock.

    Returns
    -------
    Package
        The same memberships and typed identity with a source accessor.
    """
    return Package(
        record.name,
        record.version,
        record.source_identity,
        record.groups,
        record.direct_groups,
        record.extras,
    )


@dc.dataclass(frozen=True, slots=True)
class Admission:
    """Immutable inventory or a stable failure plus both input digests."""

    packages: tuple[Package, ...]
    error: AdmissionCode | None
    manifest_sha256: str
    lock_sha256: str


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


def _inventory(
    manifest: lock.Table,
    document: lock.Table,
    environment: Environment,
    groups: frozenset[str],
) -> tuple[Package, ...]:
    """Bind the manifest before traversing runtime and e.g. dev roots.

    Returns
    -------
    tuple[Package, ...]
        The reachable package closure.
    """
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
    roots = {
        "runtime": root.dependencies,
        **{key: partitions[key] for key in sorted(groups)},
    }
    return tuple(_project(item) for item in select(nodes, roots))


def admit_python(
    manifest: bytes,
    lockfile: bytes,
    environment: Environment,
    groups: frozenset[str] = frozenset(),
) -> Admission:
    """Admit supplied TOML bytes against a complete explicit marker environment.

    For example, passing frozenset({"dev"}) includes applicable runtime and
    development dependencies. An unbound dependency returns no packages.

    Returns
    -------
    Admission
        Both raw digests and either a complete selection or a failure.
    """
    packages = ()
    error = None
    try:
        packages = _inventory(
            lock.decode(manifest), lock.decode(lockfile), environment, groups
        )
    except (AdmissionError, lock.LockError) as exc:
        error = AdmissionCode(str(exc))
    except (
        ValueError,
        RecursionError,
        OverflowError,
        UndefinedComparison,
        UndefinedEnvironmentName,
    ):
        error = AdmissionCode("invalid_input")
    return Admission(
        packages,
        error,
        hashlib.sha256(manifest).hexdigest(),
        hashlib.sha256(lockfile).hexdigest(),
    )
