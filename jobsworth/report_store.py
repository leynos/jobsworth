"""Preserve opaque reports and bind each capture to a private receipt.

A receipt attests only to the caller's supplied bytes and metadata. The
trusted decision record must keep its digest separately from the store.
"""

import dataclasses as dc
import datetime as dt
import typing as typ

from jobsworth.explanation_json import canonical, decode_json, digest, members
from jobsworth.package_admission import coordinates

REPORT_LIMIT = 32 * 1024 * 1024
RECORD_LIMIT = 1024
RECEIPT_LIMIT = 1024 * 1024
type ObjectKind = typ.Literal[
    "report", "receipt", "record", "sidecar", "coverage", "diagnostics"
]


class RetentionError(ValueError):
    """The supplied capture or stored objects cannot support a faithful replay."""


class ReportStore(typ.Protocol):
    """Write-once private storage for a report and its separate receipts."""

    def put(self, kind: ObjectKind, key: str, data: bytes) -> None:
        """Publish complete bytes or verify an identical previous publication."""
        ...

    def get(self, kind: ObjectKind, key: str) -> bytes:
        """Read one bounded object, for example a retained report by digest."""
        ...


def validate_key(key: str) -> None:
    """Check a full lower-case SHA-256 reference before any storage access.

    Raises
    ------
    RetentionError
        If the key is malformed, for example a bare hex string.
    """
    if not isinstance(key, str) or not coordinates(key, None).has_digest:
        raise RetentionError


def verify_object(data: bytes, key: str, limit: int) -> None:
    """Verify the bounded object, including an empty report.

    Raises
    ------
    RetentionError
        For oversized or mismatched content.
    """
    if not isinstance(data, bytes) or len(data) > limit:
        raise RetentionError("object-size")
    if digest(data) != key:
        raise RetentionError("object-content")


def _text(value: object) -> str:
    """Require nonblank scalar text, for example a feed revision.

    Returns
    -------
    str
        Exact text without trimming.

    Raises
    ------
    RetentionError
        If the value cannot identify a supplied fact.
    """
    if not isinstance(value, str) or not value:
        raise RetentionError
    if value != value.strip():
        raise RetentionError
    try:
        value.encode("utf-8")
    except UnicodeError as error:
        raise RetentionError from error
    return value


@dc.dataclass(frozen=True, slots=True)
class Provenance:
    """Capture facts at one UTC instant, with distinct names even for equal inputs."""

    scanner: str
    version: str
    document: str
    feed: str
    source: str
    inputs: tuple[tuple[str, str], ...]
    policy: str
    evaluated_at: dt.datetime

    def __post_init__(self) -> None:
        """Reject ambiguous provenance before publishing either object.

        Raises
        ------
        RetentionError
            For example, if an input name is repeated or time lacks UTC.
        """
        for value in (
            self.scanner,
            self.version,
            self.document,
            self.feed,
            self.policy,
        ):
            _text(value)
        validate_key(self.source)
        if self.evaluated_at.tzinfo is not dt.UTC:
            raise RetentionError
        named = dict(self.inputs)
        if not 0 < len(named) == len(self.inputs):
            raise RetentionError
        for name, key in named.items():
            _text(name)
            validate_key(key)
        object.__setattr__(self, "inputs", tuple(sorted(named.items())))


def _receipt(facts: Provenance, report_key: str) -> bytes:
    """Encode the closed version-one receipt, including the exact report key.

    Returns
    -------
    bytes
        Canonical private JSON suitable for independent hashing.

    Raises
    ------
    RetentionError
        If the complete receipt exceeds its read bound.
    """
    data = canonical({
        "schema_version": 1,
        "report_digest": report_key,
        "scanner": facts.scanner,
        "version": facts.version,
        "document": facts.document,
        "feed": facts.feed,
        "source": facts.source,
        "inputs": dict(facts.inputs),
        "policy": facts.policy,
        "evaluated_at": facts.evaluated_at.isoformat(),
    })
    if len(data) > RECEIPT_LIMIT:
        raise RetentionError
    return data


def retain(store: ReportStore, raw: bytes, provenance: Provenance) -> str:
    """Publish a supplied report before publishing its provenance receipt.

    Parameters
    ----------
    store : ReportStore
        Private write-once storage outside the source tree.
    raw : bytes
        Original bytes, even for an incomplete capture.
    provenance : Provenance
        Facts supplied by the trusted caller.

    Returns
    -------
    str
        Receipt digest to preserve alongside the decision for later recovery.

    Raises
    ------
    RetentionError
        If the report exceeds the read limit.

    Notes
    -----
    For example, retain(store, b'', facts) records zero bytes without
    asserting that any check ran. Storage failures propagate to the caller.
    """
    if not isinstance(raw, bytes) or len(raw) > REPORT_LIMIT:
        raise RetentionError
    report_key = digest(raw)
    receipt = _receipt(provenance, report_key)
    key = digest(receipt)
    store.put("report", report_key, raw)
    store.put("receipt", key, receipt)
    return key


def _decode_provenance(fields: dict[str, object]) -> Provenance:
    """Bind the required receipt fields to immutable domain values.

    Returns
    -------
    Provenance
        The capture facts, including the original evaluation time.
    """
    return Provenance(
        scanner=_text(fields["scanner"]),
        version=_text(fields["version"]),
        document=_text(fields["document"]),
        feed=_text(fields["feed"]),
        source=_text(fields["source"]),
        inputs=tuple(
            (name, _text(key)) for name, key in members(fields["inputs"]).items()
        ),
        policy=_text(fields["policy"]),
        evaluated_at=dt.datetime.fromisoformat(_text(fields["evaluated_at"])),
    )


def _decode(data: bytes) -> tuple[str, Provenance]:
    """Recover a canonical receipt without accepting aliases or extra fields.

    Returns
    -------
    tuple[str, Provenance]
        The original report key and independently checked facts.

    Raises
    ------
    RetentionError
        If the receipt cannot round trip byte for byte.
    """
    try:
        fields = members(decode_json(data))
        report_key = _text(fields["report_digest"])
        validate_key(report_key)
        facts = _decode_provenance(fields)
    except (ValueError, KeyError, TypeError, RecursionError) as error:
        raise RetentionError from error
    if data != _receipt(facts, report_key):
        raise RetentionError
    return report_key, facts


def recover(store: ReportStore, key: str) -> tuple[bytes, Provenance]:
    """Verify both objects against an independently retained receipt digest.

    Parameters
    ----------
    store : ReportStore
        Private storage used for the original publication.
    key : str
        Trusted receipt digest returned by retain.

    Returns
    -------
    tuple[bytes, Provenance]
        Exact bytes and metadata, for example for historical explanation.

    Notes
    -----
    Inconsistent, malformed or oversized evidence raises RetentionError.
    Filesystem errors propagate. Neither a missing object nor a damaged
    receipt permits fallback to an unrelated capture.
    """
    validate_key(key)
    data = store.get("receipt", key)
    verify_object(data, key, RECEIPT_LIMIT)
    report_key, facts = _decode(data)
    raw = store.get("report", report_key)
    verify_object(raw, report_key, REPORT_LIMIT)
    return raw, facts
