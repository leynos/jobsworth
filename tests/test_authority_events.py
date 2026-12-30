"""Verify bounded authority events and the acquisition counter contract.

Exercise the application command with the authority-mode fixtures. Keep
untrusted port errors and labels out of the embedding application's logs.
"""

import hashlib
import logging
from unittest import mock

import pytest
from test_authority_modes import Source, TracedCache

from jobsworth.authority_modes import AuthorityRequest
from jobsworth.authority_wiring import Acquisition, acquire_authority
from jobsworth.policy_cache import ProofError

_LOGGER = "jobsworth.authority_wiring"


@pytest.mark.parametrize(
    ("mode", "state", "outcome"),
    [
        ("live", "cold", "published"),
        ("pinned", "warm", "hit"),
        ("pinned", "cold", "miss"),
        ("live", "invalid", "rejected"),
        ("local-only", "cold", "bypassed"),
        ("SECRET", "cold", "bypassed"),
    ],
)
def test_one_final_event(
    caplog: pytest.LogCaptureFixture, mode: str, state: str, outcome: str
) -> None:
    """Count the completed selection once without exposing the request or proof."""
    source = Source(available=outcome != "miss")
    cache = TracedCache(state, source.proof)
    request = AuthorityRequest(
        mode, "github.com/example/policy", source.proof.commit, "index.toml"
    )
    if mode == "local-only":
        request = AuthorityRequest(mode, "", "", "")
    with caplog.at_level(logging.INFO, logger=_LOGGER):
        result = acquire_authority(request, source, cache)
    [event] = [item for item in caplog.records if item.name == _LOGGER]
    fields = vars(event)
    assert event.msg == "jobsworth.authority.selection", "Stable event name"
    assert fields["mode"] == ("other" if mode == "SECRET" else mode), "Bound mode"
    assert fields["cache"] == result.cache == outcome, "Count final outcome"
    assert fields["operation"] == "acquire_authority", "Name application boundary"
    expected_commit = (
        hashlib.sha256(source.proof.commit.encode("ascii")).hexdigest()[:12]
        if mode in {"live", "pinned"}
        else None
    )
    assert fields["commit"] == expected_commit, "Unexpected commit fingerprint"
    assert fields["elapsed_s"] >= 0, "Invalid duration"
    assert fields["revocation_unchecked"] is (mode == "pinned"), "Revocation state"
    expected = logging.WARNING if result.diagnostic else logging.INFO
    assert event.levelno == expected, "Wrong event severity"
    private = ("SECRET", "index.toml", source.proof.commit, "fixture-cache-invalid")
    assert all(value not in repr(fields) for value in private), "Private event data"


def _cold_selection() -> tuple[AuthorityRequest, Source, TracedCache]:
    """Build fresh live inputs for failure injection.

    Returns
    -------
    tuple[AuthorityRequest, Source, TracedCache]
        A request, its source and an empty cache.
    """
    source = Source()
    cache = TracedCache("cold", source.proof)
    request = AuthorityRequest(
        "live", "github.com/example/policy", "main", "index.toml"
    )
    return request, source, cache


@pytest.mark.parametrize("site", ["load", "store"])
def test_failed_cache_event(caplog: pytest.LogCaptureFixture, site: str) -> None:
    """Observe one refused read or write, even for an untrusted diagnostic."""
    request, source, cache = _cold_selection()
    error = ProofError("SECRET") if site == "load" else OSError("SECRET")
    with mock.patch.object(TracedCache, site, side_effect=error):
        result = acquire_authority(request, source, cache)
    [event] = [item for item in caplog.records if item.name == _LOGGER]
    expected = "rejected" if site == "load" else "publication-failed"
    code = "other" if site == "load" else "cache-publish-failed"
    assert result.snapshot is None, "A failed operation returned policy"
    assert vars(event)["cache"] == expected, "Wrong failure boundary"
    assert vars(event)["diagnostic"] == code, "Unbounded diagnostic"
    assert "SECRET" not in repr(vars(event)), "Untrusted error text escaped"


def test_failed_observer_cannot_undo_publication(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A broken sink cannot turn publication into an acquisition failure."""
    request, source, cache = _cold_selection()
    logger = logging.getLogger(_LOGGER)
    caplog.set_level(logging.INFO, logger=_LOGGER)
    with mock.patch.object(logger, "handle", side_effect=OSError) as handler:
        result = acquire_authority(request, source, cache)
    handler.assert_called_once()
    assert result.cache == "published", "Publication changed"
    assert cache.stores == 1, "Observer caused repeated publication"


def test_injected_observation(caplog: pytest.LogCaptureFixture) -> None:
    """A host can time one final selection without the logging adapter."""
    request, source, cache = _cold_selection()
    observe = mock.Mock()
    clock = mock.Mock(side_effect=[8.25, 9.5])
    with caplog.at_level(logging.INFO, logger=_LOGGER):
        result = Acquisition(clock=clock, observe=observe).run(request, source, cache)
    observe.assert_called_once_with(result, 1.25)
    assert result.cache == "published", "Observed a pending publication"
    assert clock.call_count == 2, "Time the entire acquisition once"
    assert not any(item.name == _LOGGER for item in caplog.records), "Logged twice"
