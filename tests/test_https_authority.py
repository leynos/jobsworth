"""Exercise HTTPS authority selection at the cache and transfer boundaries.

Use the same genuine framed objects as the membership tests. Substitute
only the network GET, retaining resolution, admission and publication.
"""

import dataclasses
import typing as typ
from unittest import mock

import pytest
from test_https_objects import loose_files
from test_policy_cache import make_cache, make_central_authority_proof

from jobsworth.authority_modes import AuthorityRequest
from jobsworth.https_authority import HttpsAuthority
from jobsworth.https_transfer import HttpsTransfer
from jobsworth.policy_cache import ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path

LIVE = AuthorityRequest("live", "git.example.org/org/policy", "main", "index.toml")
ORIGIN = HttpsAuthority(LIVE.authority, "192.0.2.1")


def test_offline_policy(tmp_path: Path) -> None:
    """A failed live read never borrows a verified pin, even with a warm cache."""
    proof = make_central_authority_proof()
    files = loose_files(proof)
    cache = make_cache(tmp_path)
    with mock.patch.object(
        HttpsTransfer, "get", side_effect=lambda path, _limit: files.pop(path)
    ):
        first = ORIGIN.acquire(LIVE, cache)
    assert first.cache == "published", "Cold selection did not publish"
    assert first.snapshot is not None, "Incomplete remote snapshot"
    assert not files, "Expected raw proof objects were skipped"
    pin = dataclasses.replace(LIVE, mode="pinned", ref=proof.commit)
    with mock.patch.object(
        HttpsTransfer, "get", side_effect=ProofError("https-timeout")
    ) as get:
        refused = ORIGIN.acquire(LIVE, cache)
        pinned = ORIGIN.acquire(pin, cache)
    get.assert_called_once_with("/org/policy.git/refs/heads/main", 65)
    assert refused.snapshot is None, "Live outage accepted a warm entry"
    assert refused.diagnostic == "https-timeout", "Lost timeout evidence"
    assert pinned.snapshot == first.snapshot, "Pinned replay changed"
    assert pinned.revocation_unchecked, "Offline policy omitted delayed revocation"


@pytest.mark.parametrize(
    "authority",
    [
        "git.example.net/org/policy",
        "git.example.org/org/other",
        "git.example.org:443/org/policy",
    ],
)
def test_origin_mismatch(authority: str) -> None:
    """A different host, port or repository cannot select even a warm pin."""
    cache = mock.Mock()
    request = AuthorityRequest("pinned", authority, "a" * 40, LIVE.index)
    with mock.patch.object(HttpsTransfer, "get") as get:
        result = ORIGIN.acquire(request, cache)
    assert result.diagnostic == "https-origin", "Wrong authority was not rejected"
    assert result.snapshot is None, "Unbound snapshot returned"
    get.assert_not_called()
    cache.load.assert_not_called()
    cache.store.assert_not_called()


def test_local_mode() -> None:
    """No branch, repository or cache state is needed for local policy."""
    cache = mock.Mock()
    with mock.patch.object(HttpsTransfer, "get") as get:
        result = HttpsAuthority("", "").acquire(
            AuthorityRequest("local-only", "", "", ""), cache
        )
    assert result.status == "complete", "Local request refused"
    get.assert_not_called()
    cache.load.assert_not_called()


def test_late_failure() -> None:
    """Lose the ledger after valid index admission and refuse publication."""
    proof = make_central_authority_proof()
    files = loose_files(proof)
    ledger = proof.read_blob(proof.commit, "ledger.toml", 4096)
    oid = next(key for key, record in proof.objects.items() if record[1] == ledger)
    files[f"/org/policy.git/objects/{oid[:2]}/{oid[2:]}"] = b"broken"
    cache = mock.Mock()
    cache.load.return_value = None
    with mock.patch.object(
        HttpsTransfer, "get", side_effect=lambda path, _limit: files.pop(path)
    ):
        result = ORIGIN.acquire(LIVE, cache)
    assert result.snapshot is None, "Partial authority accepted"
    assert result.cache == "miss", "Lost cold failure"
    assert not files, "Failure occurred before requesting the ledger"
    cache.store.assert_not_called()


def test_bad_address() -> None:
    """The protected peer address must be numeric, even for an admissible host."""
    cache = mock.Mock()
    result = HttpsAuthority(LIVE.authority, "other.example.org").acquire(LIVE, cache)
    assert result.diagnostic == "https-address", "Unexpected resolver access"
    cache.load.assert_not_called()
