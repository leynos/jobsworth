"""Decode strict evidence JSON and encode canonical decision bytes.

Reject duplicate keys and invalid Unicode before any schema or pointer checks.
Keep digest and occurrence calculations independent of file access.
"""

import hashlib
import json
import math
import typing as typ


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

    Notes
    -----
    Validation propagates EvidenceError for invalid evidence, UnicodeError
    for invalid encoding, ValueError for malformed data and RecursionError
    for excessive nesting.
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
