"""Decode Cargo JSON before the graph binder validates the format 1 schema.

Keep wire errors such as duplicate keys distinct from absent graph facts.
"""

import json
import typing as typ


def _reject_constant(token: str) -> typ.Never:
    """Reject non-JSON numbers such as NaN even in ignored fields.

    Raises
    ------
    ValueError
        If the decoder sees a non-standard number.
    """
    raise ValueError(token)


def _record(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject repeated keys, for example two resolve objects.

    Returns
    -------
    dict[str, object]
        The object with unique keys.

    Raises
    ------
    ValueError
        If a key occurs more than once.
    """
    result = dict(pairs)
    if len(result) != len(pairs):
        msg = "duplicate key"
        raise ValueError(msg)
    return result


def decode_metadata(raw: bytes) -> object:
    """Decode UTF-8 bytes, rejecting ambiguous JSON. The caller limits input size.

    Returns
    -------
    object
        The decoded value. For example, an empty array remains a list.

    Notes
    -----
    Invalid encoding, nesting and syntax errors propagate to the binder.
    """
    return json.loads(
        raw.decode("utf-8"), object_pairs_hook=_record, parse_constant=_reject_constant
    )
