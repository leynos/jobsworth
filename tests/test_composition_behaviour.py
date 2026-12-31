"""BDD examples of exact withdrawals and explicit local permission.

Scenarios call the composition service with existing immutable policy records.
"""

import dataclasses
import importlib.util
import typing as typ

import pytest
import pytest_bdd as bdd
from hypothesis import given
from hypothesis import strategies as st
from pytest_bdd import given as given_step

from jobsworth.policy import Ledger, Scope
from jobsworth.policy_composition import CompositionResult, compose_policy
from tests import composition_support as fixtures
from tests.guide_examples import example

if typ.TYPE_CHECKING:
    from pathlib import Path

    from jobsworth.authority_types import AuthoritySnapshot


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


@given(
    days=st.integers(1, 100_000),
    other=st.one_of(st.none(), st.integers(min_value=1)),
    offset=st.integers(-840, 840),
    delta=st.one_of(
        st.sampled_from([-1, 0, 1]), st.integers(-86_399_999_999, 86_399_999_999)
    ),
)
def test_lifetime_limits_match_elapsed_microseconds(
    days: int, other: int | None, offset: int, delta: int
) -> None:
    """Compare both origins with integer elapsed time across offset changes."""
    import datetime as dt

    day_us = 86_400_000_000
    elapsed = days * day_us + delta

    start = dt.datetime(2027, 1, 1, tzinfo=dt.UTC)
    end = start + dt.timedelta(microseconds=elapsed)
    reviewed = start.astimezone(dt.timezone(dt.timedelta(minutes=offset))).isoformat()
    expiry = end.astimezone(dt.timezone(dt.timedelta(minutes=-offset))).isoformat()
    central, local = (
        dataclasses.replace(grant, reviewed_at=reviewed, expires_at=expiry)
        for grant in (fixtures.GRANT, fixtures.LOCAL_LEDGER.grants[0])
    )
    for shared_cap, local_cap in ((days, other), (other, days)):
        result = compose_policy(
            (fixtures.make_ledger((central,)),),
            (dataclasses.replace(fixtures.LOCAL_LEDGER, grants=(local,)),),
            fixtures.composition_context(
                max_exception_days=shared_cap, max_local_exception_days=local_cap
            ),
        )
        expected = tuple(
            ("lifetime_exceeded",) if cap is not None and elapsed > cap * day_us else ()
            for cap in (shared_cap, local_cap)
        )
        assert tuple(entry.reasons for entry in result.entries) == expected, (
            "Each origin must compare the exact elapsed time against its own ceiling"
        )


def published_result(tmp_path: Path, snapshot: AuthoritySnapshot) -> CompositionResult:
    """Run the unchanged guide program against one acquired snapshot.

    Returns
    -------
    CompositionResult
        The value bound by the published example.
    """
    script = tmp_path / "composition.py"
    script.write_text(example("compose-policy"), encoding="utf-8")
    (local,) = local_grant()
    spec = importlib.util.spec_from_file_location("composition", script)
    assert spec is not None, "No module specification for the guide"
    assert spec.loader is not None, "No loader for the guide"
    module = importlib.util.module_from_spec(spec)
    vars(module).update(snapshot=snapshot, local_ledger=local)
    spec.loader.exec_module(module)
    return module.result


@pytest.mark.parametrize("allow_local", [True, False])
def test_published_composition(tmp_path: Path, *, allow_local: bool) -> None:
    """The published example preserves the permission in the acquired index."""
    snapshot = fixtures.acquired_snapshot(allow_local=allow_local)
    (entry,) = published_result(tmp_path, snapshot).entries
    assert entry.qualified_id == "local:FIX", "The local identity changed"
    expected = () if allow_local else ("local_disabled",)
    assert entry.reasons == expected, "The guide lost the central guardrail"


def test_published_composition_reads_central_grants(tmp_path: Path) -> None:
    """The published example decodes a central grant from the same snapshot."""
    snapshot = fixtures.acquired_snapshot(second_ledger=fixtures.CENTRAL_GRANT)
    entries = {
        entry.qualified_id: entry.reasons
        for entry in published_result(tmp_path, snapshot).entries
    }
    # The guide's repository is outside the group and the grant spans 31 days.
    assert entries == {
        "central:FIXTURE": ("scope_unmatched", "lifetime_exceeded"),
        "local:FIX": (),
    }, "The guide lost a central grant, its group or its ceiling"
