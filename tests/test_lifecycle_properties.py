"""Compare lifecycle ordering with an independent integer timeline oracle."""

import datetime as dt

from hypothesis import event, example, given
from hypothesis import strategies as st

from jobsworth.lifecycle import LifecycleTimes, evaluate_lifecycle

EPOCH = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)


@given(
    values=st.tuples(
        st.integers(-1000, 1000),
        st.integers(-1000, 1000),
        st.integers(-1000, 1000),
        st.integers(-1000, 1000),
        st.sampled_from([-720, -60, 60, 330, 840]),
        st.sampled_from(["active", "draft", "withdrawn"]),
    ),
)
@example(values=(0, 0, 0, 1, 330, "active"))
def test_ordering_matches_integer_oracle(
    values: tuple[int, int, int, int, int, str],
) -> None:
    """Integer offsets define truth independently of datetime comparisons."""
    created, reviewed, now, expiry, offset, state = values
    zone = dt.timezone(dt.timedelta(minutes=offset))
    times = LifecycleTimes(
        state,
        (EPOCH + dt.timedelta(microseconds=created)).astimezone(zone),
        (EPOCH + dt.timedelta(microseconds=reviewed)).astimezone(zone),
        (EPOCH + dt.timedelta(microseconds=expiry)).astimezone(zone),
    )
    expected = state == "active" and created <= reviewed <= now < expiry
    event(f"eligible={expected}")
    result = evaluate_lifecycle(times, EPOCH + dt.timedelta(microseconds=now))
    assert result.is_eligible == expected, "integer oracle and evaluator must agree"
    assert result == evaluate_lifecycle(
        times, EPOCH + dt.timedelta(microseconds=now)
    ), "evaluation must be deterministic"


@given(
    start=st.integers(-1000, 1000),
    elapsed=st.integers(0, 1000),
    remaining=st.integers(1, 1000),
)
def test_valid_active_witnesses_are_eligible(
    start: int, elapsed: int, remaining: int
) -> None:
    """Construct an eligible class without filtering random candidates."""
    review = EPOCH + dt.timedelta(microseconds=start)
    now = review + dt.timedelta(microseconds=elapsed)
    times = LifecycleTimes(
        "active", review, review, now + dt.timedelta(microseconds=remaining)
    )
    event("eligible=True")
    assert evaluate_lifecycle(times, now).is_eligible, (
        "constructed eligible witnesses must authorize temporally"
    )
    assert evaluate_lifecycle(times, times.expires_at).reasons == ("expired",), (
        "exact expiry must remain exclusive"
    )


@given(
    offset=st.sampled_from([-720, -60, 60, 330, 840]),
    elapsed=st.integers(0, 1000),
)
def test_mixed_offsets_preserve_same_instant_decisions(
    offset: int, elapsed: int
) -> None:
    """Equivalent timestamp representations preserve the complete result."""
    expiry = EPOCH + dt.timedelta(microseconds=1000)
    zone = dt.timezone(dt.timedelta(minutes=offset))
    other_zone = dt.timezone(dt.timedelta(minutes=-offset))
    utc_times = LifecycleTimes("active", EPOCH, EPOCH, expiry)
    mixed_times = LifecycleTimes(
        "active",
        EPOCH.astimezone(zone),
        EPOCH.astimezone(other_zone),
        expiry.astimezone(zone),
    )
    now = EPOCH + dt.timedelta(microseconds=elapsed)
    assert evaluate_lifecycle(mixed_times, now.astimezone(other_zone)) == (
        evaluate_lifecycle(utc_times, now)
    ), "equivalent mixed offsets must preserve the complete result"
