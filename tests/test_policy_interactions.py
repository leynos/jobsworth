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
    acquire,
    acquire_committed,
    active_fixture,
    authority_fixture,
    decisions,
    local_ledger,
    retained_pin,
)

from jobsworth.authority import AuthorityError
from jobsworth.authority_modes import (
    AuthorityRequest,
    AuthoritySelection,
)
from jobsworth.authority_wiring import acquire_authority
from jobsworth.git_authority import LocalGitAuthority
from tests.test_policy_access_support import traced_acquisition

if typ.TYPE_CHECKING:
    from pathlib import Path


def test_local_only_retains_local_policy_without_central_reads() -> None:
    """Explicit local mode retains local grants while reading zero central ports."""
    ports = mock.Mock()
    result = acquire_authority(AuthorityRequest("local-only", "", "", ""), ports, ports)
    assert result.snapshot is None, "Local-only must not obtain central evidence"
    assert result.mode == "local-only", "Mode must be explicit"
    assert not result.revocation_unchecked, "Local mode has no pin warning"
    assert not ports.mock_calls, "No central port may be consulted"
    assert decisions(
        result, (local_ledger(),), EXPIRY - dt.timedelta(microseconds=1)
    ) == {"local:FIRST": ((), ())}, "Local grant must remain available"


def _policy_bytes(repository: Path) -> dict[str, bytes]:
    """Capture expected revision bytes independently of the acquisition port.

    Returns
    -------
    dict
        The fixture's original documents keyed by path, e.g. grants.toml.
    """
    return {path: (repository / path).read_bytes() for path in (INDEX, "grants.toml")}


@pytest.mark.parametrize(
    "during_read", [False, True], ids=["between-requests", "during-acquisition"]
)
def test_branch_movement_and_pin_have_distinct_policy_evidence(
    tmp_path: Path, *, during_read: bool
) -> None:
    """Observe live deletion while a pin retains its historical grant and risk."""
    fixture = active_fixture(tmp_path)
    original_commit = fixture.source.resolve("main")
    expected_a = _policy_bytes(fixture.repository)
    if during_read:
        moving = MovingAuthority(fixture)
        original = traced_acquisition(
            AuthorityRequest("live", IDENTITY, "main", INDEX), moving, fixture
        )
        assert moving.resolutions == 1, "A transaction resolves exactly once"
        assert moving.object_reads > 0, (
            "Concurrent acquisition must retain object evidence"
        )
    else:
        original = acquire(fixture, "live", "main")
    assert original.snapshot is not None, "Initial live selection must succeed"
    assert original.snapshot.commit == original_commit, (
        "Provenance must bind revision A"
    )
    replacement_commit = (
        fixture.source.resolve("main")
        if during_read
        else fixture.commit(first=False, allow_local=False)
    )
    assert replacement_commit != original_commit, "Branch movement must be real"
    current = acquire_committed(fixture, replacement_commit)
    expected_b = _policy_bytes(fixture.repository)
    assert expected_a[INDEX] != expected_b[INDEX], (
        "Both revisions need distinct indexes"
    )
    assert expected_a["grants.toml"] != expected_b["grants.toml"], "Ledger must change"
    assert current.snapshot is not None, "Revision B must be available"
    assert {
        doc.path: doc.content for doc in original.snapshot.documents
    } == expected_a, "A must retain its original index and ledger bytes"
    assert {
        doc.path: doc.content for doc in current.snapshot.documents
    } == expected_b, "B must use only replacement document bytes"
    pinned = retained_pin(fixture, original)
    assert not current.revocation_unchecked, "Live must observe current authority"
    assert pinned.snapshot is not None, "A retained pin must contain its snapshot"
    assert tuple(document.digest for document in pinned.snapshot.documents) == tuple(
        document.digest for document in original.snapshot.documents
    ), "Pinned document digests must match A"
    _assert_movement_decisions(original, current, pinned)


def _assert_movement_decisions(
    original: AuthoritySelection,
    current: AuthoritySelection,
    pinned: AuthoritySelection,
) -> None:
    """Verify exact grant dispositions across live movement and historic replay."""
    instant = EXPIRY - dt.timedelta(microseconds=1)
    eligible = {"central:FIRST": ((), ()), "central:SECOND": ((), ())}
    actual = decisions(original, (), instant)
    assert actual == eligible, "Original overlap must be eligible"
    assert decisions(current, (), instant) == {"central:SECOND": ((), ())}, (
        "Deleting FIRST must retain SECOND"
    )
    retained = decisions(pinned, (), instant)
    assert retained == eligible, "Pin alone cannot infer later deletion"


def test_warm_cache_cannot_hide_live_resolution_outage(tmp_path: Path) -> None:
    """A cache can replay a pin but cannot replace live authority resolution."""
    fixture = active_fixture(tmp_path)
    commit = fixture.source.resolve("main")
    original = acquire(fixture, "live", "main")
    unavailable = LocalGitAuthority(tmp_path / "absent")
    live = AuthorityRequest("live", IDENTITY, "main", INDEX)
    failure = traced_acquisition(live, unavailable, fixture)
    assert failure.status == "incomplete", "Live outage must remain incomplete"
    assert failure.mode == "live", "An outage must retain the requested mode"
    assert failure.snapshot is None, "Live outage must not reuse stale grants"
    assert failure.commit is None, "Failed resolution has no known commit"
    assert failure.diagnostic == "git-object-unavailable", "Preserve source diagnostic"
    pinned = traced_acquisition(
        AuthorityRequest("pinned", IDENTITY, commit, INDEX), unavailable, fixture
    )
    assert pinned.snapshot == original.snapshot, (
        "Explicit pin may use historical proof offline"
    )
    assert pinned.revocation_unchecked, (
        "Offline pin must disclose unobserved revocation"
    )
    assert pinned.status == "complete", "A verified cached pin remains complete"
    assert pinned.commit == commit, "Pin provenance must retain its exact commit"


def test_one_offline_pin_crosses_expiry(tmp_path: Path) -> None:
    """Changing only evaluation time expires both grants without a source read."""
    fixture = active_fixture(tmp_path)
    live = acquire(fixture, "live", "main")
    assert live.snapshot is not None, "A complete live snapshot must warm the cache"
    source = mock.Mock()
    request = AuthorityRequest("pinned", IDENTITY, live.snapshot.commit, INDEX)
    pin = traced_acquisition(request, source, fixture)
    assert pin.cache == "hit", "Replay must use the warm cache"
    assert pin.snapshot == live.snapshot, "The committed evidence must be unchanged"
    for instant, reasons in (
        (EXPIRY - dt.timedelta(microseconds=1), ()),
        (EXPIRY, ("expired",)),
    ):
        assert decisions(pin, (), instant) == {
            "central:FIRST": ((), reasons),
            "central:SECOND": ((), reasons),
        }, "Both grants must respect the same instant"
    assert not source.mock_calls, "Offline replay must never refresh the source"


@pytest.fixture
def cached_pin(tmp_path: Path) -> AuthoritySelection:
    """Retain an acquired historical snapshot for each expiry partition.

    Returns
    -------
    AuthoritySelection
        A real verified pin equal to its original live evidence.
    """
    fixture = active_fixture(tmp_path)
    return retained_pin(fixture, acquire(fixture, "live", "main"))


@pytest.mark.parametrize(
    ("microseconds_before", "reason"), [(1, ()), (0, ("expired",))]
)
def test_cached_expiry_is_exact_and_independent_of_freshness(
    cached_pin: AuthoritySelection, microseconds_before: int, reason: tuple[str, ...]
) -> None:
    """Identical cached bytes change eligibility at the exact expiry boundary."""
    instant = EXPIRY - dt.timedelta(microseconds=microseconds_before)
    assert decisions(cached_pin, (), instant) == {
        "central:FIRST": ((), reason),
        "central:SECOND": ((), reason),
    }, "Exact expiry must independently govern both cached grants"


@pytest.mark.parametrize(
    "withdrawal", ["central:FIRST", "other:FIRST", "central:MISSING"]
)
def test_named_withdrawal_preserves_overlapping_policy(
    tmp_path: Path, withdrawal: str
) -> None:
    """A namespace or ID mutation prevents withdrawal of unrelated grants."""
    fixture = active_fixture(tmp_path)
    selection = acquire(fixture, "live", "main")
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


def test_object_outage_cannot_reuse_an_older_live_snapshot(tmp_path: Path) -> None:
    """Successful ref resolution cannot hide unavailable new-commit evidence."""
    fixture = active_fixture(tmp_path)
    original = acquire(fixture, "live", "main")
    commit = fixture.commit(first=False)
    failed = mock.Mock(
        wraps=fixture.source,
        read_blob=mock.Mock(side_effect=AuthorityError("fixture-object-outage")),
    )
    failure = traced_acquisition(
        AuthorityRequest("live", IDENTITY, "main", INDEX), failed, fixture
    )
    assert failure.status == "incomplete", "Object outage must stay incomplete"
    assert failure.mode == "live", "Partial reads must not change authority mode"
    assert failure.snapshot is None, "Partial objects cannot produce a snapshot"
    assert failure.commit == commit, "Retain the known selected commit"
    assert failure.document == 0, "Identify the unavailable index document"
    assert failure.diagnostic == "fixture-object-outage", "Retain stable source failure"
    failed.resolve.assert_called_once_with("main")
    assert original.snapshot is not None, (
        "A warm snapshot must exist for this negative control"
    )


def test_selected_index_guardrails_disable_only_local_grants(tmp_path: Path) -> None:
    """The selected authority's denial must survive decoding and composition."""
    fixture = authority_fixture(tmp_path)
    fixture.commit(first=True, allow_local=False)
    selected = acquire(fixture, "live", "main")
    facts = decisions(
        selected, (local_ledger(),), EXPIRY - dt.timedelta(microseconds=1)
    )
    assert facts["local:FIRST"] == (("local_disabled",), ()), (
        "Selected deny-local control must apply"
    )
    assert facts["central:FIRST"] == ((), ()), "Central grants remain independent"
    assert facts["central:SECOND"] == ((), ()), "Overlapping central grant must survive"


@pytest.mark.parametrize(
    "case",
    [
        (
            ('kind = "global"', 'kind = "group"\ngroups = ["products"]'),
            ("github.com/example/product", "github.com/example/other"),
            "scope_unmatched",
        ),
        (
            (
                'expires_at = "2026-01-03T00:00:00Z"',
                'expires_at = "2026-01-03T00:00:00.000001Z"',
            ),
            ("max_exception_days = 7", "max_exception_days = 1"),
            "lifetime_exceeded",
        ),
    ],
    ids=["group-revocation", "exact-lifetime-ceiling"],
)
def test_central_control_changes_revoke_only_their_own_permission(
    tmp_path: Path, case: tuple[tuple[str, str], tuple[str, str], str]
) -> None:
    """Bind scope groups and exact lifetime limits to the selected commit."""
    ledger_change, control_change, reason = case
    fixture = active_fixture(tmp_path)
    ledger_path = fixture.repository / "grants.toml"
    ledger = ledger_path.read_text(encoding="utf-8").replace(*ledger_change)
    ledger_path.write_text(ledger, encoding="utf-8")
    original = acquire_committed(fixture, fixture.publish())
    controls = (
        (fixture.repository / INDEX)
        .read_text(encoding="utf-8")
        .replace(*control_change)
    )
    (fixture.repository / INDEX).write_text(controls, encoding="utf-8")
    selected = acquire_committed(fixture, fixture.publish())
    instant = EXPIRY - dt.timedelta(microseconds=1)
    assert decisions(original, (), instant) == {
        "central:FIRST": ((), ()),
        "central:SECOND": ((), ()),
    }, "Original permission must exist"
    assert decisions(selected, (), instant) == {
        "central:FIRST": ((reason,), ()),
        "central:SECOND": ((reason,), ()),
    }, "Selected controls must revoke availability"
