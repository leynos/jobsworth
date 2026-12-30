"""Translate validated Bun package tuples into graph records.

The profile adapter calls records to bind each slot to its package identity
and satisfies to check direct requests and overrides. Shape checks use
bun_document while bun_graph owns the containing path and traversal rules.
"""

import re

from semantic_version import NpmSpec, Version

from .bun_document import InvalidBunError, mapping, optional_peers, require, strings
from .bun_graph import Optionality, Record, parent_path

_NAME = r"(?:@[\w.-]+/)?[\w.-]+"
_SLOT = re.compile(rf"{_NAME}(?:/{_NAME})*", re.ASCII)
_HASH = re.compile(r"sha512-[A-Za-z0-9+/]{85}[AQgw]==")
_WIDTH = 4
_MAX_SLOTS = 10_000
_MAX_PATH = 512
_MAX_EDGES = 100_000


def _edges(value: object) -> tuple[tuple[str, Optionality], ...]:
    """Include optional and peer declarations for conservative inventory.

    Returns
    -------
    tuple[tuple[str,Optionality], ...]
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
    status: dict[str, Optionality] = dict.fromkeys(optional, Optionality.OPTIONAL)
    status.update(dict.fromkeys(peers, Optionality.REQUIRED))
    status.update(dict.fromkeys(unresolved, Optionality.UNCERTAIN))
    status.update(dict.fromkeys(required, Optionality.REQUIRED))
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
    require(path in {name, parent_path(path) + "/" + name}, "identity")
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
        None,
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
    require(len(packages) <= _MAX_SLOTS, "limit")
    result = {k: _record(k, v) for k, v in packages.items()}
    require(sum(len(r.edges) for r in result.values()) <= _MAX_EDGES, "limit")
    return result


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
