"""Resolve report locations using the admitted package pointer grammar.

The codec checks the entire report before any tokens are followed. Array
positions and object keys obey distinct rules.
"""

import re

from jobsworth import package_admission
from jobsworth.explanation_json import decode_json, members, require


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


def verify_pointer(raw: bytes, pointer: str) -> object:
    """Resolve a non-root RFC 6901 location such as /items/0.

    Returns
    -------
    object
        The resolved child, including a JSON null.

    Notes
    -----
    Validation propagates EvidenceError for invalid evidence, UnicodeError
    for invalid encoding, ValueError for malformed data and RecursionError
    for excessive nesting.
    """
    require(condition=package_admission.coordinates(None, pointer).has_pointer)
    value = decode_json(raw)
    for token in pointer[1:].split("/"):
        value = _child(value, token.replace("~1", "/").replace("~0", "~"))
    return value
