"""Exercise the roadmap's lifecycle acceptance scenarios."""

import datetime as dt

from pytest_bdd import given as given_step
from pytest_bdd import scenarios, then, when

from jobsworth.lifecycle import LifecycleResult, LifecycleTimes, evaluate_lifecycle

scenarios("features/policy_lifecycle.feature")


@given_step(
    "a valid active grant whose review precedes its expiry", target_fixture="times"
)
def active_times() -> LifecycleTimes:
    """Provide an active temporal witness.

    Returns
    -------
    LifecycleTimes
        An active grant with a one-day lifetime.
    """
    reviewed = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)
    return LifecycleTimes("active", reviewed, reviewed, reviewed + dt.timedelta(days=1))


@given_step(
    "a valid draft grant evaluated between review and expiry", target_fixture="times"
)
def draft_times() -> LifecycleTimes:
    """Provide a draft temporal witness.

    Returns
    -------
    LifecycleTimes
        A draft grant with a one-day lifetime.
    """
    reviewed = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)
    return LifecycleTimes("draft", reviewed, reviewed, reviewed + dt.timedelta(days=1))


@when("its lifecycle is evaluated exactly at expiry", target_fixture="result")
def at_expiry(times: LifecycleTimes) -> LifecycleResult:
    """Evaluate the exclusive upper boundary.

    Returns
    -------
    LifecycleResult
        The result at exact expiry.
    """
    return evaluate_lifecycle(times, times.expires_at)


@when("its lifecycle is evaluated between review and expiry", target_fixture="result")
def before_expiry(times: LifecycleTimes) -> LifecycleResult:
    """Evaluate a strict interior instant.

    Returns
    -------
    LifecycleResult
        The result before expiry.
    """
    return evaluate_lifecycle(times, times.reviewed_at + dt.timedelta(hours=1))


@then("the grant is temporally ineligible with an expiry reason")
def expired_result(result: LifecycleResult) -> None:
    """Observe the exact expiry reason."""
    assert result.reasons == ("expired",)
    assert not result.is_eligible


@then("the grant is temporally ineligible with a draft reason")
def draft_result(result: LifecycleResult) -> None:
    """Observe the stored draft reason."""
    assert result.reasons == ("draft",)
    assert not result.is_eligible
