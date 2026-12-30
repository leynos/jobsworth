"""Decode and validate central TOML index bytes into an AuthorityIndex.

The decoder in jobsworth.authority uses this module to validate fields with
policy_values. The MAX_LEDGERS limit and canonical_path check in authority_types
bound the ledger list and constrain each path. The authority_transaction module
consumes the validated namespace, group definitions and ledger paths.
"""

import re
import tomllib
import typing as typ

from jobsworth import policy_values as fields
from jobsworth.authority_types import (
    MAX_LEDGERS,
    AuthorityError,
    AuthorityIndex,
    canonical_path,
)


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
        namespace = fields.identifier(data["namespace"], "/namespace")
        controls = _guardrails(data["guardrails"])
        return AuthorityIndex(
            namespace,
            _files(data["exception_files"]),
            _groups(data["groups"]),
            *controls,
        )
    except fields.InvalidDocumentError:
        raise AuthorityError("invalid-index") from None


def _files(value: object) -> tuple[str, ...]:
    """Validate index ledger paths.

    Returns
    -------
    tuple[str, ...]

    Raises
    ------
    AuthorityError
    """
    files = fields.texts(value, "/exception_files")
    if len(files) > MAX_LEDGERS:
        raise AuthorityError("index-files")
    if any(not canonical_path(path) for path in files):
        raise AuthorityError("index-path")
    if len(set(files)) != len(files):
        raise AuthorityError("duplicate-path")
    return tuple(files)


def _groups(value: object) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Validate and normalize group declarations.

    Returns
    -------
    tuple[tuple[str, tuple[str, ...]], ...]

    Raises
    ------
    AuthorityError
    """
    if not isinstance(value, dict):
        raise AuthorityError("index-groups")
    return tuple(
        sorted(
            (fields.identifier(name, "/groups"), _members(members))
            for name, members in value.items()
        )
    )


def _members(value: object) -> tuple[str, ...]:
    """Normalize one exact repository group, for example a products group.

    Returns
    -------
    tuple[str, ...]
        Sorted exact repository identities.

    Raises
    ------
    AuthorityError
        A member identity is invalid or duplicated.
    """
    members = fields.texts(value, "/groups")
    for member in members:
        fields.repository(member, "/groups")
        if (
            re.fullmatch(
                r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*",
                member.split("/")[0],
            )
            is None
        ):
            raise AuthorityError("group-members")
        if member.endswith(".git"):
            raise AuthorityError("group-members")
    if len(set(members)) != len(members):
        raise AuthorityError("group-members")
    return tuple(sorted(members))


def _guardrails(value: object) -> tuple[bool, int, int]:
    """Validate explicitly configured central guardrails.

    Returns
    -------
    tuple[bool, int, int]
        Explicit permission and both required positive lifetime caps.

    Raises
    ------
    AuthorityError
    """
    guardrails = fields.table(
        value,
        {"allow_local_exceptions", "max_exception_days", "max_local_exception_days"},
        set(),
        "/guardrails",
    )
    if type(guardrails["allow_local_exceptions"]) is not bool:
        raise AuthorityError("guardrail-type")
    for field in ("max_exception_days", "max_local_exception_days"):
        lifetime = guardrails[field]
        if type(lifetime) is not int:
            raise AuthorityError("guardrail-lifetime")
        if lifetime <= 0:
            raise AuthorityError("guardrail-lifetime")
    return (
        guardrails["allow_local_exceptions"],
        typ.cast("int", guardrails["max_exception_days"]),
        typ.cast("int", guardrails["max_local_exception_days"]),
    )
