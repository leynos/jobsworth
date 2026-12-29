"""Validate the closed central index schema and its exact group declarations."""

import re
import tomllib
import typing as typ

from jobsworth import policy_values as fields
from jobsworth.authority_types import MAX_LEDGERS, AuthorityError, AuthoritySnapshot, canonical_path
from jobsworth.policy_composition import Guardrails


def _decode(content: bytes) -> dict[str, object]:
    """Decode an object as TOML while keeping parser excerpts private.

    Returns
    -------
    object
        The validated result described above.

    Raises
    ------
    AuthorityError
        Policy or object evidence violates the required contract.
    """
    try:
        return tomllib.loads(content.decode("utf-8"))
    except UnicodeDecodeError, tomllib.TOMLDecodeError:
        raise AuthorityError("invalid-toml") from None


def _index(
    data: dict[str, object],
) -> tuple[str, tuple[str, ...], tuple[tuple[str, tuple[str, ...]], ...]]:
    """Validate the exact design section five index and canonicalize groups.

    Returns
    -------
    object
        The validated result described above.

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
    object
        The validated result described above.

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
    object
        The validated result described above.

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


def _guardrails(value: object) -> Guardrails:
    """Validate explicitly configured central guardrails.

    Returns
    -------
    Guardrails
        Exact authority controls with no policy defaults.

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

    return Guardrails(
        allow_local_exceptions=typ.cast("bool", guardrails["allow_local_exceptions"]),
        max_exception_days=typ.cast("int", guardrails["max_exception_days"]),
        max_local_exception_days=typ.cast("int", guardrails["max_local_exception_days"]),
    )


def snapshot_guardrails(snapshot: AuthoritySnapshot) -> Guardrails:
    """Read exact guardrails from an acquired snapshot's original index bytes.

    For example, an authority that disables local exceptions produces
    ``Guardrails(allow_local_exceptions=False, ...)``. Snapshot acquisition
    establishes index provenance and full validation before this conversion.
    The index codec remains the sole owner of its TOML interpretation.

    Returns
    -------
    Guardrails
        Explicit permission and both literal lifetime limits.

    Raises
    ------
    AuthorityError
        If original index bytes or required guardrails are unavailable or invalid.
    """
    if not snapshot.documents:
        raise AuthorityError("snapshot-index-missing")
    data = _decode(snapshot.documents[0].content)
    try:
        return _guardrails(data.get("guardrails"))
    except fields.InvalidDocumentError:
        raise AuthorityError("invalid-index") from None
