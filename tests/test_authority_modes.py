"""Exercise trust modes against an independent in-memory Git authority."""

import dataclasses
import typing as typ

import pytest
from hypothesis import given
from hypothesis import strategies as st
from test_policy_cache import make_cache, make_central_authority_proof

from jobsworth.authority import acquire_snapshot
from jobsworth.authority_modes import (
    AuthorityRequest,
    PendingPublication,
    acquire_authority,
    publish_proof,
    query_authority,
)
from jobsworth.authority_types import AuthorityError, AuthorityObjects
from jobsworth.cache_files import EnvelopeStorage, VerifiedCache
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

    def store(self, authority: str, index: str, proof: AuthorityObjects) -> None:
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
    cold_success = (expected, expected_loads, state) == ("success", 1, "cold")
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
            "cache-load-failed" if isinstance(error, OSError) else "invalid-index",
        ), "Failure diagnostic"
        assert result.commit == source.proof.commit, "Retain known provenance"
        assert result.snapshot is None, "No grants survive failure"
        ordinal = 1 if isinstance(error, AuthorityError) else None
        assert result.document == ordinal, "Document ordinal"
    else:
        with pytest.raises(type(error)):
            acquire_authority(request, source, cache)


def _cold_read() -> tuple[Source, TracedCache, PendingPublication]:
    """Collect a live request for publication tests.

    Returns
    -------
    tuple[Source, TracedCache, PendingPublication]
    """
    source = Source()
    cache = TracedCache("cold", source.proof)
    request = AuthorityRequest(
        "live", "github.com/example/policy", "main", "index.toml"
    )
    pending = query_authority(request, source, cache)
    assert isinstance(pending, PendingPublication), "Cold acquisition must be pending"
    return source, cache, pending


def test_query_and_publish_are_separate() -> None:
    """A cold read cannot write, and publication retains the original resolution."""
    source, cache, pending = _cold_read()
    request = pending.request
    assert cache.stores == 0, "A query never publishes"
    source.available = False
    result = publish_proof(pending, cache)
    assert (cache.stores, source.resolutions) == (1, 1), (
        "Single publication and resolution"
    )
    assert result.cache == "published", "Published outcome"
    assert result.snapshot, "Verified publication"
    altered = dataclasses.replace(pending, commit="1" * 40)
    refused = publish_proof(altered, cache)
    assert (refused.snapshot, cache.stores) == (None, 1), "Reject switched commits"
    cache.state = "warm"
    source.available = True
    hit = query_authority(request, source, cache)
    assert not isinstance(hit, PendingPublication), "Hit requires no publication"
    assert (hit.cache, cache.stores) == ("hit", 1), "No repeated writes"


@pytest.mark.parametrize(
    ("site", "code"),
    [
        ("resolve", "source-filesystem-error"),
        ("read_blob", "source-filesystem-error"),
        ("store", "cache-publish-failed"),
        ("load", "cache-load-failed"),
    ],
)
def test_failure_boundaries(
    monkeypatch: pytest.MonkeyPatch, site: str, code: str
) -> None:
    """Errors retain a bounded label and never disclose paths."""

    def fail(*_args: object) -> typ.Never:
        """Simulate a private error at a single boundary.

        Raises
        ------
        OSError
        """
        raise OSError("private-path")

    source = Source()
    cache = TracedCache("cold", source.proof)
    monkeypatch.setattr(
        TracedCache if site in {"store", "load"} else Source, site, fail
    )
    request = AuthorityRequest(
        "live", "github.com/example/policy", "main", "index.toml"
    )
    result = acquire_authority(request, source, cache)
    assert (result.diagnostic, result.snapshot) == (code, None), "Refuse failed access"
    assert "private-path" not in repr(result), "Never expose filesystem details"


def test_publication_refuses_authority_substitution() -> None:
    """An independently valid authority cannot adopt another pending proof."""
    source = Source()
    cache = TracedCache("cold", source.proof)
    request = AuthorityRequest(
        "pinned", "github.com/example/policy", source.proof.commit, "index.toml"
    )
    pending = query_authority(request, source, cache)
    assert isinstance(pending, PendingPublication), "Cold acquisition"
    other = dataclasses.replace(request, authority="github.com/example/other")
    result = publish_proof(dataclasses.replace(pending, request=other), cache)
    assert (cache.stores, result.diagnostic) == (0, "publication-request-mismatch"), (
        "Do not rebind"
    )
    assert publish_proof(pending, cache).revocation_unchecked, "Pin remains historical"


def test_replay_admission_is_injectable() -> None:
    """A failed admission blocks publication even after successful collection."""
    _, cache, pending = _cold_read()

    def reject(*_args: object) -> typ.Never:
        """Refuse the second admission.

        Raises
        ------
        ProofError
        """
        raise ProofError("injected-rejection")

    refused = publish_proof(pending, cache, admit=reject)
    assert (cache.stores, refused.diagnostic) == (0, "injected-rejection"), (
        "No partial write"
    )


def test_opaque_storage_roundtrip() -> None:
    """A byte-only adapter can round-trip verified evidence without files."""
    data: dict[str, bytes] = {}
    storage = EnvelopeStorage(data.get, data.__setitem__)
    cache = VerifiedCache(storage, acquire_snapshot)
    proof = Source().proof
    authority = "github.com/example/policy"
    cache.store(authority, "index.toml", proof)
    assert len(data) == 1, "Exactly one envelope"
    assert cache.load(authority, proof.commit, "index.toml") == proof, "Replayed proof"


def test_changed_proof_and_snapshot_never_publish() -> None:
    """Reject changed object bytes and a separately altered replay expectation."""
    source, cache, pending = _cold_read()
    proof = source.proof
    altered = dataclasses.replace(
        proof, objects={**proof.objects, proof.commit: ("commit", b"changed")}
    )
    damaged = publish_proof(dataclasses.replace(pending, proof=altered), cache)
    assert damaged.diagnostic == "object-digest", "Reject changed object"
    expected = dataclasses.replace(pending.expected, documents=())
    mismatch = publish_proof(dataclasses.replace(pending, expected=expected), cache)
    assert mismatch.diagnostic == "proof-snapshot-mismatch", "Exact snapshot"
    assert (damaged.snapshot, mismatch.snapshot, cache.stores) == (None, None, 0), (
        "No publication"
    )
