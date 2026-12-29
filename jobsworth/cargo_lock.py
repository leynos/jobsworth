"""Bind supplied Cargo package references without inferring graph selection."""

import dataclasses as dc
import enum
import hashlib
import pathlib
import re
import tomllib

from jobsworth.cargo_graph import Capture, CargoPackage, CargoSelection, bind_metadata

_MAX_LOCK = 8 * 1024 * 1024
_MAX_METADATA = 32 * 1024 * 1024
_GENERATION = 4
_MAX_ROWS = 32768
_SOURCE = re.compile(
    r"(?:registry\+https://[^\s#@]+|git\+https://[^\s#@]+#[a-f0-9]{40})"
)
_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[\w.-]+)?(?:\+[\w.-]+)?", re.ASCII)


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
    source = record.get("source")
    return Reference(name, version, None if source is None else _text(source, _SOURCE))


def _records(raw: bytes) -> list[object]:
    """Admit only version four with a non-empty package array.

    Returns
    -------
    list
        Bounded rows awaiting validation.

    Raises
    ------
    TypeError
        If the package value is not an array.
    """
    document = tomllib.loads(raw.decode("utf-8"))
    _require(condition=document.keys() == {"version", "package"})
    _require(condition=type(document["version"]) is int)
    _require(condition=document["version"] == _GENERATION)
    records = document["package"]
    if not isinstance(records, list):
        raise TypeError
    _require(condition=1 <= len(records) <= _MAX_ROWS)
    return records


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
        records = _records(raw)
        rows = frozenset(_row(record) for record in records)
    except ValueError, TypeError, RecursionError, OverflowError:
        return None
    return Inventory(digest, rows) if len(rows) == len(records) else None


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
    if any(
        item.source is None
        and not _local_manifest(item.manifest_path, selection.workspace_root)
        for item in selection.packages
    ):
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
