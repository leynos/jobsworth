"""Decode the supported bounded uv lock format into unique package nodes."""

import re
import tomllib
import typing as typ

from packaging.markers import Marker
from packaging.utils import canonicalize_name
from packaging.version import Version

from jobsworth.python_inventory import AdmissionError, Edge, Node

type Table = dict[str, object]
type Partition = dict[str, tuple[Edge, ...]]

_PACKAGE_LIMIT = 4096
_EDGE_LIMIT = 16384
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_HOST = rf"https://{_LABEL}(?:\.{_LABEL})*"
_GIT = re.compile(_HOST + r"/[A-Za-z0-9_./-]+\?rev=([0-9a-f]{40})#\1")
_REGISTRY = re.compile(_HOST + r"(?:/[A-Za-z0-9_./-]*)?")


def require(condition: object, code: str) -> None:
    """Fail closed, for example when a marker is malformed.

    Raises
    ------
    AdmissionError
        If the input violates a profile invariant.
    """
    if not condition:
        raise AdmissionError(code)


def table(value: object) -> Table:
    """Admit a TOML table, e.g. a package source.

    Returns
    -------
    Table
        The validated mapping.

    Raises
    ------
    AdmissionError
        If the supplied value is not a table.
    """
    if not isinstance(value, dict):
        raise AdmissionError("invalid_table")
    return typ.cast("Table", value)


def array(value: object) -> list[object]:
    """Admit a TOML array, e.g. the ordered dependencies.

    Returns
    -------
    list[object]
        The supplied sequence.

    Raises
    ------
    AdmissionError
        If a scalar was supplied.
    """
    if not isinstance(value, list):
        raise AdmissionError("invalid_array")
    return typ.cast("list[object]", value)


def text(value: object) -> str:
    """Require non-blank exact text, e.g. a revision.

    Returns
    -------
    str
        The exact validated spelling.

    Raises
    ------
    AdmissionError
        If text is missing or padded.
    """
    if not isinstance(value, str) or not value:
        raise AdmissionError("invalid_text")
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


def _source(record: Table) -> str:
    """Bind one source, e.g. Git with agreeing revision and fragment.

    Returns
    -------
    str
        The original source with immutable revision where applicable.
    """
    source = table(record.get("source"))
    if source == {"editable": "."}:
        return "."
    if set(source) == {"registry"}:
        url = text(source["registry"])
        require(bool(_REGISTRY.fullmatch(url)), "registry_source")
        return url
    require(set(source) == {"git"}, "unsupported_source")
    url = text(source["git"])
    require(bool(_GIT.fullmatch(url)), "git_source")
    return url


def _edge(value: object) -> Edge:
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
    return Edge(name(item.get("name")), extras, marker)


def edges(value: object) -> tuple[Edge, ...]:
    """Decode all outgoing edges, preserving repeated names for validation.

    Returns
    -------
    tuple[Edge, ...]
        Ordered edges including conditional dependencies.
    """
    return tuple(_edge(item) for item in array(value))


def partitions(value: object) -> Partition:
    """Decode group edges, for example dev requirements.

    Returns
    -------
    Partition
        Edges indexed by canonical partition name.
    """
    result = {}
    for key, items in table(value).items():
        require(key == name(key), "noncanonical_partition")
        result[key] = edges(items)
    return result


def _node(item: Table) -> Node:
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
        edges(item.get("dependencies", [])),
        partitions(item.get("optional-dependencies", {})),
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
            require(target.source != ".", "local_dependency")
            require(edge.extras <= target.optional.keys(), "missing_extra")


def index_lock(lock: Table) -> tuple[dict[str, Node], Node, Partition, Table]:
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
        node = _node(item)
        require(node.name not in nodes, "ambiguous_package")
        nodes[node.name] = node
        if node.source == ".":
            roots.append(node)
            metadata = table(item.get("metadata"))
            groups = partitions(item.get("dev-dependencies", {}))
        else:
            require("dev-dependencies" not in item, "nested_groups")
    require(len(roots) == 1, "missing_or_multiple_roots")
    _check_edges(nodes, groups)
    return nodes, roots[0], groups, metadata
