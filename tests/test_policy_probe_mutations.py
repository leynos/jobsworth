"""Prove policy acceptance probes reject representative unsafe adapter results.

Every seeded fault retains actual Git evidence and changes only one integration
result, so a failed assertion identifies the policy invariant being protected.
"""

import dataclasses
import datetime as dt
import typing as typ
from unittest import mock

import pytest
import test_policy_interaction_support as support
import test_policy_interactions as probes

from jobsworth import selected_policy

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path


@pytest.mark.parametrize(
    "case",
    [
        (
            probes.test_branch_movement_and_pin_have_distinct_policy_evidence,
            "acquire",
            AssertionError,
            "Live must bind expected commit",
            {"during_read": False},
        ),
        (
            probes.test_warm_cache_cannot_hide_live_resolution_outage,
            "traced_acquisition",
            AssertionError,
            "Live outage must remain incomplete",
            {},
        ),
    ],
    ids=["stale-live-commit", "stale-live-outage"],
)
def test_stale_live_result_is_detected(
    tmp_path: Path,
    case: tuple[
        cabc.Callable[..., None], str, type[BaseException], str, dict[str, bool]
    ],
) -> None:
    """Reject cached success substituted for current live authority evidence."""
    probe, attribute, failure, diagnostic, arguments = case
    fixture = support.active_fixture(tmp_path)
    original = support.acquire(fixture, "live", "main")
    target = support if attribute == "acquire" else probes
    with (
        mock.patch.object(probes, "active_fixture", return_value=fixture),
        mock.patch.object(target, attribute, return_value=original),
        pytest.raises(failure, match=diagnostic),
    ):
        probe(tmp_path, **arguments)


def test_lost_central_denial_is_detected(tmp_path: Path) -> None:
    """Reject an adapter that replaces a selected deny-local control with permission."""
    actual_controls = selected_policy.snapshot_guardrails
    with (
        mock.patch.object(
            selected_policy,
            "snapshot_guardrails",
            side_effect=lambda snapshot: dataclasses.replace(
                actual_controls(snapshot), allow_local_exceptions=True
            ),
        ),
        pytest.raises(AssertionError, match="Selected deny-local control"),
    ):
        probes.test_selected_index_guardrails_disable_only_local_grants(tmp_path)


def test_inclusive_expiry_is_detected(tmp_path: Path) -> None:
    """Reject the single-microsecond extension introduced by inclusive expiry."""
    fixture = support.active_fixture(tmp_path)
    pin = support.retained_pin(fixture, support.acquire(fixture, "live", "main"))
    actual = support.evaluate_lifecycle
    with (
        mock.patch.object(
            support,
            "evaluate_lifecycle",
            side_effect=lambda times, instant: actual(
                times, instant - dt.timedelta(microseconds=1)
            ),
        ),
        pytest.raises(AssertionError, match="Exact expiry"),
    ):
        probes.test_cached_expiry_is_exact_and_independent_of_freshness(
            pin, 0, ("expired",)
        )


def test_lost_group_membership_is_detected(tmp_path: Path) -> None:
    """Dropping the selected groups must break the positive revision witness."""
    case = (
        ('kind = "global"', 'kind = "group"\ngroups = ["products"]'),
        ("github.com/example/product", "github.com/example/other"),
        "scope_unmatched",
    )
    context = selected_policy.CompositionContext
    with (
        mock.patch.object(
            selected_policy,
            "CompositionContext",
            side_effect=lambda scope, _groups, controls: context(scope, (), controls),
        ),
        pytest.raises(AssertionError, match="Original permission must exist"),
    ):
        probes.test_central_control_changes_revoke_only_their_own_permission(
            tmp_path, case
        )
