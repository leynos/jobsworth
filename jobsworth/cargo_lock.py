"""Bind supplied Cargo package references without inferring graph selection."""

import dataclasses as dc
import enum
import hashlib
import pathlib
import re
import tomllib
import urllib.parse

from jobsworth.cargo_graph import Capture, CargoPackage, CargoSelection, bind_metadata

_MAX_LOCK = 8 * 1024 * 1024
_MAX_METADATA = 32 * 1024 * 1024
_GENERATION = 4
_MAX_ROWS = 32768
_SOURCE = re.compile(
    r"(?:registry\+https://[^\s#@]+|git\+https://[^\s#@]+#[a-f0-9]{40})"
)
_NUMBER = r"(?:0|[1-9][0-9]*)"
_PRE = rf"(?:{_NUMBER}|[0-9]*[A-Za-z-][A-Za-z0-9-]*)"
_VERSION = re.compile(
    rf"{_NUMBER}\.{_NUMBER}\.{_NUMBER}(?:-{_PRE}(?:\.{_PRE})*)?"
    r"(?:\+[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?"
)
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_MAX_HOST = 253


@dc.dataclass(frozen=True, slots=True)
class Reference:
    """A literal package key, for example a local root with its manifest."""

    name: str
    version: str
    source: str | None = None
    manifest_path: str | None = None


@dc.dataclass(frozen=True, slots=True)
class Inventory:
    """Distinct version-four rows and the digest of the original lock bytes."""

    digest: str
    rows: frozenset[Reference]
    unused_patches: frozenset[Reference] = frozenset()


class State(enum.StrEnum):
    """Distinguish a known unselected source from insufficient evidence."""

    SELECTED = "selected"
    LOCK_ONLY = "lock-only"
    UNKNOWN = "unknown"


@dc.dataclass(frozen=True, slots=True)
class Binding:
    """A selected opaque identifier, or the reason no binding exists."""

    state: State
    identifier: str | None = None


_UNKNOWN = Binding(State.UNKNOWN)


def _require(*, condition: bool) -> None:
    """Reject inconsistent evidence atomically, for example duplicate keys.

    Raises
    ------
    ValueError
        If the supplied invariant fails.
    """
    if not condition:
        raise ValueError


def _text(value: object, pattern: re.Pattern[str]) -> str:
    """Require a full string match, rejecting integers even for versions.

    Returns
    -------
    str
        The original exact field.

    Raises
    ------
    TypeError
        If the field is not text.
    """
    if not isinstance(value, str):
        raise TypeError
    _require(condition=pattern.fullmatch(value) is not None)
    return value


def _source(value: object) -> str | None:
    """Validate HTTPS authority without rewriting the literal source.

    Returns
    -------
    str | None
        Original source or None for local packages.
    """
    if value is None:
        return None
    source = _text(value, _SOURCE)
    parsed = urllib.parse.urlsplit(source)
    host = parsed.hostname or ""
    _require(condition=len(host) <= _MAX_HOST)
    _require(condition=all(_LABEL.fullmatch(label) for label in host.split(".")))
    _require(condition=not parsed.netloc.endswith(":"))
    _require(condition=parsed.port != 0)
    return source


def _row(record: object) -> Reference:
    """Project identity fields without interpreting dependency edges.

    Returns
    -------
    Reference
        An external key or a local key without an invented manifest path.

    Raises
    ------
    ValueError
        If any identity field is missing or malformed.
    """
    if not isinstance(record, dict) or record.keys() - {
        "name",
        "version",
        "source",
        "dependencies",
        "checksum",
    }:
        raise ValueError
    name = _text(record.get("name"), re.compile(r"[\w-]+"))
    version = _text(record.get("version"), _VERSION)
    return Reference(name, version, _source(record.get("source")))


def _rows(records: object) -> frozenset[Reference]:
    """Project one non-empty package array, refusing duplicates.

    Returns
    -------
    frozenset
        A unique identity for every record.

    Raises
    ------
    TypeError
        If the package value is not an array.
    """
    if not isinstance(records, list):
        raise TypeError
    _require(condition=1 <= len(records) <= _MAX_ROWS)
    rows = frozenset(_row(record) for record in records)
    _require(condition=len(rows) == len(records))
    return rows


def _patches(value: object) -> frozenset[Reference]:
    """Keep unused patches separate from selectable packages.

    Returns
    -------
    frozenset
        The declared unused identities, if any.

    Raises
    ------
    TypeError
        If the patch table has an unsupported shape.
    """
    if value is None:
        return frozenset()
    if not isinstance(value, dict) or value.keys() != {"unused"}:
        raise TypeError
    return _rows(dict(value)["unused"])


def _records(raw: bytes, digest: str) -> Inventory:
    """Read version four including optional unused patches.

    Returns
    -------
    Inventory
        Two disjoint sets of lock identities.
    """
    document = tomllib.loads(raw.decode("utf-8"))
    _require(condition=document.keys() - {"patch"} == {"version", "package"})
    _require(condition=type(document["version"]) is int)
    _require(condition=document["version"] == _GENERATION)
    rows = _rows(document["package"])
    patches = _patches(document.get("patch"))
    _require(condition=rows.isdisjoint(patches))
    _require(condition=len(rows) + len(patches) <= _MAX_ROWS)
    return Inventory(digest, rows, patches)


def inventory(raw: bytes) -> Inventory | None:
    """Read identity fields atomically, for example inventory(b'') returns None.

    Returns
    -------
    Inventory | None
        All identity rows, or None for incomplete evidence.
    """
    if len(raw) > _MAX_LOCK:
        return None
    digest = hashlib.sha256(raw).hexdigest()
    try:
        return _records(raw, digest)
    except ValueError, TypeError, RecursionError, OverflowError:
        return None


def _key(package: CargoPackage) -> Reference:
    """Project the fields Cargo.lock can represent, excluding local paths.

    Returns
    -------
    Reference
        A comparable lock key.
    """
    return Reference(package.name, package.version, package.source)


def _local_manifest(path: str, workspace: str) -> bool:
    """Require an exact workspace manifest, for example /work/Cargo.toml.

    Returns
    -------
    bool
        Whether the path is inside the workspace.
    """
    manifest = pathlib.PurePosixPath(path)
    return (
        manifest.name == "Cargo.toml"
        and manifest.is_relative_to(workspace)
        and ".." not in manifest.parts
        and str(manifest) == path
    )


def _resolve(ref: Reference, lock: Inventory, selection: CargoSelection) -> Binding:
    """Require a one-to-one mapping for all selected identities.

    Returns
    -------
    Binding
        An exact package, known absent source, or unresolved identity.
    """
    index = {_key(item): item for item in selection.packages}
    if len(index) != len(selection.packages) or not index.keys() <= lock.rows:
        return _UNKNOWN
    paths = [item.manifest_path for item in selection.packages if item.source is None]
    if len(set(paths)) != len(paths):
        return _UNKNOWN
    if not all(_local_manifest(path, selection.workspace_root) for path in paths):
        return _UNKNOWN
    return _lookup(ref, lock, index)


def _local(ref: Reference, local: CargoPackage | None) -> Binding:
    """Require the manifest as well as a unique local lock key.

    Returns
    -------
    Binding
        The local identifier or unknown.
    """
    if local is None or local.manifest_path != ref.manifest_path:
        return _UNKNOWN
    return Binding(State.SELECTED, local.identifier)


def _lookup(
    ref: Reference, lock: Inventory, index: dict[Reference, CargoPackage]
) -> Binding:
    """Distinguish local manifests from external lock identities.

    Returns
    -------
    Binding
        A validated selected identity or an explicit absence.
    """
    key = dc.replace(ref, manifest_path=None)
    if ref.source is None:
        return _local(ref, index.get(key))
    if ref.manifest_path is not None or key not in lock.rows:
        return _UNKNOWN
    if key not in index:
        return Binding(State.LOCK_ONLY)
    return Binding(State.SELECTED, index[key].identifier)


@dc.dataclass(frozen=True, slots=True)
class Evidence:
    """Original lock bytes, metadata bytes and independent capture receipt."""

    lock: bytes
    metadata: bytes
    capture: Capture | None


def bind_reference(
    ref: Reference,
    selection: CargoSelection,
    evidence: Evidence,
) -> Binding:
    """Bind one supplied reference, for example a missing capture gives UNKNOWN.

    Returns
    -------
    Binding
        An identifier valid only within this independently attested selection.
    """
    lock = inventory(evidence.lock)
    if lock is None or lock.digest != selection.lock_digest:
        return _UNKNOWN
    if (
        len(evidence.metadata) > _MAX_METADATA
        or bind_metadata(evidence.metadata, selection, evidence.capture) is None
    ):
        return _UNKNOWN
    return _resolve(ref, lock, selection)
