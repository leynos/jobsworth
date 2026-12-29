"""Acquire live, pinned or local-only snapshots with explicit freshness status.

authority.py validates; git_authority.py reads; policy_cache.py proves cache pins.
"""

import collections.abc as cabc
import dataclasses
import re
import typing as typ

from jobsworth.authority import acquire_snapshot
from jobsworth.authority_types import (
    AuthorityError,
    AuthorityObjects,
    AuthoritySnapshot,
    canonical_path,
)
from jobsworth.policy_cache import ProofError, git_membership


class SnapshotCache(typ.Protocol):
    """Store and retrieve independently verified Git membership witnesses."""

    def load(self, authority: str, commit: str, index: str) -> AuthorityObjects | None:
        """Load a complete proof or return absent, for example on a cold cache."""
        ...

    def store(self, authority: str, index: str, proof: AuthorityObjects) -> None:
        """Publish a complete generation, for example after live acquisition."""
        ...


@dataclasses.dataclass(frozen=True, slots=True)
class AuthoritySelection:
    """An explicit mode and provenance with a validated snapshot when applicable."""

    mode: str
    snapshot: AuthoritySnapshot | None
    revocation_unchecked: bool = False
    diagnostic: str | None = None
    document: int | None = None
    commit: str | None = None
    cache: str = "bypassed"

    @property
    def status(self) -> str:
        """The complete or incomplete status; refused live lookups are incomplete."""
        return "complete" if self.diagnostic is None else "incomplete"


@dataclasses.dataclass(frozen=True, slots=True)
class AuthorityRequest:
    """Explicit mode and exact authority identity, ref and index path."""

    mode: str
    authority: str
    ref: str
    index: str


type Collector = cabc.Callable[[AuthorityObjects, AuthoritySnapshot], AuthorityObjects]
type Admission = cabc.Callable[[AuthorityObjects, str, str], AuthoritySnapshot]


@dataclasses.dataclass(frozen=True, slots=True)
class MembershipServices:
    """Supply policy admission and membership evidence to the mode service."""

    admit: Admission = acquire_snapshot
    collect: Collector = git_membership


@dataclasses.dataclass(frozen=True, slots=True)
class PendingPublication:
    """A cold miss, never an authorization result."""

    request: AuthorityRequest
    commit: str
    proof: AuthorityObjects
    expected: AuthoritySnapshot
    binding: AuthorityRequest


def acquire_authority(
    request: AuthorityRequest,
    source: AuthorityObjects,
    cache: SnapshotCache,
    *,
    admit: Admission = acquire_snapshot,
) -> AuthoritySelection:
    """Query and publish a cold proof, e.g. for a newly resolved live ref.

    Returns
    -------
    AuthoritySelection
        A verified selection or an incomplete result without central grants.
    """
    result = query_authority(request, source, cache, services=MembershipServices(admit))
    if isinstance(result, PendingPublication):
        return publish_proof(result, cache, admit=admit)
    return result


def _failure(
    mode: str, commit: str | None, error: Exception, outcome: str
) -> AuthoritySelection:
    """Keep provenance and a static failure label, e.g. cache-load-failed.

    Returns
    -------
    AuthoritySelection
        No usable snapshot.
    """
    diagnostic = {
        "publication-failed": "cache-publish-failed",
        "rejected": "cache-load-failed",
    }.get(outcome, "source-filesystem-error")
    return AuthoritySelection(
        mode,
        None,
        mode == "pinned" and commit is not None,
        diagnostic if isinstance(error, OSError) else str(error),
        getattr(error, "document", None),
        commit,
        outcome,
    )


def publish_proof(
    pending: PendingPublication,
    cache: SnapshotCache,
    *,
    admit: Admission = acquire_snapshot,
) -> AuthoritySelection:
    """Replay the pending proof before writing, without resolving a live ref again.

    Returns
    -------
    AuthoritySelection
        For example, a failed store returns no snapshot.
    """
    request = pending.request
    commit = pending.commit
    try:
        _validate_central_request(request.mode, request.authority, request.index)
        if request.mode == "pinned":
            _require_exact_commit(request.ref, commit)
        snapshot = admit(pending.proof, commit, request.index)
        _check_replay(pending, snapshot)
        cache.store(request.authority, request.index, pending.proof)
    except (ProofError, AuthorityError, OSError) as error:
        return _failure(request.mode, commit, error, "publication-failed")
    return AuthoritySelection(
        request.mode,
        snapshot,
        request.mode == "pinned",
        commit=commit,
        cache="published",
    )


def _check_replay(pending: PendingPublication, snapshot: AuthoritySnapshot) -> None:
    """Check policy and authority before exposing any cache mutation.

    Raises
    ------
    ProofError
        A ledger, authority or commit changed, for example.
    """
    if pending.request != pending.binding:
        raise ProofError("publication-request-mismatch")
    if snapshot != pending.expected:
        raise ProofError("proof-snapshot-mismatch")


def query_authority(
    request: AuthorityRequest,
    source: AuthorityObjects,
    cache: SnapshotCache,
    *,
    services: MembershipServices | None = None,
) -> AuthoritySelection | PendingPublication:
    """Read without publishing, e.g. return pending evidence on a cache miss.

    Returns
    -------
    AuthoritySelection | PendingPublication
        A final selection or a separate publication obligation.
    """
    mode = request.mode
    if mode == "local-only":
        diagnostic = (
            "local-only-fields"
            if any((request.authority, request.ref, request.index))
            else None
        )
        return AuthoritySelection(mode, None, diagnostic=diagnostic)
    try:
        _validate_central_request(mode, request.authority, request.index)
        commit = source.resolve(request.ref) if mode == "live" else request.ref
    except (ProofError, AuthorityError, OSError) as error:
        return _failure(mode, None, error, "bypassed")
    if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit) is None:
        return AuthoritySelection(mode, None, diagnostic="full-commit-required")
    return _read_selected(
        request, commit, _Membership(source, services or MembershipServices()), cache
    )


@dataclasses.dataclass(frozen=True, slots=True)
class _Membership:
    """Bridge the selected Git source to policy document admission."""

    source: AuthorityObjects
    services: MembershipServices

    def collect(self, request: AuthorityRequest, commit: str) -> PendingPublication:
        """Collect a cold proof, e.g. after a pinned cache miss.

        Returns
        -------
        PendingPublication
            Evidence awaiting replay and publication.
        """
        snapshot = self.services.admit(
            _Resolved(self.source, commit), commit, request.index
        )
        proof = self.services.collect(self.source, snapshot)
        return PendingPublication(request, commit, proof, snapshot, request)


def _read_selected(
    request: AuthorityRequest,
    commit: str,
    membership: _Membership,
    cache: SnapshotCache,
) -> AuthoritySelection | PendingPublication:
    """Check membership at a fixed commit, e.g. a pinned snapshot.

    Returns
    -------
    AuthoritySelection | PendingPublication
        Cached admission, a structured failure or pending proof.
    """
    try:
        proof = cache.load(request.authority, commit, request.index)
        if proof is not None:
            snapshot = membership.services.admit(proof, commit, request.index)
            return AuthoritySelection(
                request.mode,
                snapshot,
                request.mode == "pinned",
                commit=commit,
                cache="hit",
            )
    except (ProofError, AuthorityError, OSError) as error:
        return _failure(request.mode, commit, error, "rejected")
    try:
        return membership.collect(request, commit)
    except (ProofError, AuthorityError, OSError) as error:
        return _failure(request.mode, commit, error, "miss")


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
