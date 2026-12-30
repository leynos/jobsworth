"""Exercise the roadmap's lifecycle acceptance scenarios."""

import datetime as dt

from pytest_bdd import given as given_step
from pytest_bdd import parsers, scenarios, then, when

from jobsworth.lifecycle import LifecycleResult, LifecycleTimes, evaluate_lifecycle

scenarios("features/policy_lifecycle.feature")


@given_step(
    parsers.parse("a valid {state} grant whose review precedes its expiry"),
    target_fixture="times",
)
def lifecycle_times(state: str) -> LifecycleTimes:
    """Provide a temporal witness with the requested stored state.

    Returns
    -------
    LifecycleTimes
        An immutable grant with a one-day lifetime.
    """
    reviewed = dt.datetime(2026, 12, 29, tzinfo=dt.UTC)
    return LifecycleTimes(state, reviewed, reviewed, reviewed + dt.timedelta(days=1))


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


@then(parsers.parse("the grant is temporally ineligible with {reason} reason"))
def ineligible_result(result: LifecycleResult, reason: str) -> None:
    """Observe the scenario's reason while checking the eligibility contract."""
    expected = {"an expiry": "expired", "a draft": "draft"}[reason]
    assert result.reasons == (expected,), "the scenario must report its exact reason"
    assert not result.is_eligible, "a failed condition must prevent eligibility"
