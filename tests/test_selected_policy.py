"""Exercise the application boundary between authority selection and composition."""

import dataclasses
import datetime as dt
import typing as typ

import pytest
import test_policy_interaction_support as support
from test_policy_access_support import traced_acquisition

from jobsworth.authority_modes import (
    AuthorityRequest,
    AuthoritySelection,
    PendingPublication,
    query_authority,
)
from jobsworth.authority_wiring import acquire_authority, membership_services
from jobsworth.git_authority import LocalGitAuthority
from jobsworth.policy_composition import CompositionError
from jobsworth.selected_policy import compose_selection

if typ.TYPE_CHECKING:
    from pathlib import Path


def _assert_incomplete(
    selection: AuthoritySelection | PendingPublication, diagnostic: str
) -> None:
    """Check that even a valid local grant cannot mask an authority failure."""
    result = compose_selection(selection, (support.local_ledger(),), support.CONTEXT)
    assert result.selection is selection, "Keep the exact authority evidence"
    assert result.composition is None, "No local fallback may be composed"
    assert result.diagnostic == diagnostic, "Retain the reason for incomplete policy"


def pending_selection(tmp_path: Path) -> PendingPublication:
    """Acquire disposable Git evidence for composition and package tests.

    Returns
    -------
    PendingPublication
        An acquired cold proof awaiting publication.
    """
    fixture = support.active_fixture(tmp_path)
    request = AuthorityRequest("live", support.IDENTITY, "main", support.INDEX)
    pending = query_authority(
        request, fixture.source, fixture.cache, services=membership_services(None)
    )
    assert isinstance(pending, PendingPublication), "Cold selection must be pending"
    return pending


def test_pending_policy_must_be_published(tmp_path: Path) -> None:
    """A fully read cold proof still requires successful cache publication."""
    pending = pending_selection(tmp_path)
    _assert_incomplete(pending, "publication-pending")


def test_inconsistent_provenance_cannot_supply_grants(tmp_path: Path) -> None:
    """Contradict exactly one fact of a successful selection at a time."""
    fixture = support.active_fixture(tmp_path)
    live = support.acquire(fixture, "live", "main")
    pin = support.retained_pin(fixture, live)
    local = AuthoritySelection("local-only", None)
    for invalid in (
        dataclasses.replace(live, mode="unknown"),
        dataclasses.replace(live, snapshot=None),
        dataclasses.replace(live, commit=None),
        dataclasses.replace(live, commit="0" * 40),
        dataclasses.replace(live, cache="rejected"),
        dataclasses.replace(live, cache="bypassed"),
        dataclasses.replace(live, document=0),
        dataclasses.replace(live, revocation_unchecked=True),
        dataclasses.replace(pin, revocation_unchecked=False),
        dataclasses.replace(local, snapshot=live.snapshot),
        dataclasses.replace(local, commit=live.commit),
        dataclasses.replace(local, revocation_unchecked=True),
        dataclasses.replace(local, cache="hit"),
    ):
        _assert_incomplete(invalid, "invalid-selection")
    _assert_incomplete(
        dataclasses.replace(local, diagnostic="local-only-fields"), "local-only-fields"
    )
    _assert_incomplete(
        dataclasses.replace(live, diagnostic="cache-load-failed"), "cache-load-failed"
    )


def revision_selections(
    tmp_path: Path,
) -> tuple[AuthoritySelection, AuthoritySelection, AuthoritySelection]:
    """Acquire disposable Git evidence for composition and package tests.

    Returns
    -------
    tuple
        The original, changed and replayed selections.
    """
    fixture = support.active_fixture(tmp_path)
    original = support.acquire(fixture, "live", "main")
    current = support.acquire_committed(
        fixture, fixture.commit(first=False, allow_local=False)
    )
    pinned = support.retained_pin(fixture, original)
    return original, current, pinned


def test_same_local_grant_tracks_the_selected_revision(tmp_path: Path) -> None:
    """A new deny control applies alongside deletion while the old pin replays."""
    original, current, pinned = revision_selections(tmp_path)
    local = (support.local_ledger(),)
    instant = support.EXPIRY - dt.timedelta(microseconds=1)
    eligible = {
        "central:FIRST": ((), ()),
        "central:SECOND": ((), ()),
        "local:FIRST": ((), ()),
    }
    assert support.decisions(original, local, instant) == eligible, "Initial overlap"
    assert support.decisions(current, local, instant) == {
        "central:SECOND": ((), ()),
        "local:FIRST": (("local_disabled",), ()),
    }, "Use ledger and controls from the new revision together"
    assert support.decisions(pinned, local, instant) == eligible, "Historic permissions"


def test_unavailable_live_selection_does_not_authorize_local(tmp_path: Path) -> None:
    """A populated cache never permits local fallback after a live outage."""
    fixture = support.active_fixture(tmp_path)
    live = support.acquire(fixture, "live", "main")
    assert live.cache == "published", "Control requires a warm cache"
    request = AuthorityRequest("live", support.IDENTITY, "main", support.INDEX)
    unavailable = LocalGitAuthority(tmp_path / "offline")
    failure = traced_acquisition(request, unavailable, fixture)
    _assert_incomplete(failure, "git-object-unavailable")


def test_duplicate_local_grant_is_invalid_policy() -> None:
    """A composition conflict must remain distinct from incomplete authority."""
    local = support.local_ledger()
    selection = AuthoritySelection("local-only", None)
    with pytest.raises(CompositionError):
        compose_selection(selection, (local, local), support.CONTEXT)


def test_both_indexed_ledgers_contribute_grants(tmp_path: Path) -> None:
    """A second indexed file contributes an independent overlapping grant."""
    fixture = support.authority_fixture(tmp_path)
    index = support.INDEX_TEXT.replace(
        '["grants.toml"]', '["grants.toml", "additional.toml"]'
    )
    first = support.HEADER + support.GRANT
    second = first.replace('id = "FIRST"', 'id = "SECOND"')
    documents = {
        support.INDEX: index,
        "grants.toml": first,
        "additional.toml": second,
    }
    for path, content in documents.items():
        (fixture.repository / path).write_text(content, encoding="utf-8")
    support.git(fixture.repository, "add", "--", "additional.toml")
    commit = fixture.publish()
    request = AuthorityRequest("live", support.IDENTITY, "main", support.INDEX)
    live = acquire_authority(request, fixture.source, fixture.cache)
    assert live.snapshot is not None, "Both ledgers must pass admission"
    assert live.commit == live.snapshot.commit == commit, "Bind both to one revision"
    assert tuple((doc.path, doc.content) for doc in live.snapshot.documents) == tuple(
        (path, content.encode("utf-8")) for path, content in documents.items()
    ), "Retain the index and both ledger byte sequences in declared order"
    instant = support.EXPIRY - dt.timedelta(microseconds=1)
    assert support.decisions(live, (), instant) == {
        "central:FIRST": ((), ()),
        "central:SECOND": ((), ()),
    }, "Compose both indexed grants"
