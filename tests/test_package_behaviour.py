"""Behavioural acceptance of overlapping grants and named withdrawals."""

import dataclasses

from pytest_bdd import given, scenarios, then, when

from jobsworth import package_evaluation as evaluation
from jobsworth import policy
from tests import composition_support as fixtures
from tests import package_examples as cases

scenarios("features/package_evaluation.feature")


@given("two matching central package grants", target_fixture="matching_central")
def matching_central() -> policy.Ledger:
    """Supply two exact matches.

    Returns
    -------
    Ledger
        Two grants with distinct ownership.
    """
    other = dataclasses.replace(cases.GRANT, identifier="OTHER", owner="team:other")
    return fixtures.make_ledger((cases.GRANT, other))


@when("local policy withdraws one", target_fixture="decision")
def withdraw(matching_central: policy.Ledger) -> evaluation.PackageDecision:
    """Evaluate the exact named withdrawal.

    Returns
    -------
    PackageDecision
        One trace containing all original assessments.
    """
    local = fixtures.make_ledger(
        (),
        namespace="local",
        is_local=True,
        withdrawals=("central:FIX", "central:MISSING"),
    )
    inputs = dataclasses.replace(
        cases.POLICY, central=(matching_central,), local=(local,)
    )
    return evaluation.evaluate_package(cases.FACTS, inputs, cases.NOW)


@then("both remain visible and only the survivor matches")
def verify_survivor(decision: evaluation.PackageDecision) -> None:
    """Verify that the surviving identity retains its own accountable metadata."""
    removed, survivor = decision.assessments
    assert removed.entry.grant is cases.GRANT, "Preserve original withdrawn grant"
    assert removed.reasons == ("withdrawn",), "Exact named withdrawal"
    assert survivor.is_match, "Survivor matches"
    assert decision.is_accepted, "Independent match survives"
    assert survivor.entry.grant.owner == "team:other", "Correct accountable owner"
    assert decision.unmatched_withdrawals == ("central:MISSING",), (
        "Unknown names visible"
    )
