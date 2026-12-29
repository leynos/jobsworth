"""Admit explicit Python profile inputs without environment resolution."""

import dataclasses as dc
import hashlib
import typing as typ

from packaging.markers import Environment, UndefinedComparison, UndefinedEnvironmentName
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.version import Version

from jobsworth import python_lock as lock
from jobsworth.python_inventory import AdmissionError, select
from jobsworth.python_lock import require

if typ.TYPE_CHECKING:
    from jobsworth.python_inventory import Edge, Node, Package


@dc.dataclass(frozen=True, slots=True)
class Admission:
    """Immutable inventory or a stable failure plus both input digests."""

    packages: tuple[Package, ...]
    error: str | None
    manifest_sha256: str
    lock_sha256: str


def _check_environment(environment: Environment, constraint: str) -> None:
    """Validate marker completeness and consistency, e.g. 3.14 and 3.14.1."""
    require(set(environment) == Environment.__required_keys__, "incomplete_environment")
    for value in environment.values():
        lock.text(value)
    full = Version(environment["python_full_version"])
    require(
        environment["python_version"] == f"{full.major}.{full.minor}",
        "inconsistent_environment",
    )
    require(full in SpecifierSet(constraint), "incompatible_python")


def _bind_requirement(req: Requirement, edge: Edge, node: Node) -> None:
    """Match declared bounds, markers, extras and Git pins, e.g. a direct URL."""
    require(req.marker == edge.marker, "marker_mismatch")
    require({lock.name(item) for item in req.extras} == edge.extras, "extras_mismatch")
    require(Version(node.version) in req.specifier, "version_mismatch")
    url, separator, revision = node.source.partition("?rev=")
    expected = f"git+{url}@{revision.partition('#')[0]}" if separator else None
    require(req.url == expected, "source_mismatch")


def _bind_partition(
    declared: object, edges: tuple[Edge, ...], nodes: dict[str, Node]
) -> None:
    """Check one direct partition, e.g. the runtime dependency list."""
    by_name = {edge.name: edge for edge in edges}
    require(len(by_name) == len(edges), "duplicate_edge")
    for value in lock.array(declared):
        req = Requirement(lock.text(value))
        key = lock.name(req.name)
        require(key in by_name, "missing_direct")
        _bind_requirement(req, by_name.pop(key), nodes[key])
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
    nodes, root, partitions = lock.index_lock(document)
    project = _root(manifest, root)
    constraint = lock.text(project.get("requires-python"))
    require(document.get("requires-python") == constraint, "python_mismatch")
    _check_environment(environment, constraint)
    declared = lock.table(manifest.get("dependency-groups", {}))
    require(declared.keys() == partitions.keys(), "group_mismatch")
    require("runtime" not in declared and groups <= declared.keys(), "unknown_group")
    _bind_partition(project.get("dependencies", []), root.dependencies, nodes)
    for group, edges in partitions.items():
        _bind_partition(declared[group], edges, nodes)
    roots = {
        "runtime": root.dependencies,
        **{key: partitions[key] for key in sorted(groups)},
    }
    return select(nodes, roots, environment)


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
    except AdmissionError as exc:
        error = str(exc)
    except (
        ValueError,
        RecursionError,
        OverflowError,
        UndefinedComparison,
        UndefinedEnvironmentName,
    ):
        error = "invalid_input"
    return Admission(
        packages,
        error,
        hashlib.sha256(manifest).hexdigest(),
        hashlib.sha256(lockfile).hexdigest(),
    )
