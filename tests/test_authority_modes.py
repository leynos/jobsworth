"""Exercise trust modes against an independent in-memory Git authority."""

import dataclasses
import typing as typ

import pytest
from hypothesis import given
from hypothesis import strategies as st
from test_policy_cache import make_cache, make_central_authority_proof

from jobsworth.authority_modes import AuthorityRequest, acquire_authority
from jobsworth.authority_types import AuthorityError
from jobsworth.policy_cache import GitProof, ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path


@dataclasses.dataclass(slots=True)
class Source:
    """Expose raw objects with independently counted mutable ref lookups."""

    proof: GitProof = dataclasses.field(default_factory=make_central_authority_proof)
    resolutions: int = 0
    available: bool = True
    reads: int = 0

    def resolve(self, ref: str) -> str:
        """Resolve independently of cache; unavailable authority raises ProofError.

        Returns
        -------
        str

        Raises
        ------
        ProofError
        """
        self.resolutions += 1
        if not self.available:
            raise ProofError("authority-unavailable")
        return self.proof.commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read verified bytes or raise ProofError on unavailable or wrong sources.

        Returns
        -------
        bytes

        Raises
        ------
        ProofError
        """
        self.reads += 1
        if not self.available:
            raise ProofError("authority-unavailable")
        if commit != self.proof.commit:
            raise ProofError("fixture-commit-mismatch")
        return self.proof.read_blob(commit, path, limit)

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Return raw objects; unavailable or excessive reads raise ProofError.

        Returns
        -------
        tuple[str, bytes]

        Raises
        ------
        ProofError
        """
        self.reads += 1
        if not self.available:
            raise ProofError("authority-unavailable")
        kind, data = self.proof.objects[object_id]
        if len(data) > limit:
            raise ProofError("source-limit")
        return kind, data


def test_warm_cache_cannot_hide_live_outage(tmp_path: Path) -> None:
    """Live resolution must happen even after a complete cached success."""
    source = Source()
    cache = make_cache(tmp_path)
    result = acquire_authority(
        AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
        source,
        cache,
    )
    assert result.snapshot is not None, "Live snapshot required"
    assert result.revocation_unchecked is False, "Live checks current revocation"
    assert len(result.snapshot.documents) == 2, "Retain index and ledger"
    assert source.resolutions == 1, "Resolve the live ref exactly once"
    source.available = False
    refused = acquire_authority(
        AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
        source,
        cache,
    )
    assert (refused.status, refused.diagnostic) == (
        "incomplete",
        "authority-unavailable",
    ), "Refuse outage"
    assert refused.snapshot is None, "Outage cannot expose central grants"
    pinned = acquire_authority(
        AuthorityRequest(
            "pinned",
            "github.com/example/policy",
            result.snapshot.commit,
            "index.toml",
        ),
        source,
        cache,
    )
    assert pinned.snapshot == result.snapshot, "Pin must retain original bytes"
    assert pinned.revocation_unchecked, "Record unchecked revocation"


def test_local_only_never_touches_poisoned_ports() -> None:
    """Explicit local mode performs no authority or cache access."""
    source = Source(available=False)
    cache = TracedCache("invalid", source.proof)
    result = acquire_authority(
        AuthorityRequest("local-only", "", "", ""), source, cache
    )
    assert result.snapshot is None, "Local-only must omit central policy"
    assert not result.revocation_unchecked, "Local-only has no delayed revocation"
    assert (source.resolutions, source.reads) == (0, 0), "Never access source"
    assert (cache.loads, cache.stores) == (0, 0), "Never access cache"


@dataclasses.dataclass(slots=True)
class TracedCache:
    """Model cache outcomes independently while counting coordinator effects."""

    state: str
    proof: GitProof
    loads: int = 0
    stores: int = 0

    def load(self, authority: str, commit: str, index: str) -> GitProof | None:
        """Return a warm proof or cold miss; invalid entries raise ProofError.

        Returns
        -------
        GitProof | None

        Raises
        ------
        ProofError
        """
        self.loads += 1
        if self.state == "invalid":
            raise ProofError("fixture-cache-invalid")
        return self.proof if self.state == "warm" else None

    def store(self, authority: str, index: str, proof: GitProof) -> None:
        """Record publication, e.g. a cold success publishes one generation."""
        self.stores += 1
        assert proof == self.proof, "Publish the exact result proof"


# The table concerns outcomes, independent of production condition order.
_UNAVAILABLE, _INVALID = "authority-unavailable", "fixture-cache-invalid"
_MODE_OUTCOMES = {
    "local-only": ("success",) * 6,
    "invalid": ("invalid-authority-mode",) * 6,
    "live": (_UNAVAILABLE,) * 3 + ("success", "success", _INVALID),
    "pinned": (_UNAVAILABLE, "success", _INVALID, "success", "success", _INVALID),
}


@given(
    mode=st.sampled_from(("live", "pinned", "local-only", "invalid")),
    available=st.booleans(),
    state=st.sampled_from(("cold", "warm", "invalid")),
)
def test_mode_partitions_follow_independent_oracle(
    *, mode: str, available: bool, state: str
) -> None:
    """Every trust partition preserves explicit mode and port boundaries."""
    source = Source(available=available)
    cache = TracedCache(state, source.proof)
    ref = "main" if mode == "live" else source.proof.commit
    request = AuthorityRequest(mode, "github.com/example/policy", ref, "index.toml")
    if mode == "local-only":
        request = AuthorityRequest(mode, "", "", "")
    partition = int(available) * 3 + ("cold", "warm", "invalid").index(state)
    expected = _MODE_OUTCOMES[mode][partition]
    if expected == "success":
        result = acquire_authority(request, source, cache)
        assert result.mode == mode, "Never change the requested mode"
        assert result.revocation_unchecked == (mode == "pinned"), "Exact provenance"
        assert (result.snapshot is None) == (mode == "local-only"), "Central presence"
    else:
        result = acquire_authority(request, source, cache)
        assert (result.status, result.diagnostic) == ("incomplete", expected), "Outcome"
        assert result.snapshot is None, "Refused inputs expose no central grants"
    expected_loads = int(mode == "pinned" or (mode == "live" and available))
    assert source.resolutions == int(mode == "live"), "Live always resolves once"
    assert cache.loads == expected_loads, "Only eligible modes consult cache"
    cold_success = expected == "success" and bool(expected_loads) and state == "cold"
    assert cache.stores == int(cold_success), "Only cold success publishes"
    failed_pin_read = expected == "authority-unavailable" and mode == "pinned"
    assert bool(source.reads) == (cold_success or failed_pin_read), (
        "Exact read eligibility"
    )


@pytest.mark.parametrize(
    "error",
    [
        OSError("sensitive path"),
        AuthorityError("invalid-index"),
        RuntimeError("bug"),
        KeyboardInterrupt(),
    ],
)
def test_expected_failures_are_structured_without_masking_interruptions(
    monkeypatch: pytest.MonkeyPatch, error: BaseException
) -> None:
    """Only expected environmental failures become incomplete selections."""
    source = Source()
    cache = TracedCache("warm", source.proof)

    def fail_load(*_args: object) -> typ.Never:
        """Inject the result boundary failure without changing orchestration."""
        raise error

    monkeypatch.setattr(TracedCache, "load", fail_load)
    request = AuthorityRequest(
        "pinned", "github.com/example/policy", source.proof.commit, "index.toml"
    )
    if isinstance(error, (OSError, AuthorityError)):
        if isinstance(error, AuthorityError):
            error.document = 1
        result = acquire_authority(request, source, cache)
        assert (result.status, result.diagnostic) == (
            "incomplete",
            "authority-filesystem-error"
            if isinstance(error, OSError)
            else "invalid-index",
        ), "Failure diagnostic"
        assert result.commit == source.proof.commit, "Retain known provenance"
        assert result.snapshot is None, "No grants survive failure"
        ordinal = 1 if isinstance(error, AuthorityError) else None
        assert result.document == ordinal, "Document ordinal"
    else:
        with pytest.raises(type(error)):
            acquire_authority(request, source, cache)
