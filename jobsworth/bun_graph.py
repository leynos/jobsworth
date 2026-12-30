"""Model single-root Bun registry slots and cycle-safe class membership."""

import dataclasses
import re

from semantic_version import NpmSpec, Version

from .bun_document import InvalidBunError, mapping, optional_peers, require, strings

_NAME = r"(?:@[\w.-]+/)?[\w.-]+"
_SLOT = re.compile(rf"{_NAME}(?:/{_NAME})*", re.ASCII)
_HASH = re.compile(r"sha512-[A-Za-z0-9+/]{85}[AQgw]==")
_WIDTH = 4
_MAX_SLOTS = 10_000
_MAX_PATH = 512
_MAX_EDGES = 100_000


@dataclasses.dataclass(frozen=True, slots=True)
class Record:
    """Represent a locked registry occurrence, e.g. a/b at 1.0.0."""

    path: str
    name: str
    version: str
    registry: str
    integrity: str
    edges: tuple[tuple[str, bool | None], ...]
    package_url: str = dataclasses.field(default="", kw_only=True, repr=False)


def _edges(value: object) -> tuple[tuple[str, bool | None], ...]:
    """Include optional and peer declarations for conservative inventory.

    Returns
    -------
    tuple[tuple[str,bool | None], ...]
    """
    meta = mapping(value)
    require(
        meta.keys()
        <= {
            "dependencies",
            "optionalDependencies",
            "peerDependencies",
            "optionalPeers",
            "bin",
            "os",
            "cpu",
        },
        "metadata",
    )
    required = strings(meta.get("dependencies", {}))
    optional = strings(meta.get("optionalDependencies", {}))
    peers = strings(meta.get("peerDependencies", {}))
    unresolved = optional_peers(meta, "metadata")
    require(unresolved <= peers.keys(), "metadata")
    # An unresolved peer may have been required by its original manifest.
    status: dict[str, bool | None] = dict.fromkeys(optional, True)
    status.update(dict.fromkeys(peers, False))
    status.update(dict.fromkeys(unresolved, None))
    status.update(dict.fromkeys(required, False))
    require(all(re.fullmatch(_NAME, n, re.ASCII) for n in status), "name")
    return tuple(sorted(status.items()))


def _version(version: str) -> None:
    """Check that a locked version is literal, e.g. 1.0.0.

    Raises
    ------
    InvalidBunError
        For malformed semantic versions.
    """
    try:
        Version(version)
    except ValueError as error:
        raise InvalidBunError("version") from error


def _identity(path: str, identity: object) -> tuple[str, str]:
    """Bind the final slot component to the named registry package.

    Returns
    -------
    tuple[str, str]
    """
    require(len(path) <= _MAX_PATH, "limit")
    require(bool(_SLOT.fullmatch(path)), "slot")
    require(isinstance(identity, str), "identity")
    name, _, version = str(identity).rpartition("@")
    require(bool(re.fullmatch(_NAME, name, re.ASCII)), "name")
    require(path in {name, _parent(path) + "/" + name}, "identity")
    _version(version)
    return name, version


def _record(path: str, value: object) -> Record:
    """Read one registry tuple, e.g. a resolved nested package.

    Returns
    -------
    Record

    Raises
    ------
    InvalidBunError
        For unsupported tuple shapes.
    """
    if not isinstance(value, list) or len(value) != _WIDTH:
        raise InvalidBunError("tuple")
    identity, package_url, meta, integrity = value
    name, version = _identity(path, identity)
    require(isinstance(package_url, str), "registry")
    require(
        isinstance(integrity, str) and bool(_HASH.fullmatch(integrity)), "integrity"
    )
    return Record(
        path,
        name,
        version,
        "",
        str(integrity),
        _edges(meta),
        package_url=str(package_url),
    )


def records(value: object) -> dict[str, Record]:
    """Return bounded records keyed by exact slot, e.g. a/b.

    Returns
    -------
    dict[str, Record]
    """
    packages = mapping(value)
    require(0 < len(packages) <= _MAX_SLOTS, "limit")
    result = {k: _record(k, v) for k, v in packages.items()}
    require(sum(len(r.edges) for r in result.values()) <= _MAX_EDGES, "limit")
    return result


def _parent(path: str) -> str:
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
        path = _parent(path)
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
        elif optional is None:
            uncertain.add((record.path, name))
        elif not optional:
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


def satisfies(version: str, request: str) -> bool:
    """Check direct requests, e.g. 1.0.0 satisfies ^1.

    Returns
    -------
    bool
    """
    try:
        return NpmSpec(request).match(Version(version))
    except ValueError:
        return False
