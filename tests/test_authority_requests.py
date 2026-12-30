"""Distinguish authority request admission from replay and publication.

Exercise the mode boundary with the counting source and cache from the
authority mode suite. Only the replay witness changes policy bytes.
"""

import dataclasses

import pytest
from test_authority_modes import Source, TracedCache

from jobsworth import authority_modes as modes
from jobsworth.authority_wiring import acquire_authority, membership_services

AUTHORITY = "github.com/example/policy"
INDEX = "index.toml"


def _expect_refusal(source: Source, request: modes.AuthorityRequest, code: str) -> None:
    """Check that request errors, e.g. a short pin, bypass both ports."""
    cache = TracedCache("warm", source.proof)
    result = acquire_authority(request, source, cache)
    assert (result.status, result.diagnostic, result.snapshot) == (
        "incomplete",
        code,
        None,
    ), "Refuse at request admission"
    assert (source.resolutions, source.reads) == (0, 0), "Never access the source"
    assert (cache.loads, cache.stores) == (0, 0), "Never access the cache"


@pytest.mark.parametrize("mode", ["live", "pinned"])
@pytest.mark.parametrize(
    ("authority", "index"),
    [
        ("bad", INDEX),
        ("github.com/example/policy.git", INDEX),
        ("Github.com/example/policy", INDEX),
        ("github.com/example", INDEX),
        ("github.com/example/policy/extra", INDEX),
        ("github.com/invalid.owner/policy", INDEX),
        (AUTHORITY, "../index.toml"),
        (AUTHORITY, "/index.toml"),
        (AUTHORITY, "a/./index.toml"),
    ],
)
def test_mode_rejects_invalid_requests(mode: str, authority: str, index: str) -> None:
    """Malformed identity or index fails before resolution or cache lookup."""
    source = Source()
    ref = "main" if mode == "live" else source.proof.commit
    request = modes.AuthorityRequest(mode, authority, ref, index)
    _expect_refusal(source, request, "invalid-authority-mode")


@pytest.mark.parametrize("pin", ["main", "short", "a" * 63 + "z"])
def test_bad_pin_never_touches_ports(pin: str) -> None:
    """Reject mutable refs, short pins and non-hex digits in long pins."""
    source = Source()
    ref = source.proof.commit[:12] if pin == "short" else pin
    request = modes.AuthorityRequest("pinned", AUTHORITY, ref, INDEX)
    _expect_refusal(source, request, "full-commit-required")


def test_local_only_rejects_authority_fields() -> None:
    """A local-only request cannot silently ignore an authority."""
    request = modes.AuthorityRequest("local-only", "github.com/e/p", "", "")
    _expect_refusal(Source(), request, "local-only-fields")


def test_valid_live_request_rejects_changed_ledger(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only proof replay detects policy bytes changed after Git selection."""
    source = Source()
    cache = TracedCache("cold", source.proof)
    original = Source.read_blob
    monkeypatch.setattr(
        Source,
        "read_blob",
        lambda obj, *args: original(obj, *args).replace(b"Synthetic", b"Changed"),
    )
    request = modes.AuthorityRequest("live", "github.com/e/p", "main", INDEX)
    result = acquire_authority(request, source, cache)
    assert (result.status, result.diagnostic, result.snapshot) == (
        "incomplete",
        "proof-snapshot-mismatch",
        None,
    ), "Reject the changed ledger during replay"
    assert source.resolutions == 1, "Resolve the live request exactly once"
    assert source.reads > 0, "A valid request reads the selected revision"
    assert (cache.loads, cache.stores) == (1, 0), "No publication after failed replay"


def test_publication_refuses_authority_substitution() -> None:
    """An independently valid authority cannot adopt another pending proof."""
    source = Source()
    cache = TracedCache("cold", source.proof)
    request = modes.AuthorityRequest(
        "pinned", "github.com/example/policy", source.proof.commit, "index.toml"
    )
    pending = modes.query_authority(
        request, source, cache, services=membership_services()
    )
    assert isinstance(pending, modes.PendingPublication), "Cold acquisition"
    other = dataclasses.replace(request, authority="github.com/example/other")
    result = modes.publish_proof(
        dataclasses.replace(pending, request=other),
        cache,
        services=membership_services(),
    )
    assert (cache.stores, result.diagnostic) == (0, "publication-request-mismatch"), (
        "Do not rebind"
    )
    switched = dataclasses.replace(request, ref="1" * 64)
    refused = modes.publish_proof(
        dataclasses.replace(pending, request=switched),
        cache,
        services=membership_services(),
    )
    assert (refused.diagnostic, refused.cache, refused.snapshot, cache.stores) == (
        "resolved-commit-mismatch",
        "publication-failed",
        None,
        0,
    ), "Refuse a different full commit before replay or publication"
    assert modes.publish_proof(
        pending, cache, services=membership_services()
    ).revocation_unchecked, "Pin remains historical"
