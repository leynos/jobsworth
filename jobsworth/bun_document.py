"""Decode the supported Bun JSON subset without executing package scripts.

The profile adapter calls decode for both manifest and lock bytes.
The bun_records adapter shares mapping and string validation with the
profile so malformed declarations always raise InvalidBunError.
"""

import json
import re
import typing as typ

MAX_BYTES = 8 * 1024 * 1024
_MAX_VALUES = 200_000
_MAX_DEPTH = 48
_TOKENS = re.compile(r'"(?:[^"\\]++|\\.)*"|,(?=[ \r\n\t]*[}\]])')
type Document = dict[str, object]


class InvalidBunError(ValueError):
    """Report a stable admission failure without echoing input."""


def require(condition: object, reason: str) -> None:
    """Reject failed checks, e.g. an unsupported lock generation.

    Raises
    ------
    InvalidBunError
        When the condition is false.
    """
    if not condition:
        raise InvalidBunError(reason)


def _unique(items: list[tuple[str, object]]) -> Document:
    """Reject duplicate keys even if both values are identical.

    Returns
    -------
    Document
    """
    result = dict(items)
    require(len(items) == len(result), "duplicate")
    return result


def mapping(value: object) -> Document:
    """Require a JSON object, e.g. a manifest.

    Returns
    -------
    Document
    """
    require(isinstance(value, dict), "object")
    return typ.cast("Document", value)


def strings(value: object) -> dict[str, str]:
    """Require non-empty string pairs, e.g. dependency declarations.

    Returns
    -------
    dict[str, str]
    """
    result = mapping(value)
    require(
        all(k.strip() and isinstance(v, str) and v.strip() for k, v in result.items()),
        "declaration",
    )
    return typ.cast("dict[str,str]", result)


def optional_peers(document: Document, reason: str) -> set[str]:
    """Decode distinct optional peer names from root or package metadata.

    Returns
    -------
    set[str]
    """
    raw = document.get("optionalPeers", [])
    require(
        isinstance(raw, list) and all(isinstance(name, str) for name in raw), reason
    )
    names = typ.cast("list[str]", raw)
    unique = set(names)
    require(len(names) == len(unique), reason)
    return unique


def _bounded(value: object, depth: int = 0) -> int:
    """Count nested values, including each array or object itself.

    Returns
    -------
    int
    """
    require(depth <= _MAX_DEPTH, "limit")
    match value:
        case dict():
            return 1 + sum(_bounded(item, depth + 1) for item in value.values())
        case list():
            return 1 + sum(_bounded(item, depth + 1) for item in value)
    require(not isinstance(value, float), "number")
    return 1


def _normalize(text: str) -> str:
    """Allow trailing commas after values, keeping quoted commas intact.

    Returns
    -------
    str
    """

    def replace(token: re.Match[str]) -> str:
        """Keep strings and remove a single final delimiter.

        Returns
        -------
        str
        """
        if token[0] != ",":
            return token[0]
        index = token.start() - 1
        while index >= 0 and text[index] in " \n\t\r":
            index -= 1
        require(index >= 0 and text[index] not in "[{,", "json")
        return ""

    return _TOKENS.sub(replace, text)


def decode(raw: bytes, *, lock: bool = False) -> Document:
    """Decode a manifest or trailing-comma Bun document.

    Returns
    -------
    Document

    Raises
    ------
    InvalidBunError
        For invalid UTF-8, malformed JSON or excessive nesting.
    """
    require(len(raw) <= MAX_BYTES, "limit")
    try:
        text = raw.decode()
        value = json.loads(
            _normalize(text) if lock else text, object_pairs_hook=_unique
        )
    except InvalidBunError:
        raise
    except (ValueError, RecursionError) as error:
        raise InvalidBunError("json") from error
    require(_bounded(value) <= _MAX_VALUES, "limit")
    return mapping(value)
