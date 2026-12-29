"""Acquire coherent policy snapshots through the AuthorityObjects port.

This public transaction resolves one commit and validates every document at
that commit using authority_index schemas. LocalGitAuthority supplies immutable
object reads through the port, keeping Git subprocesses outside this module.
"""

import re
import typing as typ
from pathlib import PurePosixPath

from jobsworth.authority_index import _decode, _index
from jobsworth.authority_types import (
    OBJECT_LIMIT,
    TOTAL_LIMIT,
    AuthorityError,
    AuthorityObjects,
    AuthoritySnapshot,
    PolicyDocument,
    canonical_path,
)
from jobsworth.policy import check_documents


def _ledger(
    content: bytes, namespace: str, groups: frozenset[str], seen: set[str]
) -> None:
    """Check shared ledger syntax and snapshot-wide namespace relationships.

    Raises
    ------
    AuthorityError
        Policy or object evidence violates the required contract.
    """
    data = _decode(content)
    if check_documents([content.decode("utf-8")]):
        raise AuthorityError("invalid-ledger")
    if (
        data.get("document_type") != "central-exceptions"
        or data.get("namespace") != namespace
    ):
        raise AuthorityError("ledger-namespace")
    _ledger_records(data, namespace, groups, seen)


def _ledger_records(
    data: dict[str, object], namespace: str, groups: frozenset[str], seen: set[str]
) -> None:
    """Validate cross-document record identities and declared group references.

    Raises
    ------
    AuthorityError
        A qualified grant is duplicated or names an unknown group.
    """
    # The shared codec established every record and selector type.
    for exception in typ.cast("list[dict[str, object]]", data["exceptions"]):
        qualified = namespace + ":" + typ.cast("str", exception["id"])
        if qualified in seen:
            raise AuthorityError("duplicate-qualified-id")
        seen.add(qualified)
        if not set(
            typ.cast("dict[str, list[str]]", exception["scope"]).get("groups", [])
        ).issubset(groups):
            raise AuthorityError("unknown-group")


def acquire_snapshot(
    source: AuthorityObjects,
    ref: str,
    index_path: str,
    *,
    total_limit: int = TOTAL_LIMIT,
) -> AuthoritySnapshot:
    """Acquire all policy bytes at one commit or raise without publication.

        ``acquire_snapshot(source, "main", "index.toml")`` validates the index and
        every referenced central ledger before producing a snapshot.


    Returns
    -------
    AuthoritySnapshot

    Raises
    ------
    AuthorityError
        Policy or object evidence violates the required contract.
    """
    commit = _resolve_request(source, ref, index_path, total_limit)
    position = 0
    try:
        index = source.read_blob(commit, index_path, min(OBJECT_LIMIT, total_limit))
        remaining = total_limit - len(index)
        namespace, paths, groups = _index(_decode(index))
        documents = [PolicyDocument(index_path, index)]
        seen: set[str] = set()
        for position in range(1, len(paths) + 1):
            absolute_path = str(PurePosixPath(index_path).parent / paths[position - 1])
            _require_budget(absolute_path, index_path, remaining)
            content = source.read_blob(
                commit, absolute_path, min(OBJECT_LIMIT, remaining)
            )
            remaining -= len(content)
            _ledger(content, namespace, frozenset(name for name, _ in groups), seen)
            documents.append(PolicyDocument(absolute_path, content))
        return AuthoritySnapshot(commit, tuple(documents), groups)
    except AuthorityError as error:
        error.document = position
        raise


def _resolve_request(
    source: AuthorityObjects, ref: str, index_path: str, total_limit: int
) -> str:
    """Validate a request and bind its reference to one immutable commit.

    Returns
    -------
    str
        The single resolved full commit identity.

    Raises
    ------
    AuthorityError
        The request or resolved identity violates the acquisition contract.
    """
    if not canonical_path(index_path) or type(total_limit) is not int:
        raise AuthorityError("invalid-acquisition")
    if not 0 < total_limit <= TOTAL_LIMIT:
        raise AuthorityError("invalid-acquisition")
    commit = source.resolve(ref)
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise AuthorityError("invalid-commit")
    return commit


def _require_budget(path: str, index: str, remaining: int) -> None:
    """Reject self-references and exhausted aggregate evidence budgets.

    Raises
    ------
    AuthorityError
        A ledger repeats the index or exceeds the remaining budget.
    """
    if path == index or remaining <= 0:
        raise AuthorityError("snapshot-limit-or-cycle")
