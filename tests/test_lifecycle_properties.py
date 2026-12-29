"""Compare lifecycle ordering with an independent integer timeline oracle."""

import datetime as dt

import pytest
from hypothesis import event, example, given
from hypothesis import strategies as st

from jobsworth.lifecycle import LifecycleTimes, evaluate_lifecycle

EPOCH = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)


def _integer_microseconds(instant: dt.datetime) -> int:
    """Convert Gregorian calendar components and fixed offset independently.

    Returns
    -------
    int
        UTC microseconds since the start of calendar year one.
    """
    prior_years = instant.year - 1
    days = (
        365 * prior_years + prior_years // 4 - prior_years // 100 + prior_years // 400
    )
    month_lengths = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    days += sum(month_lengths[: instant.month - 1]) + instant.day - 1
    is_leap = instant.year % 4 == 0 and (
        instant.year % 100 != 0 or instant.year % 400 == 0
    )
    if instant.month > 2 and is_leap:
        days += 1
    offset = instant.utcoffset()
    assert offset is not None, "generated instants must have fixed offsets"
    seconds = (days * 24 + instant.hour) * 3600 + instant.minute * 60 + instant.second
    return (
        seconds - offset.days * 86400 - offset.seconds
    ) * 1000000 + instant.microsecond


CALENDAR_INSTANTS = st.datetimes(
    min_value=dt.datetime(1, 1, 2, tzinfo=dt.UTC).replace(tzinfo=None),
    max_value=dt.datetime(9999, 12, 30, tzinfo=dt.UTC).replace(tzinfo=None),
    timezones=st.sampled_from([
        dt.UTC,
        dt.timezone(dt.timedelta(hours=-12)),
        dt.timezone(dt.timedelta(hours=14)),
        dt.timezone(dt.timedelta(minutes=330)),
    ]),
)


@given(
    instants=st.lists(CALENDAR_INSTANTS, min_size=4, max_size=4),
    state=st.sampled_from(["active", "draft", "withdrawn"]),
)
@example(
    instants=[EPOCH, EPOCH, EPOCH, EPOCH + dt.timedelta(microseconds=1)], state="active"
)
@example(
    instants=[
        dt.datetime(2000, 2, 29, 23, tzinfo=dt.UTC),
        dt.datetime(2000, 3, 1, 1, tzinfo=dt.timezone(dt.timedelta(hours=2))),
        dt.datetime(2000, 3, 1, 2, tzinfo=dt.timezone(dt.timedelta(hours=3))),
        dt.datetime(
            2000, 2, 29, 18, microsecond=1, tzinfo=dt.timezone(dt.timedelta(hours=-5))
        ),
    ],
    state="active",
)
def test_ordering_matches_integer_oracle(
    instants: list[dt.datetime], state: str
) -> None:
    """Gregorian integer arithmetic independently checks varied calendar dates."""
    integers = tuple(map(_integer_microseconds, instants))
    expected = (
        state == "active" and integers[0] <= integers[1] <= integers[2] < integers[3]
    )
    event(f"eligible={expected}")
    result = evaluate_lifecycle(
        LifecycleTimes(state, instants[0], instants[1], instants[3]), instants[2]
    )
    assert result.is_eligible == expected, "calendar oracle and evaluator must agree"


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


@pytest.mark.parametrize(("year", "expected_days"), [(2000, 2), (2100, 1), (2400, 2)])
def test_calendar_oracle_leap_centuries(year: int, expected_days: int) -> None:
    """Known Gregorian century boundaries challenge the independent oracle."""
    before = dt.datetime(year, 2, 28, tzinfo=dt.UTC)
    after = dt.datetime(year, 3, 1, tzinfo=dt.UTC)
    assert _integer_microseconds(after) - _integer_microseconds(before) == (
        expected_days * 86400 * 1000000
    ), "century leap rules must preserve the correct number of calendar days"


@pytest.mark.parametrize(
    "failure",
    ["draft", "withdrawn", "created_after_review", "review_in_future", "expired"],
)
@given(offset=st.integers(-1000000, 1000000), gap=st.integers(1, 1000))
def test_constructed_ineligible_witnesses(failure: str, offset: int, gap: int) -> None:
    """Construct each false conjunct without filtering generated examples."""
    start = EPOCH + dt.timedelta(microseconds=offset)
    after = start + dt.timedelta(microseconds=gap)
    cases = {
        "draft": ("draft", start, start, start, after),
        "withdrawn": ("withdrawn", start, start, start, after),
        "created_after_review": ("active", after, start, start, after),
        "review_in_future": ("active", start, after, start, after),
        "expired": ("active", start, start, after, after),
    }
    case = cases[failure]
    times = LifecycleTimes(case[0], case[1], case[2], case[4])
    result = evaluate_lifecycle(times, case[3])
    event(f"failure={failure}")
    assert result.reasons == (failure,), "each constructed class isolates one failure"
    assert not result.is_eligible, "constructed ineligible witnesses cannot authorize"
    assert result == evaluate_lifecycle(times, case[3]), (
        "repeating identical lifecycle inputs must preserve the complete result"
    )
