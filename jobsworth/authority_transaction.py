"""Stage a complete central policy snapshot from one resolved commit.

jobsworth.authority.acquire_snapshot calls SnapshotTransaction with the
AuthorityObjects and AuthorityDocumentDecoder ports. The pure staging logic
checks byte budgets and decodes each ledger once. It publishes original bytes
in an AuthoritySnapshot only after all cross-ledger checks succeed.
"""

import dataclasses
import re
import typing as typ
from pathlib import PurePosixPath

from jobsworth.authority_types import (
    OBJECT_LIMIT,
    TOTAL_LIMIT,
    AuthorityDocumentDecoder,
    AuthorityError,
    AuthorityIndex,
    AuthorityObjects,
    AuthoritySnapshot,
    IndexContents,
    PolicyDocument,
    canonical_path,
)

if typ.TYPE_CHECKING:
    from jobsworth.policy import Ledger


def _ledger_records(
    data: Ledger, namespace: str, groups: frozenset[str], seen: set[str]
) -> None:
    """Validate cross-document record identities and declared group references.

    Raises
    ------
    AuthorityError
        A qualified grant is duplicated or names an unknown group.
    """
    _require_namespace(data, namespace)
    for exception in data.grants:
        qualified = namespace + ":" + exception.identifier
        if qualified in seen:
            raise AuthorityError("duplicate-qualified-id")
        seen.add(qualified)
        if not set(exception.scope.groups or ()).issubset(groups):
            raise AuthorityError("unknown-group")


def _require_namespace(data: Ledger, namespace: str) -> None:
    """Reject local authority and foreign namespaces before record admission.

    Raises
    ------
    AuthorityError
        A ledger cannot contribute grants to this central namespace.
    """
    if data.is_local or data.namespace != namespace:
        raise AuthorityError("ledger-namespace")


@dataclasses.dataclass(frozen=True, slots=True)
class SnapshotTransaction:
    """Collect immutable evidence using only object and decoder ports."""

    source: AuthorityObjects
    decoder: AuthorityDocumentDecoder

    def collect(
        self,
        ref: str,
        index_path: str,
        *,
        total_limit: int = TOTAL_LIMIT,
    ) -> AuthoritySnapshot:
        """Return a complete snapshot, e.g. for ``main`` and ``index.toml``.

        Enforce the ledger count, distinct paths, groups and guardrails
        before the first ledger read, regardless of the supplied decoder.

        Parameters
        ----------
        ref : str
            Branch name, explicit ref, HEAD or full commit identifier.
        index_path : str
            Canonical file name of the authority index.
        total_limit : int
            Aggregate byte ceiling including the index and all ledgers.

        Returns
        -------
        AuthoritySnapshot
            Complete immutable evidence for the resolved commit.

        Raises
        ------
        AuthorityError
            The first failed admission prevents publication.
        """
        commit = _resolve_request(self.source, ref, index_path, total_limit)
        position = 0
        try:
            index = self.source.read_blob(
                commit, index_path, min(OBJECT_LIMIT, total_limit)
            )
            remaining = total_limit - len(index)
            namespace, paths, groups = _admit_index(self.decoder.decode_index(index))
            documents = [PolicyDocument(index_path, index)]
            seen: set[str] = set()
            for position in range(1, len(paths) + 1):
                absolute_path = str(
                    PurePosixPath(index_path).parent / paths[position - 1]
                )
                _require_budget(absolute_path, index_path, remaining)
                content = self.source.read_blob(
                    commit, absolute_path, min(OBJECT_LIMIT, remaining)
                )
                remaining -= len(content)
                _ledger_records(
                    self.decoder.decode_ledger(content),
                    namespace,
                    frozenset(name for name, _ in groups),
                    seen,
                )
                documents.append(PolicyDocument(absolute_path, content))
            return AuthoritySnapshot(commit, tuple(documents), groups)
        except AuthorityError as error:
            error.document = position
            raise


def _admit_index(decoded: AuthorityIndex) -> IndexContents:
    """Recheck the domain invariants before reading any ledger.

    Returns
    -------
    IndexContents
        Immutable values independent of the decoder's instance.

    Raises
    ------
    AuthorityError
        For example, an injected decoder may skip initialization.
    """
    if type(decoded) is not AuthorityIndex:
        raise AuthorityError("invalid-index")
    try:
        return decoded.validated_contents()
    except AttributeError:
        raise AuthorityError("invalid-index") from None


def _resolve_request(
    source: AuthorityObjects, ref: str, index_path: str, total_limit: int
) -> str:
    """Return one full commit ID or reject invalid request bounds/identity.

    Returns
    -------
    str

    Raises
    ------
    AuthorityError
        Invalid request bounds or resolved identity.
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
    """Reject exhausted budgets and index self-references.

    Raises
    ------
    AuthorityError
        A ledger repeats the index or exceeds the remaining budget.
    """
    if path == index or remaining <= 0:
        raise AuthorityError("snapshot-limit-or-cycle")
