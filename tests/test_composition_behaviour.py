"""BDD examples of exact withdrawals and explicit local permission.

Scenarios call the composition service with existing immutable policy records.
"""

import dataclasses

import pytest
import pytest_bdd as bdd
from hypothesis import given
from hypothesis import strategies as st
from pytest_bdd import given as given_step

from jobsworth.policy import Ledger, Scope
from jobsworth.policy_composition import CompositionResult, compose_policy
from tests import composition_support as fixtures


@bdd.scenario("features/policy_composition.feature", "Withdraw one overlapping grant")
def test_withdrawal_scenario() -> None:
    """An exact withdrawal preserves a second overlapping grant."""


@bdd.scenario("features/policy_composition.feature", "Disable local exceptions")
def test_local_permission_scenario() -> None:
    """A disabled local grant stays visible to reviewers."""


@given_step("two central grants for the same subject", target_fixture="central")
def overlapping_grants() -> tuple[Ledger, ...]:
    """Build two independently accountable identities.

    Returns
    -------
    tuple[Ledger, ...]
        One ledger with overlapping grants.
    """
    return (
        fixtures.make_ledger(
            is_local=False,
            grants=(
                fixtures.GRANT,
                dataclasses.replace(fixtures.GRANT, identifier="OTHER"),
            ),
            withdrawals=(),
            namespace="central",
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
    local = fixtures.make_ledger(
        is_local=True, grants=(), withdrawals=("central:FIX",), namespace="local"
    )
    return compose_policy(
        central,
        (local,),
        fixtures.composition_context(
            allow_local_exceptions=True, target=fixtures.CONTEXT
        ),
    )


@bdd.then("the other grant remains available for later evaluation")
def retained_overlap(result: CompositionResult) -> None:
    """Check both the disabling and retaining decisions."""
    assert tuple(not entry.reasons for entry in result.entries) == (False, True), (
        "Withdraw exactly one identity"
    )


@given_step("one local grant", target_fixture="local")
def local_grant() -> tuple[Ledger, ...]:
    """Bind a local record to the trusted repository context.

    Returns
    -------
    tuple[Ledger, ...]
        One local ledger with one grant.
    """
    grant = dataclasses.replace(
        fixtures.GRANT, scope=Scope("local", (".",), ("cargo-v1",))
    )
    return (
        fixtures.make_ledger(
            is_local=True, grants=(grant,), withdrawals=(), namespace="local"
        ),
    )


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
        fixtures.composition_context(
            allow_local_exceptions=False, target=fixtures.CONTEXT
        ),
    )


@bdd.then("the local grant remains visible and unavailable")
def disabled_visible(result: CompositionResult) -> None:
    """Retain the submitted record when a central guardrail disables it."""
    assert len(result.entries) == 1, "Retain local grant evidence"
    assert result.entries[0].reasons == ("local_disabled",), (
        "Permission prevents local availability"
    )


@given(
    order=st.permutations(("A", "B", "C")),
    names=st.lists(st.sampled_from(("A", "B", "C", "UNKNOWN")), max_size=8),
    allow=st.booleans(),
)
def test_permutations_match_identity_set_oracle(
    order: list[str], names: list[str], *, allow: bool
) -> None:
    """Independent membership sets predict every grant disposition."""
    central = tuple(
        fixtures.make_ledger(
            namespace="central",
            is_local=False,
            grants=(dataclasses.replace(fixtures.GRANT, identifier=name),),
            withdrawals=(),
        )
        for name in order
    )
    withdrawals = tuple("central:" + name for name in names)
    local = tuple(
        dataclasses.replace(
            fixtures.LOCAL_LEDGER,
            namespace=namespace,
            withdrawals=withdrawals,
            grants=tuple(
                dataclasses.replace(fixtures.LOCAL_LEDGER.grants[0], identifier=name)
                for name in order
            ),
        )
        for namespace in ("local", "project")
    )
    context = fixtures.composition_context(
        allow_local_exceptions=allow, target=fixtures.CONTEXT
    )
    result = compose_policy(central, local, context)
    actual = {entry.qualified_id: entry.reasons for entry in result.entries}
    expected = {
        "central:" + name: ("withdrawn",) if name in names else ()
        for name in ("A", "B", "C")
    }
    local_ids = ("local:A", "local:B", "local:C", "project:A", "project:B", "project:C")
    expected.update(dict.fromkeys(local_ids, () if allow else ("local_disabled",)))
    assert actual == expected, (
        "Composition must match independent exact-name membership"
    )
    unmatched = ("central:UNKNOWN",) if "UNKNOWN" in names else ()
    assert result.unmatched_withdrawals == unmatched, (
        "Unknown references deduplicate independently"
    )
    reordered = compose_policy(
        tuple(reversed(central)),
        tuple(
            dataclasses.replace(
                ledger, grants=ledger.grants[::-1], withdrawals=withdrawals[::-1]
            )
            for ledger in reversed(local)
        ),
        context,
    )
    assert result == reordered, (
        "Input permutation must preserve full deterministic output"
    )


@given(st.permutations(("first", "second", "third")))
def test_qualified_id_collision_is_permutation_invariant(order: list[str]) -> None:
    """The same bare ID remains distinct until the namespace also collides."""
    ledgers = tuple(
        fixtures.make_ledger(
            is_local=False, grants=(fixtures.GRANT,), withdrawals=(), namespace=name
        )
        for name in order
    )
    context = fixtures.composition_context(
        allow_local_exceptions=True, target=fixtures.CONTEXT
    )
    result = compose_policy(ledgers, (), context)
    assert len(result.entries) == 3, "Namespace qualification separates equal bare IDs"
    with pytest.raises(ValueError, match="duplicate qualified grant"):
        compose_policy((*ledgers, ledgers[0]), (), context)


def test_prepared_interval_drives_composition() -> None:
    """The typed interval alone supplies the ceiling decision after admission."""
    import datetime as dt
    from unittest import mock

    from jobsworth import composition_core as core

    context = fixtures.composition_context(max_exception_days=7)
    grant = core.PreparedGrant(
        is_local=False, grant=fixtures.GRANT, duration=dt.timedelta(days=7)
    )
    exceeded = dataclasses.replace(
        grant, duration=grant.duration + dt.timedelta(microseconds=1)
    )
    for value, reasons in ((grant, ()), (exceeded, ("lifetime_exceeded",))):
        with mock.patch(
            "jobsworth.policy_values.timestamp", side_effect=AssertionError
        ):
            result = core.compose_prepared({"example:FIX": value}, set(), context)
        assert result.entries[0].grant is fixtures.GRANT, "Original evidence replaced"
        assert result.entries[0].reasons == reasons, "Typed interval ignored"


def test_malformed_direct_grant_fails_before_composition() -> None:
    """A malformed direct grant cannot escape as a wire error or bypass admission."""
    import pytest

    from jobsworth.policy_composition import CompositionError

    grant = dataclasses.replace(fixtures.GRANT, reviewed_at="2026-02-30T00:00:00Z")
    ledger = fixtures.make_ledger(
        namespace="example", is_local=False, grants=(grant,), withdrawals=()
    )
    with pytest.raises(CompositionError, match=CompositionError.INVALID_INTERVAL):
        compose_policy((ledger,), (), fixtures.composition_context())
