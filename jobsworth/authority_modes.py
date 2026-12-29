"""Coordinate explicit policy authority modes through domain-owned ports.

For example, ``select_authority(AuthorityRequest('local-only', '', '', ''),
source, cache)`` returns explicit local provenance without consulting either
authority or cache.
"""

import dataclasses
import re
import typing as typ

from jobsworth.authority import acquire_snapshot
from jobsworth.authority_types import (
    AuthorityObjects,
    AuthoritySnapshot,
    canonical_path,
)
from jobsworth.policy_cache import GitProof, ProofError, ProofObjects, collect_proof


class AuthoritySource(AuthorityObjects, ProofObjects, typ.Protocol):
    """Supply policy blobs and raw membership objects."""


class SnapshotCache(typ.Protocol):
    """Store and retrieve independently verified Git membership witnesses."""

    def load(self, authority: str, commit: str, index: str) -> GitProof | None:
        """Load a complete proof or return absent, for example on a cold cache."""
        ...

    def store(self, authority: str, index: str, proof: GitProof) -> None:
        """Publish a complete generation, for example after live acquisition."""
        ...


@dataclasses.dataclass(frozen=True, slots=True)
class AuthoritySelection:
    """An explicit mode and provenance with a validated snapshot when applicable."""

    mode: str
    snapshot: AuthoritySnapshot | None
    revocation_unchecked: bool


@dataclasses.dataclass(frozen=True, slots=True)
class AuthorityRequest:
    """Explicit mode and exact authority identity, ref and index path."""

    mode: str
    authority: str
    ref: str
    index: str


def select_authority(
    request: AuthorityRequest,
    source: AuthoritySource,
    cache: SnapshotCache,
) -> AuthoritySelection:
    """Select policy with no automatic mode change or stale live fallback.

    ``select_authority(AuthorityRequest('pinned', authority, full_commit,
    index), source, cache)`` uses only that pin. Live mode resolves the
    supplied local authority store before cache access. Cold acquisitions
    publish a complete independently replayed Git proof.

    Returns
    -------
    AuthoritySelection
        The selected mode and validated policy snapshot.

    Raises
    ------
    ProofError
        The request is invalid or its selected authority evidence is incomplete.
    """
    mode, authority, ref, index = (
        request.mode,
        request.authority,
        request.ref,
        request.index,
    )
    if mode == "local-only":
        _require_local_only_fields(authority, ref, index)
        return AuthoritySelection(mode, None, revocation_unchecked=False)
    _validate_central_request(mode, authority, index)
    commit = source.resolve(ref) if mode == "live" else ref
    if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit) is None:
        raise ProofError("full-commit-required")
    snapshot = _verified_snapshot(request, commit, source, cache)
    return AuthoritySelection(mode, snapshot, revocation_unchecked=mode == "pinned")


def _verified_snapshot(
    request: AuthorityRequest,
    commit: str,
    source: AuthoritySource,
    cache: SnapshotCache,
) -> AuthoritySnapshot:
    """Replay cached membership or validate and publish one cold acquisition.

    Returns
    -------
    AuthoritySnapshot
        The complete snapshot bound to the selected commit and request.

    Raises
    ------
    ProofError
        Collected membership disagrees with acquired policy bytes.
    """
    proof = cache.load(request.authority, commit, request.index)
    if proof is not None:
        snapshot = acquire_snapshot(proof, commit, request.index)
    else:
        snapshot = acquire_snapshot(_Resolved(source, commit), commit, request.index)
        proof = collect_proof(
            source, commit, tuple(document.path for document in snapshot.documents)
        )
        if acquire_snapshot(proof, commit, request.index) != snapshot:
            raise ProofError("proof-snapshot-mismatch")
        cache.store(request.authority, request.index, proof)
    return snapshot


@dataclasses.dataclass(frozen=True, slots=True)
class _Resolved:
    """Keep acquisition pinned after one live resolution."""

    source: AuthorityObjects
    commit: str

    def resolve(self, ref: str) -> str:
        """Return the already resolved full commit for an exact request.

        Returns
        -------
        str
            The resolved full commit identifier.

        """
        _require_exact_commit(ref, self.commit)
        return self.commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Delegate an immutable blob request to the selected source port.

        Returns
        -------
        bytes
            The raw policy document content.

        """
        _require_exact_commit(commit, self.commit)
        return self.source.read_blob(commit, path, limit)


def _is_repository_identity(value: str) -> bool:
    """Check a canonical host, owner and repository identity.

    Returns
    -------
    bool
        Whether the value is a canonical identity.
    """
    return re.fullmatch(
        r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])*)*/"
        r"[A-Za-z0-9_-]+/[A-Za-z0-9_][A-Za-z0-9_.-]*",
        value,
    ) is not None and not value.endswith(".git")


def _require_local_only_fields(authority: str, ref: str, index: str) -> None:
    """Require local-only mode to carry no central authority selectors.

    Raises
    ------
    ProofError
        A central authority, ref or index was supplied.
    """
    has_selectors = bool(authority) or bool(ref) or bool(index)
    if has_selectors:
        raise ProofError("local-only-fields")


def _validate_central_request(mode: str, authority: str, index: str) -> None:
    """Check mode, repository identity and index path before cache access.

    Raises
    ------
    ProofError
        A mode or authority selector is invalid.
    """
    has_supported_mode = mode in {"live", "pinned"}
    has_valid_identity = _is_repository_identity(authority)
    has_valid_index = canonical_path(index)
    has_valid_request = has_valid_identity and has_valid_index
    if not has_supported_mode or not has_valid_request:
        raise ProofError("invalid-authority-mode")


def _require_exact_commit(requested: str, resolved: str) -> None:
    """Require every object read to use the one resolved commit.

    Raises
    ------
    ProofError
        The requested object belongs to a different commit.
    """
    if requested != resolved:
        raise ProofError("resolved-commit-mismatch")
