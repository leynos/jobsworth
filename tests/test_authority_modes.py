"""Exercise trust modes against an independent in-memory Git authority."""

import dataclasses
import typing as typ

import pytest
from test_policy_cache import make_cache, make_central_authority_proof

from jobsworth.authority_modes import AuthorityRequest, select_authority
from jobsworth.policy_cache import GitProof, ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path


def _authority() -> Source:
    """Build an object graph containing an index and a central ledger.

    Returns
    -------
    Source
        The test authority with an index and ledger in one commit.
    """
    return Source(make_central_authority_proof())


@dataclasses.dataclass(slots=True)
class Source:
    """Expose raw objects with independently counted mutable ref lookups."""

    proof: GitProof
    resolutions: int = 0
    available: bool = True

    def resolve(self, ref: str) -> str:
        """Resolve a named ref or fail, regardless of cached availability.

        Returns
        -------
        str
            The immutable fixture commit.

        Raises
        ------
        ProofError
            The authority has been marked unavailable.
        """
        self.resolutions += 1
        if not self.available:
            raise ProofError("authority-unavailable")
        return self.proof.commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read exact membership-verified bytes from this fixture.

        Returns
        -------
        bytes
            The matching blob content.

        Raises
        ------
        ProofError
            The request differs from the selected immutable commit.
        """
        if commit != self.proof.commit:
            raise ProofError("fixture-commit-mismatch")
        return self.proof.read_blob(commit, path, limit)

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Supply raw bounded immutable object evidence.

        Returns
        -------
        tuple[str, bytes]
            The Git object type and content.

        Raises
        ------
        ProofError
            The object exceeds the requested limit.
        """
        kind, data = self.proof.objects[object_id]
        if len(data) > limit:
            raise ProofError("source-limit")
        return kind, data


def test_warm_cache_cannot_hide_live_outage(tmp_path: Path) -> None:
    """Live resolution must happen even after a complete cached success."""
    source = _authority()
    cache = make_cache(tmp_path)
    selected = select_authority(
        AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
        source,
        cache,
    )
    assert selected.snapshot is not None, (
        "Cache evidence must preserve the tested contract"
    )
    assert len(selected.snapshot.documents) == 2, (
        "Cache evidence must preserve the tested contract"
    )
    assert source.resolutions == 1, "Cache evidence must preserve the tested contract"
    source.available = False
    with pytest.raises(ProofError, match="authority-unavailable"):
        select_authority(
            AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
            source,
            cache,
        )
    pinned = select_authority(
        AuthorityRequest(
            "pinned",
            "github.com/example/policy",
            selected.snapshot.commit,
            "index.toml",
        ),
        source,
        cache,
    )
    assert pinned.snapshot == selected.snapshot, (
        "Cache evidence must preserve the tested contract"
    )
    assert pinned.revocation_unchecked, (
        "Cache evidence must preserve the tested contract"
    )


def test_local_only_never_touches_poisoned_ports(tmp_path: Path) -> None:
    """Explicit local mode performs no authority or cache access."""
    source = _authority()
    cache = make_cache(tmp_path)
    selected = select_authority(
        AuthorityRequest("local-only", "", "", ""), source, cache
    )
    assert selected.snapshot is None, "Cache evidence must preserve the tested contract"
    assert not selected.revocation_unchecked, (
        "Cache evidence must preserve the tested contract"
    )
    assert source.resolutions == 0, "Cache evidence must preserve the tested contract"
