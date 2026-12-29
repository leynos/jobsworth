"""Validate the closed central index schema and exact group declarations.

The authority transaction calls _decode and _index to reject incoherent policy
before publication. Shared authority_types limits, AuthorityError and
canonical_path keep this validation aligned with object acquisition.
"""

import re
import tomllib

from jobsworth import policy_values as fields
from jobsworth.authority_types import MAX_LEDGERS, AuthorityError, canonical_path


def _decode(content: bytes) -> dict[str, object]:
    """Decode an object as TOML while keeping parser excerpts private.

    Returns
    -------
    dict[str, object]

    Raises
    ------
    AuthorityError
        Policy or object evidence violates the required contract.
    """
    try:
        return tomllib.loads(content.decode("utf-8"))
    except ValueError, RecursionError:
        raise AuthorityError("invalid-toml") from None


def _index(
    data: dict[str, object],
) -> tuple[str, tuple[str, ...], tuple[tuple[str, tuple[str, ...]], ...]]:
    """Validate the exact design section five index and canonicalize groups.

    Returns
    -------
    tuple[str, tuple[str, ...], tuple[tuple[str, tuple[str, ...]], ...]]

    Raises
    ------
    AuthorityError
        Policy or object evidence violates the required contract.
    """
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
        _guardrails(data["guardrails"])
        return namespace, _files(data["exception_files"]), _groups(data["groups"])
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
        Policy or object evidence violates the required contract.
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
        Policy or object evidence violates the required contract.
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


def _guardrails(value: object) -> None:
    """Validate explicitly configured central guardrails.

    Raises
    ------
    AuthorityError
        Policy or object evidence violates the required contract.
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
