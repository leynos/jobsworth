"""BDD examples of exact withdrawals and explicit local permission.

Scenarios call the composition service with existing immutable policy records.
"""

import dataclasses

import pytest_bdd as bdd
from jobsworth.policy import Ledger, Scope

from jobsworth.policy_composition import (
    CompositionContext,
    CompositionResult,
    Guardrails,
    compose_policy,
)
from tests.test_policy_composition import CONTEXT, GRANT


@bdd.scenario("features/policy_composition.feature", "Withdraw one overlapping grant")
def test_withdrawal_scenario() -> None:
    """An exact withdrawal preserves a second overlapping grant."""


@bdd.scenario("features/policy_composition.feature", "Disable local exceptions")
def test_local_permission_scenario() -> None:
    """A disabled local grant stays visible to reviewers."""


@bdd.given("two central grants for the same subject", target_fixture="central")
def overlapping_grants() -> tuple[Ledger, ...]:
    """Build two independently accountable identities.

    Returns
    -------
    tuple[Ledger, ...]
        One ledger with overlapping grants.
    """
    return (
        Ledger(
            "central",
            is_local=False,
            grants=(GRANT, dataclasses.replace(GRANT, identifier="OTHER")),
            withdrawals=(),
        ),
    )


@bdd.when("local policy withdraws one qualified grant", target_fixture="result")
def withdraw_one(central: tuple[Ledger, ...]) -> CompositionResult:
    """Apply one named withdrawal through the composition function.

    Returns
    -------
    CompositionResult
        Every central entry with independent dispositions.
    """
    local = Ledger("local", is_local=True, grants=(), withdrawals=("central:FIX",))
    return compose_policy(
        central,
        (local,),
        CompositionContext(CONTEXT, (), Guardrails(allow_local_exceptions=True)),
    )


@bdd.then("the other grant remains available for later evaluation")
def retained_overlap(result: CompositionResult) -> None:
    """Check both the disabling and retaining decisions."""
    assert tuple(entry.is_available for entry in result.entries) == (False, True), (
        "Withdraw exactly one identity"
    )


@bdd.given("one local grant", target_fixture="local")
def local_grant() -> tuple[Ledger, ...]:
    """Bind a local record to the trusted repository context.

    Returns
    -------
    tuple[Ledger, ...]
        One local ledger with one grant.
    """
    grant = dataclasses.replace(GRANT, scope=Scope("local", (".",), ("cargo-v1",)))
    return (Ledger("local", is_local=True, grants=(grant,), withdrawals=()),)


@bdd.when("central policy disables local grants", target_fixture="result")
def disable_local(local: tuple[Ledger, ...]) -> CompositionResult:
    """Use explicit central permission.

    Returns
    -------
    CompositionResult
        Retained unavailable local record.
    """
    return compose_policy(
        (),
        local,
        CompositionContext(CONTEXT, (), Guardrails(allow_local_exceptions=False)),
    )


@bdd.then("the local grant remains visible and unavailable")
def disabled_visible(result: CompositionResult) -> None:
    """Retain the submitted record when a central guardrail disables it."""
    assert len(result.entries) == 1, "Retain local grant evidence"
    assert result.entries[0].reasons == ("local_disabled",), (
        "Permission prevents local availability"
    )
