"""Compare lifecycle ordering with an independent integer timeline oracle."""

import datetime as dt

from hypothesis import event, example, given
from hypothesis import strategies as st

from jobsworth.lifecycle import LifecycleTimes, evaluate_lifecycle


@given(
    created=st.integers(-1000, 1000),
    reviewed=st.integers(-1000, 1000),
    now=st.integers(-1000, 1000),
    expiry=st.integers(-1000, 1000),
    offset=st.sampled_from([-720, -60, 60, 330, 840]),
    state=st.sampled_from(["active", "draft", "withdrawn"]),
)
@example(created=0, reviewed=0, now=0, expiry=1, offset=330, state="active")
def test_ordering_matches_integer_oracle(
    created: int, reviewed: int, now: int, expiry: int, offset: int, state: str
) -> None:
    """Integer offsets define truth independently of dt.datetime comparisons."""
    epoch = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)
    zone = dt.timezone(dt.timedelta(minutes=offset))
    times = LifecycleTimes(
        state,
        (epoch + dt.timedelta(microseconds=created)).astimezone(zone),
        (epoch + dt.timedelta(microseconds=reviewed)).astimezone(zone),
        (epoch + dt.timedelta(microseconds=expiry)).astimezone(zone),
    )
    expected = state == "active" and created <= reviewed <= now < expiry
    event(f"eligible={expected}")
    result = evaluate_lifecycle(times, epoch + dt.timedelta(microseconds=now))
    assert result.is_eligible == expected
    assert result == evaluate_lifecycle(times, epoch + dt.timedelta(microseconds=now))


@given(
    start=st.integers(-1000, 1000),
    elapsed=st.integers(0, 1000),
    remaining=st.integers(1, 1000),
)
def test_valid_active_witnesses_are_eligible(
    start: int, elapsed: int, remaining: int
) -> None:
    """Construct an eligible class without filtering random candidates."""
    epoch = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)
    review = epoch + dt.timedelta(microseconds=start)
    now = review + dt.timedelta(microseconds=elapsed)
    times = LifecycleTimes(
        "active", review, review, now + dt.timedelta(microseconds=remaining)
    )
    event("eligible=True")
    assert evaluate_lifecycle(times, now).is_eligible
    assert evaluate_lifecycle(times, times.expires_at).reasons == ("expired",)


@given(
    offset=st.sampled_from([-720, -60, 60, 330, 840]),
    elapsed=st.integers(0, 1000),
)
def test_mixed_offsets_preserve_same_instant_decisions(
    offset: int, elapsed: int
) -> None:
    """Equivalent timestamp representations preserve the complete result."""
    epoch = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)
    expiry = epoch + dt.timedelta(microseconds=1000)
    zone = dt.timezone(dt.timedelta(minutes=offset))
    other_zone = dt.timezone(dt.timedelta(minutes=-offset))
    utc_times = LifecycleTimes("active", epoch, epoch, expiry)
    mixed_times = LifecycleTimes(
        "active",
        epoch.astimezone(zone),
        epoch.astimezone(other_zone),
        expiry.astimezone(zone),
    )
    now = epoch + dt.timedelta(microseconds=elapsed)
    assert evaluate_lifecycle(mixed_times, now.astimezone(other_zone)) == (
        evaluate_lifecycle(utc_times, now)
    )
