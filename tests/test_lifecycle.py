"""Exercise temporal eligibility at meaningful lifecycle boundaries."""

import dataclasses
import datetime as dt

import pytest

from jobsworth.lifecycle import LifecycleTimes, evaluate_lifecycle

INSTANT = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)


@pytest.mark.parametrize(
    "case",
    [
        ("active", 0, 0, 0, 1, ()),
        ("active", 0, 1, 2, 2, ("expired",)),
        ("draft", 0, 0, 0, 1, ("draft",)),
        ("withdrawn", 0, 0, 0, 1, ("withdrawn",)),
        ("active", 2, 1, 2, 3, ("created_after_review",)),
        ("active", 0, 2, 1, 3, ("review_in_future",)),
        ("active", 0, 0, 1, 2, ()),
        ("active", 0, 0, 2, 1, ("expired",)),
        (
            "draft",
            3,
            2,
            1,
            0,
            ("draft", "created_after_review", "review_in_future", "expired"),
        ),
    ],
)
def test_temporal_eligibility(
    case: tuple[str, int, int, int, int, tuple[str, ...]],
) -> None:
    """Every false conjunct remains visible, including coincident failures."""
    state, created, reviewed, now, expiry, reasons = case
    times = LifecycleTimes(
        state,
        INSTANT + dt.timedelta(microseconds=created),
        INSTANT + dt.timedelta(microseconds=reviewed),
        INSTANT + dt.timedelta(microseconds=expiry),
    )
    result = evaluate_lifecycle(times, INSTANT + dt.timedelta(microseconds=now))
    assert result.reasons == reasons, "every failed conjunct must be reported"
    assert result.is_eligible == (not reasons), (
        "eligibility requires no failure reasons"
    )


@pytest.mark.parametrize("field", ["created_at", "reviewed_at", "expires_at"])
def test_naive_grant_instant_is_invalid(field: str) -> None:
    """Unzoned grant data cannot establish a lifecycle ordering."""
    fields = dict.fromkeys(("created_at", "reviewed_at", "expires_at"), INSTANT)
    fields[field] = INSTANT.replace(tzinfo=None)
    with pytest.raises(ValueError, match="timezone"):
        LifecycleTimes("active", **fields)


def test_naive_evaluation_instant_is_invalid() -> None:
    """The explicit evaluation instant must carry its offset."""
    times = LifecycleTimes("active", INSTANT, INSTANT, INSTANT)
    with pytest.raises(ValueError, match="timezone"):
        evaluate_lifecycle(times, INSTANT.replace(tzinfo=None))


def test_unknown_stored_state_is_invalid() -> None:
    """Expiry is derived rather than admitted as a stored state."""
    with pytest.raises(ValueError, match="state"):
        LifecycleTimes("expired", INSTANT, INSTANT, INSTANT)


@pytest.mark.parametrize("field", ["state"])
def test_times_are_immutable(field: str) -> None:
    """Callers cannot change a validated lifecycle value in place."""
    times = LifecycleTimes("active", INSTANT, INSTANT, INSTANT)
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(times, field, "draft")


@pytest.mark.parametrize(
    "instant",
    [
        dt.datetime.min.replace(tzinfo=dt.timezone(dt.timedelta(hours=1))),
        dt.datetime.max.replace(tzinfo=dt.timezone(dt.timedelta(hours=-1))),
    ],
)
def test_utc_overflow_is_invalid(instant: dt.datetime) -> None:
    """Both datetime extrema reject offsets outside UTC representation."""
    with pytest.raises(ValueError, match="representable"):
        LifecycleTimes("active", instant, INSTANT, INSTANT)
    times = LifecycleTimes("active", INSTANT, INSTANT, INSTANT)
    with pytest.raises(ValueError, match="representable"):
        evaluate_lifecycle(times, instant)


@pytest.mark.parametrize(
    "instant",
    [
        dt.datetime.min.replace(tzinfo=dt.UTC),
        dt.datetime.max.replace(tzinfo=dt.UTC),
        dt.datetime.min.replace(tzinfo=dt.timezone(dt.timedelta(hours=-1))),
        dt.datetime.max.replace(tzinfo=dt.timezone(dt.timedelta(hours=1))),
    ],
)
def test_representable_extrema_evaluate_successfully(instant: dt.datetime) -> None:
    """Admitted extrema normalize and evaluate without arithmetic overflow."""
    times = LifecycleTimes("active", instant, instant, instant)
    assert evaluate_lifecycle(times, instant).reasons == ("expired",), (
        "representable extrema must evaluate normally with exclusive expiry"
    )


@pytest.mark.parametrize("boundary", ["minimum", "maximum"])
def test_extreme_interval_has_eligible_instant(boundary: str) -> None:
    """The minimum and maximum expiry boundaries admit active witnesses."""
    step = dt.timedelta(microseconds=1)
    expiry = (
        dt.datetime.max.replace(tzinfo=dt.UTC)
        if boundary == "maximum"
        else (dt.datetime.min.replace(tzinfo=dt.UTC) + step)
    )
    start = expiry - step
    times = LifecycleTimes("active", start, start, expiry)
    assert evaluate_lifecycle(times, start).is_eligible, (
        "an active witness one microsecond before extreme expiry must be eligible"
    )
