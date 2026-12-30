"""Cargo identity and graph invariants independent of capture and decoding.

Frozen, slotted records describe Cargo packages, selections, captures and
graphs. The cargo_graph adapter checks the capture and uses cargo_json to
decode the wire input before supplying graph facts. require_context validates
the selection. selected_graph checks the inventory and edge closure. For
example, a missing dependency node prevents publication of a partial graph.
"""

import dataclasses as dc
import re
import typing as typ
from types import MappingProxyType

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


class CargoBindingError(ValueError):
    """The selected workspace or graph lacks valid binding evidence."""


def _explicit_scope(selection: CargoSelection) -> bool:
    """Check graph scope, for example rejecting a runtime-only selection.

    Returns
    -------
    bool
        Whether roots and dependency kinds describe an explicit selection.
    """
    return (
        bool(selection.roots)
        and selection.kinds == "all"
        and isinstance(selection.no_default_features, bool)
        and isinstance(selection.all_features, bool)
    )


def _canonical_digest(value: str) -> bool:
    """Check the lock fingerprint, rejecting uppercase or abbreviated hashes.

    Returns
    -------
    bool
        True for 64 lowercase hexadecimal digits, including leading zeroes.
    """
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def require_context(selection: CargoSelection) -> None:
    """Validate all context facts, for example rejecting a blank platform.

    Raises
    ------
    CargoBindingError
        If the selection lacks an explicit context or canonical lock digest.
    """
    msg = "invalid Cargo selection"
    if not (_explicit_scope(selection) and _canonical_digest(selection.lock_digest)):
        raise CargoBindingError(msg)
    for label in (selection.platform, *selection.features):
        if not isinstance(label, str) or not label.strip():
            raise CargoBindingError(msg)


def _closed_inventory(
    identities: frozenset[CargoPackage], edges: dict[str, frozenset[str]]
) -> bool:
    """Check graph coverage, including explicit leaves with no dependencies.

    Returns
    -------
    bool
        True if every identity has a node and every destination is a node.
    """
    nodes = edges.keys()
    if {item.identifier for item in identities} != nodes:
        return False
    return all(targets <= nodes for targets in edges.values())


def selected_graph(
    selection: CargoSelection,
    members: frozenset[str],
    identities: frozenset[CargoPackage],
    edges: dict[str, frozenset[str]],
) -> CargoGraph:
    """Require the selected workspace and a closed, exact package inventory.

    Returns
    -------
    CargoGraph
        A read-only graph including leaves with no dependencies.

    Raises
    ------
    CargoBindingError
        If identities disagree or, for example, an edge leaves the graph.
    """
    require_context(selection)
    if not selection.roots <= members <= edges.keys():
        msg = "inconsistent Cargo workspace"
        raise CargoBindingError(msg)
    if identities != selection.packages or not _closed_inventory(identities, edges):
        msg = "inconsistent Cargo graph"
        raise CargoBindingError(msg)
    return CargoGraph(selection.roots, MappingProxyType(edges.copy()))
