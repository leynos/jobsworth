"""Decode the supported bounded uv lock format into unique package nodes.

Translate TOML into python_inventory nodes, bound predicates and typed
sources. The python_profile entry point uses this adapter and its require
helper to reject unsupported input before selection.
"""

import dataclasses as dc
import io
import re
import tokenize
import tomllib
import typing as typ

from packaging.markers import Environment, Marker
from packaging.utils import canonicalize_name
from packaging.version import Version

from jobsworth.python_inventory import (
    Edge,
    GitSource,
    Node,
    RegistrySource,
    Source,
)

type Table = dict[str, object]
type Partition = dict[str, tuple[Edge, ...]]

_PACKAGE_LIMIT = 4096
_EDGE_LIMIT = 16384
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_HOST = rf"https://{_LABEL}(?:\.{_LABEL})*"
_REPOSITORY = rf"(?P<repository>{_HOST}/[A-Za-z0-9_./-]+)"
_REVISION = r"(?P<revision>[0-9a-f]{40})"
_PINNED = _REPOSITORY + r"\?rev=" + _REVISION
_GIT = re.compile(_PINNED + r"#(?P=revision)")
_MANIFEST = re.compile(r"git\+" + _REPOSITORY + "@" + _REVISION)
_METADATA = re.compile(_PINNED)
_REGISTRY = re.compile(_HOST + r"(?:/[A-Za-z0-9_./-]*)?")


class LockError(ValueError):
    """Report a decoding or binding failure with a stable diagnostic."""


@dc.dataclass(frozen=True, slots=True)
class BoundMarker:
    """Bind packaging's parsed comparison to an explicit target environment."""

    marker: Marker
    environment: Environment

    def __call__(self, extra: str) -> bool:
        """Evaluate the predicate for a particular activation such as db.

        Returns
        -------
        bool
            Whether this edge is active in the specified context.
        """
        return self.marker.evaluate({**self.environment, "extra": extra})


def require(condition: object, code: str) -> None:
    """Fail closed, for example when a marker is malformed.

    Raises
    ------
    LockError
        If the input violates a profile invariant.
    """
    if not condition:
        raise LockError(code)


def table(value: object) -> Table:
    """Admit a TOML table, e.g. a package source.

    Returns
    -------
    Table
        The validated mapping.

    Raises
    ------
    LockError
        If the supplied value is not a table.
    """
    if not isinstance(value, dict):
        raise LockError("invalid_table")
    return typ.cast("Table", value)


def array(value: object) -> list[object]:
    """Admit a TOML array, e.g. the ordered dependencies.

    Returns
    -------
    list[object]
        The supplied sequence.

    Raises
    ------
    LockError
        If a scalar was supplied.
    """
    if not isinstance(value, list):
        raise LockError("invalid_array")
    return typ.cast("list[object]", value)


def text(value: object) -> str:
    """Require non-blank exact text, e.g. a revision.

    Returns
    -------
    str
        The exact validated spelling.

    Raises
    ------
    LockError
        If text is missing or padded.
    """
    if not isinstance(value, str) or not value:
        raise LockError("invalid_text")
    require(value.strip() == value, "invalid_text")
    return value


def name(value: object) -> str:
    """Normalize a valid distribution name, e.g. A_B becomes a-b.

    Returns
    -------
    str
        PyPA canonical distribution name.
    """
    return canonicalize_name(text(value), validate=True)


def _depth(value: object, remaining: int) -> None:
    """Reject excess nesting even in ignored metadata such as wheel tags."""
    require(remaining >= 0, "depth_limit")
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            _depth(item, remaining - 1)


def decode(raw: bytes) -> Table:
    """Read bounded UTF-8 bytes, for example a supplied uv.lock.

    Returns
    -------
    Table
        Decoded and depth-checked input.
    """
    require(len(raw) <= 8 * 1024 * 1024, "size_limit")
    result = tomllib.loads(raw.decode("utf-8"))
    _depth(result, 32)
    return result


def _parse_git(value: object, pattern: re.Pattern[str], code: str) -> GitSource:
    """Decode a full Git pin, e.g. a direct requirement with a commit.

    Returns
    -------
    GitSource
        Exact repository and immutable commit.

    Raises
    ------
    LockError
        If the input contains an unsupported qualifier.
    """
    match = pattern.fullmatch(text(value))
    if match is None:
        raise LockError(code)
    return GitSource(match["repository"], match["revision"])


def manifest_git(value: str | None) -> GitSource | None:
    """Decode a direct Git URL, e.g. from a parsed requirement.

    Returns
    -------
    GitSource | None
        A typed pin or absence of a direct URL.
    """
    return None if value is None else _parse_git(value, _MANIFEST, "source_mismatch")


def metadata_git(record: Table) -> GitSource | None:
    """Decode a Git declaration, e.g. in the dev metadata.

    Returns
    -------
    GitSource | None
        A typed pin or absence of a Git field.
    """
    return (
        _parse_git(record["git"], _METADATA, "metadata_source")
        if "git" in record
        else None
    )


def _source(record: Table) -> Source | None:
    """Bind one source, e.g. Git with agreeing revision and fragment.

    Returns
    -------
    Source | None
        Typed identity or the editable project root.
    """
    source = table(record.get("source"))
    if source == {"editable": "."}:
        return None
    if set(source) == {"registry"}:
        url = text(source["registry"])
        require(bool(_REGISTRY.fullmatch(url)), "registry_source")
        return RegistrySource(url)
    require(set(source) == {"git"}, "unsupported_source")
    return _parse_git(source["git"], _GIT, "git_source")


def _validate_variables(marker: Marker) -> None:
    """Check all variable names, including those on unreachable edges.

    Packaging normalizes aliases before this check. Tokenizing the canonical
    expression keeps quoted values distinct from variables such as extras.

    Raises
    ------
    LockError
        If a name requires facts outside the metadata context.
    """
    allowed = Environment.__required_keys__ | {"extra", "and", "or", "not", "in"}
    try:
        for token in tokenize.generate_tokens(io.StringIO(str(marker)).readline):
            if token.type == tokenize.NAME:
                require(token.string in allowed, "unsupported_marker_variable")
    except tokenize.TokenError as exc:
        raise LockError("invalid_input") from exc


def _edge(value: object, environment: Environment) -> Edge:
    """Decode a simple edge, e.g. an extra guarded by a marker.

    Returns
    -------
    Edge
        The normalized dependency and its extra activations.
    """
    item = table(value)
    require(item.keys() <= {"name", "marker", "extra"}, "unsupported_edge")
    marker = Marker(text(item["marker"])) if "marker" in item else None
    extras = frozenset(name(extra) for extra in array(item.get("extra", [])))
    key = name(item.get("name"))
    if marker is None:
        return Edge(key, extras, None)
    _validate_variables(marker)
    # Check operator support even for dormant edges. Only traversal decides
    # applicability, because it knows which extra is active.
    marker.evaluate({**environment, "extra": ""})
    return Edge(key, extras, BoundMarker(marker, environment))


def edges(value: object, environment: Environment) -> tuple[Edge, ...]:
    """Decode all outgoing edges, preserving repeated names for validation.

    Returns
    -------
    tuple[Edge, ...]
        Ordered edges including conditional dependencies.
    """
    return tuple(_edge(item, environment) for item in array(value))


def partitions(value: object, environment: Environment) -> Partition:
    """Decode group edges, for example dev requirements.

    Returns
    -------
    Partition
        Edges indexed by canonical partition name.
    """
    result = {}
    for key, items in table(value).items():
        require(key == name(key), "noncanonical_partition")
        result[key] = edges(items, environment)
    return result


def _node(item: Table, environment: Environment) -> Node:
    """Bind identity and outgoing edges, e.g. a registry dependency.

    Returns
    -------
    Node
        The unique package identity with its outgoing edges.
    """
    require(
        item.keys()
        <= {
            "name",
            "source",
            "version",
            "dependencies",
            "optional-dependencies",
            "dev-dependencies",
            "metadata",
            "sdist",
            "wheels",
        },
        "unsupported_record",
    )
    version = text(item.get("version"))
    Version(version)
    return Node(
        name(item.get("name")),
        version,
        _source(item),
        edges(item.get("dependencies", []), environment),
        partitions(item.get("optional-dependencies", {}), environment),
    )


def _generation(lock: Table) -> None:
    """Admit the witnessed version/revision pair 1/5 only."""
    for key, expected in (("version", 1), ("revision", 5)):
        actual = lock.get(key)
        require(type(actual) is int and actual == expected, "unsupported_generation")
    require(
        lock.keys() <= {"version", "revision", "requires-python", "package"},
        "unsupported_lock",
    )


def _check_edges(nodes: dict[str, Node], groups: Partition) -> None:
    """Check all targets including edges ignored by current markers."""
    blocks = list(groups.values())
    for node in nodes.values():
        blocks.append(node.dependencies)
        blocks.extend(node.optional.values())
    require(sum(map(len, blocks)) <= _EDGE_LIMIT, "edge_limit")
    for block in blocks:
        for edge in block:
            require(edge.name in nodes, "missing_dependency")
            target = nodes[edge.name]
            require(target.source is not None, "local_dependency")
            require(edge.extras <= target.optional.keys(), "missing_extra")


def index_lock(
    lock: Table, environment: Environment
) -> tuple[dict[str, Node], Node, Partition, Table]:
    """Index a single root, e.g. an editable project at the lock directory.

    Returns
    -------
    tuple[dict[str, Node], Node, Partition, Table]
        Name index, root declared groups and direct metadata.
    """
    _generation(lock)
    packages = array(lock.get("package"))
    require(len(packages) <= _PACKAGE_LIMIT, "package_limit")
    nodes = {}
    roots = []
    metadata = {}
    groups = {}
    for raw in packages:
        item = table(raw)
        node = _node(item, environment)
        require(node.name not in nodes, "ambiguous_package")
        nodes[node.name] = node
        if node.source is None:
            roots.append(node)
            metadata = table(item.get("metadata"))
            groups = partitions(item.get("dev-dependencies", {}), environment)
        else:
            require("dev-dependencies" not in item, "nested_groups")
    require(len(roots) == 1, "missing_or_multiple_roots")
    _check_edges(nodes, groups)
    return nodes, roots[0], groups, metadata
