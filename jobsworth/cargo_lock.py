"""Read Cargo lock evidence and validate a caller-attested capture.

Use inventory to project original bytes into an Inventory of Reference keys.
Use bind_reference with Evidence to obtain a Binding and its State. The
adapter asks cargo_graph.bind_metadata to compare Capture and CargoSelection,
including every CargoPackage. It passes admitted records to cargo_binding
without resolving dependencies or inferring selection from lock contents.
"""

import dataclasses as dc
import hashlib
import re
import tomllib
import urllib.parse

from jobsworth.cargo_binding import (
    UNKNOWN,
    Binding,
    InvalidIdentityError,
    Inventory,
    LocalManifest,
    Reference,
    SelectedPackage,
    Selection,
    select_reference,
)
from jobsworth.cargo_binding import State as State
from jobsworth.cargo_graph import Capture, CargoSelection, bind_metadata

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


def _name(value: object) -> str:
    """Check Cargo identifier starts and continuations without normalization.

    Returns
    -------
    str
        Exact name, including permitted hyphens and Unicode join controls.
    """
    name = _text(value, re.compile(r".+"))
    _require(condition=name[:1].isidentifier())
    _require(
        condition=name.translate(str.maketrans("-\u200c\u200d", "___")).isidentifier()
    )
    return name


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
    name = _name(record.get("name"))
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


def _selection(selection: CargoSelection) -> Selection:
    """Translate a validated capture without importing its graph into binding.

    Returns
    -------
    Selection
        Admitted opaque identifiers and their source-qualified keys.
    """
    return Selection(
        selection.lock_digest,
        tuple(
            SelectedPackage(
                item.identifier,
                Reference(item.name, item.version, item.source),
                LocalManifest(item.manifest_path, selection.workspace_root)
                if item.source is None
                else None,
            )
            for item in selection.packages
        ),
    )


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
        return UNKNOWN
    if (
        len(evidence.metadata) > _MAX_METADATA
        or bind_metadata(evidence.metadata, selection, evidence.capture) is None
    ):
        return UNKNOWN
    try:
        admitted = _selection(selection)
    except InvalidIdentityError:
        return UNKNOWN
    return select_reference(ref, lock, admitted)
