"""Exercise immutable authority evidence through composition and lifecycle.

Real disposable Git and cache adapters feed decoded ledgers into the public
policy stages. Fixed times isolate exact expiry from authority freshness.
"""

import datetime as dt
import typing as typ
from unittest import mock

import pytest
from test_policy_interaction_support import (
    EXPIRY,
    IDENTITY,
    INDEX,
    MovingAuthority,
    authority_fixture,
    decisions,
    local_ledger,
    select,
)

from jobsworth.authority import AuthorityError
from jobsworth.authority_modes import AuthorityRequest, select_authority
from jobsworth.git_authority import LocalGitAuthority

if typ.TYPE_CHECKING:
    from pathlib import Path


def test_local_only_retains_local_policy_without_central_reads() -> None:
    """Explicit local mode retains local grants while reading zero central ports."""
    ports = mock.Mock()
    result = select_authority(AuthorityRequest("local-only", "", "", ""), ports, ports)
    assert result.snapshot is None, "Local-only must not obtain central evidence"
    assert result.mode == "local-only", "Mode must be explicit"
    assert not result.revocation_unchecked, "Local mode has no pin warning"
    assert not ports.mock_calls, "No central port may be consulted"
    assert decisions(
        result, (local_ledger(),), EXPIRY - dt.timedelta(microseconds=1)
    ) == {"local:FIRST": ((), ())}, "Local grant must remain available"


def test_branch_movement_and_pin_have_distinct_policy_evidence(tmp_path: Path) -> None:
    """Live observes deletion while a pin exposes its historical grant and risk."""
    fixture = authority_fixture(tmp_path)
    original_commit = fixture.commit(first=True)
    original = select(fixture, "live", "main")
    assert original.snapshot is not None, "Initial live selection must succeed"
    assert original.snapshot.commit == original_commit, (
        "Provenance must bind revision A"
    )
    original_digests = tuple(
        document.digest for document in original.snapshot.documents
    )
    replacement_commit = fixture.commit(first=False)
    current = select(fixture, "live", "main")
    assert current.snapshot is not None, "Next live call must obtain a snapshot"
    assert current.snapshot.commit == replacement_commit, (
        "Next live call must observe B"
    )
    pinned = select(fixture, "pinned", original_commit)
    assert pinned.snapshot == original.snapshot, (
        "Pin must retain original bytes and commit"
    )
    assert pinned.revocation_unchecked, "Pin must disclose unobserved revocation"
    assert not current.revocation_unchecked, "Live must observe current authority"
    assert (
        tuple(document.digest for document in pinned.snapshot.documents)
        == original_digests
    ), "Pinned document digests must match A"
    instant = EXPIRY - dt.timedelta(microseconds=1)
    assert set(decisions(original, (), instant)) == {
        "central:FIRST",
        "central:SECOND",
    }, "Original overlap must be visible"
    assert decisions(current, (), instant) == {"central:SECOND": ((), ())}, (
        "Deleting FIRST must retain SECOND"
    )
    assert set(decisions(pinned, (), instant)) == {"central:FIRST", "central:SECOND"}, (
        "Pin alone cannot infer later deletion"
    )


def test_warm_cache_cannot_hide_live_resolution_outage(tmp_path: Path) -> None:
    """A cache can replay a pin but cannot replace live authority resolution."""
    fixture = authority_fixture(tmp_path)
    commit = fixture.commit(first=True)
    original = select(fixture, "live", "main")
    unavailable = LocalGitAuthority(tmp_path / "absent")
    live = AuthorityRequest("live", IDENTITY, "main", INDEX)
    with pytest.raises(AuthorityError):
        select_authority(live, unavailable, fixture.cache)
    pinned = select_authority(
        AuthorityRequest("pinned", IDENTITY, commit, INDEX), unavailable, fixture.cache
    )
    assert pinned.snapshot == original.snapshot, (
        "Explicit pin may use historical proof offline"
    )
    assert pinned.revocation_unchecked, (
        "Offline pin must disclose unobserved revocation"
    )


def test_cached_expiry_is_exact_and_independent_of_freshness(tmp_path: Path) -> None:
    """Identical policy bytes change temporal result at the exact expiry instant."""
    fixture = authority_fixture(tmp_path)
    commit = fixture.commit(first=True)
    original = select(fixture, "live", "main")
    pinned = select(fixture, "pinned", commit)
    assert original.snapshot == pinned.snapshot, (
        "Freshness modes must share immutable bytes"
    )
    before = EXPIRY - dt.timedelta(microseconds=1)
    assert all(fact == ((), ()) for fact in decisions(pinned, (), before).values()), (
        "Before-expiry witnesses must be eligible"
    )
    assert decisions(pinned, (), EXPIRY) == {
        "central:FIRST": ((), ("expired",)),
        "central:SECOND": ((), ("expired",)),
    }, "Exact expiry must reject every cached grant"


@pytest.mark.parametrize(
    "withdrawal", ["central:FIRST", "other:FIRST", "central:MISSING"]
)
def test_named_withdrawal_preserves_overlapping_policy(
    tmp_path: Path, withdrawal: str
) -> None:
    """A namespace or ID mutation prevents withdrawal of unrelated grants."""
    fixture = authority_fixture(tmp_path)
    fixture.commit(first=True)
    selection = select(fixture, "live", "main")
    facts = decisions(
        selection, (local_ledger(withdrawal),), EXPIRY - dt.timedelta(microseconds=1)
    )
    assert facts["central:SECOND"] == ((), ()), "Unrelated overlap must survive"
    expected = ("withdrawn",) if withdrawal == "central:FIRST" else ()
    assert facts["central:FIRST"] == (expected, ()), (
        "Only exact qualified withdrawal may affect FIRST"
    )
    assert facts["local:FIRST"] == ((), ()), (
        "Central withdrawal must not erase local overlap"
    )


def test_branch_movement_during_reads_keeps_one_immutable_commit(
    tmp_path: Path,
) -> None:
    """A branch changed after resolution cannot mix A and B documents."""
    fixture = authority_fixture(tmp_path)
    original_commit = fixture.commit(first=True)
    moving = MovingAuthority(fixture)
    selection = select_authority(
        AuthorityRequest("live", IDENTITY, "main", INDEX), moving, fixture.cache
    )
    assert moving.resolutions == 1, "A live transaction must resolve exactly once"
    assert moving.object_reads > 0, "Git object evidence must use the real adapter"
    assert selection.snapshot is not None, "In-flight acquisition must succeed"
    assert selection.snapshot.commit == original_commit, (
        "In-flight acquisition must stay at A"
    )
    assert set(decisions(selection, (), EXPIRY - dt.timedelta(microseconds=1))) == {
        "central:FIRST",
        "central:SECOND",
    }, "Every ledger must come from A"
    current = select(fixture, "live", "main")
    assert current.snapshot is not None, "The next transaction must succeed"
    assert current.snapshot.commit != original_commit, (
        "The next transaction must observe B"
    )
    assert set(decisions(current, (), EXPIRY - dt.timedelta(microseconds=1))) == {
        "central:SECOND"
    }, "B removes only FIRST"


def test_object_outage_cannot_reuse_an_older_live_snapshot(tmp_path: Path) -> None:
    """Successful ref resolution cannot hide unavailable new-commit evidence."""
    fixture = authority_fixture(tmp_path)
    fixture.commit(first=True)
    original = select(fixture, "live", "main")
    fixture.commit(first=False)
    failed = mock.Mock(
        wraps=fixture.source,
        read_blob=mock.Mock(side_effect=AuthorityError("fixture-object-outage")),
    )
    with pytest.raises(AuthorityError, match="fixture-object-outage"):
        select_authority(
            AuthorityRequest("live", IDENTITY, "main", INDEX), failed, fixture.cache
        )
    failed.resolve.assert_called_once_with("main")
    assert original.snapshot is not None, (
        "A warm snapshot must exist for this negative control"
    )


def test_selected_index_guardrails_disable_only_local_grants(tmp_path: Path) -> None:
    """The selected authority's denial must survive decoding and composition."""
    fixture = authority_fixture(tmp_path)
    fixture.commit(first=True, allow_local=False)
    selected = select(fixture, "live", "main")
    facts = decisions(
        selected, (local_ledger(),), EXPIRY - dt.timedelta(microseconds=1)
    )
    assert facts["local:FIRST"] == (("local_disabled",), ()), (
        "Selected deny-local control must apply"
    )
    assert facts["central:FIRST"] == ((), ()), "Central grants remain independent"
    assert facts["central:SECOND"] == ((), ()), "Overlapping central grant must survive"
