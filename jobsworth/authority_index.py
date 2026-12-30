"""Decode and validate central TOML index bytes into an AuthorityIndex.

The decoder in jobsworth.authority uses this module to validate fields with
policy_values. The MAX_LEDGERS limit and canonical_path check in authority_types
bound the ledger list and constrain each path. The authority_transaction module
consumes the validated namespace, group definitions and ledger paths.
"""

import tomllib
import typing as typ

from jobsworth import policy_values as fields
from jobsworth.authority_types import AuthorityError, AuthorityIndex


def _decode(content: bytes) -> dict[str, object]:
    """Decode TOML without exposing parser excerpts.

    Returns
    -------
    dict[str, object]

    Raises
    ------
    AuthorityError
    """
    try:
        return tomllib.loads(content.decode("utf-8"))
    except ValueError, RecursionError:
        raise AuthorityError("invalid-toml") from None


def decode_index(content: bytes) -> AuthorityIndex:
    """Validate the exact design section five index and canonicalize groups.

    Parameters
    ----------
    content : bytes
        Original bytes of the selected index at the resolved commit.

    Returns
    -------
    AuthorityIndex
        Immutable index after structural admission.

    Raises
    ------
    AuthorityError
        The index cannot be decoded or violates its document schema.
    """
    data = _decode(content)
    try:
        fields.table(
            data,
            {"schema_version", "namespace", "exception_files", "groups", "guardrails"},
            set(),
            "/",
        )
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise AuthorityError("index-version")
        namespace = typ.cast("str", data["namespace"])
        controls = _guardrails(data["guardrails"])
        return AuthorityIndex(
            namespace,
            _array(data["exception_files"]),
            _groups(data["groups"]),
            *controls,
        )
    except fields.InvalidDocumentError:
        raise AuthorityError("invalid-index") from None


def _array(value: object) -> tuple[str, ...]:
    """Freeze a TOML string array for domain admission.

    Returns
    -------
    tuple[str, ...]
        Original strings in declaration order.

    Raises
    ------
    AuthorityError
        For example, a table cannot supply a sequence of ledger paths.
    """
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise AuthorityError("invalid-index")
    return tuple(typ.cast("list[str]", value))


def _groups(value: object) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Translate group declarations to immutable pairs.

    Returns
    -------
    tuple[tuple[str, tuple[str, ...]], ...]

    Raises
    ------
    AuthorityError
    """
    if not isinstance(value, dict):
        raise AuthorityError("index-groups")
    entries = typ.cast("dict[str, object]", value)
    return tuple((name, _array(members)) for name, members in entries.items())


def _guardrails(value: object) -> tuple[bool, int, int]:
    """Require the three guardrail keys before domain admission.

    Returns
    -------
    tuple[bool, int, int]
        Values in constructor order for validation by AuthorityIndex.

    Notes
    -----
    Invalid table shapes propagate InvalidDocumentError to decode_index.
    """
    guardrails = fields.table(
        value,
        {"allow_local_exceptions", "max_exception_days", "max_local_exception_days"},
        set(),
        "/guardrails",
    )
    return (
        typ.cast("bool", guardrails["allow_local_exceptions"]),
        typ.cast("int", guardrails["max_exception_days"]),
        typ.cast("int", guardrails["max_local_exception_days"]),
    )
