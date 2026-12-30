"""Bind a complete Cargo resolution to independently captured input evidence.

The caller supplies trusted invocation facts. This module parses only data and
never resolves dependencies. Schema checks and graph construction stay together
because edge admissibility depends on the selected package inventory.
Opaque identifiers are local to one capture.
"""

import dataclasses as dc
import hashlib
import re
import typing as typ
from pathlib import PurePosixPath
from types import MappingProxyType

from jobsworth.cargo_json import decode_metadata

if typ.TYPE_CHECKING:
    import collections.abc as cabc


@dc.dataclass(frozen=True, slots=True)
class CargoGraph:
    """Selected roots and complete outgoing edges, including empty leaves.

    Attributes
    ----------
    roots : frozenset[str]
        Selected workspace package IDs from the trusted request.
    edges : Mapping[str, frozenset[str]]
        Read-only outgoing package IDs for every node, including leaves.
    """

    roots: frozenset[str]
    edges: cabc.Mapping[str, frozenset[str]]


@dc.dataclass(frozen=True, slots=True)
class CargoPackage:
    """An expected resolution identity with its activated node features.

    Attributes
    ----------
    identifier : str
        Opaque package ID local to this resolution.
    name : str
        Exact package name.
    version : str
        Resolved version.
    source : str or None
        Resolved Cargo source, or None for a local package.
    manifest_path : str
        Absolute POSIX manifest path identifying the package location.
    features : frozenset[str]
        Activated features on this node, including transitive activation.
    """

    identifier: str
    name: str
    version: str
    source: str | None
    manifest_path: str
    features: frozenset[str]


@dc.dataclass(frozen=True, slots=True)
class CargoSelection:
    """Caller-attested context including exact invocation feature flags.

    Attributes
    ----------
    workspace_root : str
        Absolute POSIX root of the audited workspace.
    roots : frozenset[str]
        Requested workspace package IDs.
    platform : str
        Target platform used for resolution.
    features : frozenset[str]
        Requested feature flags, distinct from each node's activated set.
    lock_digest : str
        Trusted digest of the selected lockfile bytes.
    packages : frozenset[CargoPackage]
        Independently expected identities and activated features.
    kinds : str
        Dependency kinds included in the resolution.
    no_default_features : bool
        Whether the invocation disabled default features.
    all_features : bool
        Whether the invocation requested every feature.
    """

    workspace_root: str
    roots: frozenset[str]
    platform: str
    features: frozenset[str]
    lock_digest: str
    packages: frozenset[CargoPackage]
    kinds: str = "all"
    no_default_features: bool = False
    all_features: bool = False


@dc.dataclass(frozen=True, slots=True)
class Capture:
    """A trusted receipt binding an invocation to its raw metadata digest.

    Attributes
    ----------
    selection : CargoSelection
        Independently attested invocation settings and resolved packages.
    digest : str
        Lower-case hexadecimal SHA-256 of the original metadata bytes.
    """

    selection: CargoSelection
    digest: str


class _InvalidMetadataError(ValueError):
    """A structural or identity requirement was violated."""


def _require(*, condition: bool) -> None:
    """Reject missing evidence, for example an absent root set.

    Raises
    ------
    _InvalidMetadataError
        If the required evidence is absent or invalid.
    """
    if not condition:
        raise _InvalidMetadataError


def _text(value: object) -> str:
    """Reject unknown identities, for example a blank package source.

    Returns
    -------
    str
        The original nonblank text.

    Raises
    ------
    _InvalidMetadataError
        If the required evidence is absent or invalid.
    """
    if isinstance(value, str) and value.strip():
        return value
    raise _InvalidMetadataError


def _path(value: object) -> str:
    """Require a canonical absolute path, for example '/work/Cargo.toml'.

    Returns
    -------
    str
        The unchanged absolute path.
    """
    path = _text(value)
    parsed = PurePosixPath(path)
    _require(
        condition=parsed.is_absolute()
        and ".." not in parsed.parts
        and str(parsed) == path
    )
    return path


def _fields(value: object) -> dict[str, object]:
    """Require a JSON object, for example a resolve node.

    Returns
    -------
    dict[str, object]
        The JSON object.

    Raises
    ------
    _InvalidMetadataError
        If the required evidence is absent or invalid.
    """
    if isinstance(value, dict):
        return {_text(k): v for k, v in value.items()}
    raise _InvalidMetadataError


def _items(value: object) -> list[object]:
    """Require an explicit array, including for example an empty edge list.

    Returns
    -------
    list[object]
        The array elements in document order.

    Raises
    ------
    _InvalidMetadataError
        If the required evidence is absent or invalid.
    """
    if isinstance(value, list):
        return list(value)
    raise _InvalidMetadataError


def _names(value: object) -> frozenset[str]:
    """Check a unique string array, for example activated features.

    Returns
    -------
    frozenset[str]
        The unique names.
    """
    items = _items(value)
    names = frozenset(_text(item) for item in items)
    _require(condition=len(items) == len(names))
    return names


def _index(value: object) -> dict[str, dict[str, object]]:
    """Index records by opaque ID, rejecting duplicate nodes for example.

    Returns
    -------
    dict[str, dict[str, object]]
        The record for each distinct package ID.
    """
    items = _items(value)
    records = [_fields(item) for item in items]
    index = {_text(item["id"]): item for item in records}
    _require(condition=len(index) == len(records))
    return index


def _package(package: dict[str, object], node: dict[str, object]) -> CargoPackage:
    """Retain the manifest identity of a local package with null source.

    Returns
    -------
    CargoPackage
        The combined package and node identity.
    """
    source = package["source"]
    return CargoPackage(
        _text(package["id"]),
        _text(package["name"]),
        _text(package["version"]),
        None if source is None else _text(source),
        _path(package["manifest_path"]),
        _names(node["features"]),
    )


def _dependency_id(value: object) -> str:
    """Bind one expanded edge, including renamed dependencies such as aliases.

    Returns
    -------
    str
        The opaque destination ID after every kind record is validated.
    """
    edge = _fields(value)
    _text(edge["name"])
    kinds = _items(edge["dep_kinds"])
    _require(condition=bool(kinds))
    for raw in kinds:
        record = _fields(raw)
        kind = record["kind"]
        _require(condition=kind is None or _text(kind) in {"dev", "build"})
        if record["target"] is not None:
            _text(record["target"])
    return _text(edge["pkg"])


def _destinations(node: dict[str, object]) -> frozenset[str]:
    """Check both edge lists, allowing multiple aliases for one package.

    Returns
    -------
    frozenset[str]
        The set of outgoing package IDs.
    """
    targets = _names(node["dependencies"])
    expanded = {_dependency_id(dep) for dep in _items(node["deps"])}
    _require(condition=targets == expanded)
    return targets


def _graph(document: dict[str, object], selection: CargoSelection) -> CargoGraph:
    """Bind the full resolution, including explicit leaves such as empty deps.

    Returns
    -------
    CargoGraph
        A closed graph over the selected roots.
    """
    version = document["version"]
    _require(condition=type(version) is int and version == 1)
    _require(condition=_path(document["workspace_root"]) == selection.workspace_root)
    members = _names(document["workspace_members"])
    packages = _index(document["packages"])
    nodes = _index(_fields(document["resolve"])["nodes"])
    _require(condition=selection.roots <= members <= packages.keys())
    _require(condition=packages.keys() == nodes.keys())
    identities = {_package(pkg, nodes[key]) for key, pkg in packages.items()}
    _require(condition=identities == selection.packages)
    edges = {key: _destinations(node) for key, node in nodes.items()}
    _require(condition=all(targets <= nodes.keys() for targets in edges.values()))
    return CargoGraph(selection.roots, MappingProxyType(edges))


def _validate_context(selection: CargoSelection) -> None:
    """Admit only explicit all-kind selections, for example a workspace build."""
    _require(condition=bool(selection.roots))
    _require(condition=selection.kinds == "all")
    _require(condition=isinstance(selection.no_default_features, bool))
    _require(condition=isinstance(selection.all_features, bool))
    _text(selection.platform)
    _require(condition=re.fullmatch(r"[0-9a-f]{64}", selection.lock_digest) is not None)
    for feature in selection.features:
        _text(feature)


def bind_metadata(
    raw: bytes, expected: CargoSelection, capture: Capture | None
) -> CargoGraph | None:
    """Return unknown for missing, incompatible or malformed evidence.

    For example, `bind_metadata(b"{}", expected, None)` returns `None`.
    An explicit empty feature set is a valid selection.

    Parameters
    ----------
    raw : bytes
        Untrusted format 1 metadata. The caller must enforce a byte limit
        before passing the complete document to this function.
    expected : CargoSelection
        Independently trusted request and expected package inventory.
    capture : Capture or None
        Trusted invocation receipt obtained independently of the document.
        Missing evidence yields an unknown result.

    Returns
    -------
    CargoGraph | None
        The validated graph or None for unknown evidence.
    """
    outcome = inspect_binding(raw, expected, capture)
    return outcome if isinstance(outcome, CargoGraph) else None


type BindingFailure = typ.Literal[
    "missing_capture",
    "selection_mismatch",
    "digest_mismatch",
    "invalid_context",
    "malformed_json",
    "invalid_schema",
]


def inspect_binding(
    raw: bytes, expected: CargoSelection, capture: Capture | None
) -> CargoGraph | BindingFailure:
    """Explain a binding failure without exposing supplied values.

    Returns
    -------
    CargoGraph | BindingFailure
        A complete graph or a fixed reason, for example missing_capture.
    """
    if capture is None:
        return "missing_capture"
    if capture.selection != expected:
        return "selection_mismatch"
    if hashlib.sha256(raw).hexdigest() != capture.digest:
        return "digest_mismatch"
    try:
        # Equality alone admits integer flags because 0 == False and 1 == True.
        _validate_context(expected)
        _validate_context(capture.selection)
    except ValueError, TypeError:
        return "invalid_context"
    failure: BindingFailure = "malformed_json"
    try:
        document = decode_metadata(raw)
        failure = "invalid_schema"
        return _graph(_fields(document), expected)
    except ValueError, KeyError, RecursionError, TypeError:
        return failure
