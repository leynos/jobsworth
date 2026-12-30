"""Validate private decision records and their original report coordinates.

Reject duplicate keys, invalid Unicode, non-finite numbers and open schemas.
Derive a stable occurrence ID from the report digest and pointer, then resolve
that pointer against the exact report bytes. Supply validated grant outcomes
from package_evaluation to explanation.explain_record for status projection.
"""

import dataclasses
import datetime as dt
import hashlib
import json
import math
import re
import typing as typ

from jobsworth import package_admission
from jobsworth import package_evaluation as evaluation


class EvidenceError(ValueError):
    """The supplied files cannot substantiate the requested explanation."""


def require(*, condition: bool) -> None:
    """Check a record invariant, for example a supported schema version.

    Raises
    ------
    EvidenceError
        If the invariant fails.
    """
    if not condition:
        raise EvidenceError


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate keys even if their values agree.

    Returns
    -------
    dict[str, object]
        For example, one pair becomes one member.
    """
    result = dict(pairs)
    require(condition=len(result) == len(pairs))
    return result


def _number(token: str) -> float:
    """Read finite numbers, rejecting overflow and nonstandard constants.

    Returns
    -------
    float
        For example, 1e1 becomes 10.0.
    """
    number = float(token)
    require(condition=math.isfinite(number))
    return number


def _unicode(value: object) -> None:
    """Reject isolated surrogates including those inside escaped keys."""
    match value:
        case str():
            value.encode("utf-8")
        case dict():
            _unicode(list(value.keys()))
            _unicode(list(value.values()))
        case list():
            for item in value:
                _unicode(item)


def decode_json(raw: bytes) -> object:
    """Read strict UTF-8 JSON without coercing duplicate names.

    Returns
    -------
    object
        For example, JSON null becomes None.
    """
    value = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_unique,
        parse_constant=_number,
        parse_float=_number,
    )
    _unicode(value)
    return value


def canonical(value: object) -> bytes:
    """Serialize a decision deterministically.

    Returns
    -------
    bytes
        For example, an empty array becomes two ASCII brackets.
    """
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("ascii")


def digest(raw: bytes) -> str:
    """Identify exact bytes, retaining whitespace differences.

    Returns
    -------
    str
        A lower-case SHA-256 identifier including its algorithm.
    """
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def occurrence_id(report_digest: str, pointer: str) -> str:
    """Identify an occurrence independently of its policy decision.

    Returns
    -------
    str
        For example, two pointers into the same report yield distinct IDs.
    """
    return digest(canonical([report_digest, pointer]))


def members(value: object) -> dict[str, object]:
    """Check the shape of an object from the JSON decoder.

    Returns
    -------
    dict[str, object]
        The original mapping, including empty objects.

    Raises
    ------
    EvidenceError
        If an array or scalar is supplied.
    """
    if not isinstance(value, dict):
        raise EvidenceError
    return typ.cast("dict[str, object]", value)


def _child(value: object, key: str) -> object:
    """Follow one token, distinguishing object keys from array indices.

    Returns
    -------
    object
        The designated child, including null.
    """
    if isinstance(value, list):
        require(condition=re.fullmatch(r"0|[1-9][0-9]*", key) is not None)
        require(condition=len(key) <= len(str(len(value))))
        index = int(key)
        require(condition=index < len(value))
        return value[index]
    mapping = members(value)
    require(condition=key in mapping)
    return mapping[key]


def verify_pointer(raw: bytes, pointer: str) -> None:
    """Resolve a non-root RFC 6901 location such as /items/0."""
    require(condition=package_admission.coordinates(None, pointer).has_pointer)
    value = decode_json(raw)
    for token in pointer[1:].split("/"):
        value = _child(value, token.replace("~1", "/").replace("~0", "~"))


_FIELDS = frozenset({
    "schema_version",
    "occurrence",
    "report_digest",
    "pointer",
    "evaluated_at",
    "evidence_gaps",
    "unmatched_withdrawals",
    "grants",
})
_GRANT = frozenset({
    "qualified_id",
    "owner",
    "expires_at",
    "removal_criteria",
    "reasons",
    "scope_reasons",
})


def _text(value: object) -> str:
    """Check a scalar before interpretation.

    Returns
    -------
    str
        Original nonblank text, for example a qualified grant ID.

    Raises
    ------
    EvidenceError
        On absent or blank text.
    """
    if not isinstance(value, str) or not value.strip():
        raise EvidenceError
    return value


def _array(value: object) -> list[object]:
    """Check a list before interpretation.

    Returns
    -------
    list[object]
        Original array, including an empty array.

    Raises
    ------
    EvidenceError
        On any other JSON shape.
    """
    if not isinstance(value, list):
        raise EvidenceError
    return typ.cast("list[object]", value)


def _strings(value: object) -> list[str]:
    """Admit lists of nonblank text.

    Returns
    -------
    list[str]
        Original order, for example the reasons for one rejection.
    """
    return [_text(item) for item in _array(value)]


def _matches(value: object) -> tuple[evaluation.GrantOutcome, ...]:
    """Check every record, including those after the first match.

    Returns
    -------
    tuple[evaluation.GrantOutcome, ...]
        One status per grant, for example a match and an expired rejection.
    """
    identifiers: list[str] = []
    matches: list[evaluation.GrantOutcome] = []
    for item in _array(value):
        entry = members(item)
        require(condition=entry.keys() == _GRANT)
        identifiers.append(_text(entry["qualified_id"]))
        _text(entry["owner"])
        _text(entry["removal_criteria"])
        expiry = dt.datetime.fromisoformat(_text(entry["expires_at"]))
        require(condition=expiry.tzinfo is not None)
        scope = _strings(entry["scope_reasons"])
        reasons = tuple(_strings(entry["reasons"]))
        require(condition=not scope or bool(reasons))
        matches.append(
            evaluation.GrantOutcome(reasons=reasons, scope_matched=not scope)
        )
    require(condition=identifiers == sorted(set(identifiers)))
    return tuple(matches)


@dataclasses.dataclass(frozen=True, slots=True)
class VerifiedRecord:
    """A closed sidecar and its validated inputs to the evaluator predicates."""

    fields: dict[str, object]
    outcomes: tuple[evaluation.GrantOutcome, ...]
    gaps: tuple[str, ...]


def verify_record(occurrence: str, sidecar: bytes, report: bytes) -> VerifiedRecord:
    """Admit one complete envelope before any status projection.

    Returns
    -------
    VerifiedRecord
        For example, an empty grant list alongside a missing source gap.
    """
    data = members(decode_json(sidecar))
    require(condition=data.keys() == _FIELDS)
    version = data["schema_version"]
    require(condition=type(version) is int and version == 1)
    pointer = _text(data["pointer"])
    expected = _text(data["report_digest"])
    require(
        condition=occurrence == data["occurrence"] == occurrence_id(expected, pointer)
    )
    require(condition=expected == digest(report))
    verify_pointer(report, pointer)
    instant = dt.datetime.fromisoformat(_text(data["evaluated_at"]))
    require(condition=instant.utcoffset() == dt.timedelta(0))
    _strings(data["unmatched_withdrawals"])
    return VerifiedRecord(
        fields=data,
        outcomes=_matches(data["grants"]),
        gaps=tuple(_strings(data["evidence_gaps"])),
    )
