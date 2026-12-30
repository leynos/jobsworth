"""Verify authority failure independently of supplied package evidence."""

import dataclasses as dc
import datetime as dt
import typing as typ

import pytest
from hypothesis import given as generate
from hypothesis import strategies as st
from pytest_bdd import given, scenario, then, when
from test_selected_policy import pending_selection

from jobsworth.authority_modes import AuthoritySelection
from jobsworth.outcomes import Coverage, Diagnostic, Exit, Observation
from jobsworth.package_evaluation import LocalPolicy
from jobsworth.package_outcomes import PackageBatch, evaluate_batch
from jobsworth.policy import Scope
from tests.composition_support import make_ledger
from tests.package_examples import FACTS, GRANT, NOW, REPOSITORY

if typ.TYPE_CHECKING:
    import pathlib

_LOCAL = AuthoritySelection("local-only", None)
_FAILED = AuthoritySelection("live", None, diagnostic="git-object-unavailable")
_EMPTY = LocalPolicy((), REPOSITORY)
_BATCH = PackageBatch(("packages",), (Observation("packages", Coverage.COMPLETE),), ())


def test_empty_report() -> None:
    """Even a clean report requires successful policy acquisition."""
    assert evaluate_batch(_BATCH, _LOCAL, _EMPTY, NOW).outcome.status is Exit.CLEAR, (
        "Clean observation"
    )
    failed = evaluate_batch(_BATCH, _FAILED, _EMPTY, NOW)
    assert failed.outcome.status is Exit.INCOMPLETE, "Authority omitted"
    assert not failed.decisions, "No local fallback"
    with pytest.raises(ValueError, match="aware instant"):
        evaluate_batch(_BATCH, _FAILED, _EMPTY, NOW.replace(tzinfo=None))


def test_interrupted_withheld() -> None:
    """Keep row gaps without synthesizing decisions during an outage."""
    row = ("other", dc.replace(FACTS, source=None))
    stop = Diagnostic(Exit.INTERRUPTED, "stop")
    batch = dc.replace(_BATCH, rows=(row, row), diagnostics=(stop,))
    result = evaluate_batch(batch, _FAILED, _EMPTY, NOW)
    assert result.outcome.status is Exit.INTERRUPTED, "Interruption wins"
    assert not result.decisions, "No fabricated decisions"
    reasons = [item.reason for item in result.outcome.diagnostics]
    assert sorted(reasons) == sorted([
        "stop",
        "git-object-unavailable",
        "duplicate_coordinate",
        "missing_source",
        "missing_source",
        "unobserved_capability",
        "unobserved_capability",
    ]), "Keep all secondary causes"


_LEDGER = make_ledger(
    (dc.replace(GRANT, scope=Scope("local", (".",), ("cargo-locked-v1",))),),
    namespace="local",
    is_local=True,
)
_POLICY = LocalPolicy((_LEDGER,), REPOSITORY)
_ONE = dc.replace(_BATCH, rows=(("packages", FACTS),))


@pytest.mark.parametrize("batch", [_BATCH, _ONE])
def test_invalid_policy(batch: PackageBatch) -> None:
    """Conflicting ledgers are invalid even on an empty report."""
    duplicate = LocalPolicy((_LEDGER, _LEDGER), REPOSITORY)
    result = evaluate_batch(batch, _LOCAL, duplicate, NOW)
    assert result.outcome.status is Exit.INVALID, "Duplicate policy"
    assert result.batch is batch, "Preserve original evidence"
    assert not result.decisions, "No partial evaluation"


@pytest.mark.parametrize("batch", [_BATCH, _ONE])
def test_pending_policy(tmp_path: pathlib.Path, batch: PackageBatch) -> None:
    """An unpublished revision cannot select local grants."""
    result = evaluate_batch(batch, pending_selection(tmp_path), _POLICY, NOW)
    assert result.outcome.status is Exit.INCOMPLETE, "Pending authority"
    assert result.outcome.diagnostics == (
        Diagnostic(Exit.INCOMPLETE, "publication-pending"),
    ), "Preserve pending reason"
    assert not result.decisions, "No premature grants"


@scenario("features/selected_outcomes.feature", "Expiry survives complete coverage")
def test_expiry() -> None:
    """Observe the transition at the exact boundary."""


@given(
    "a fully observed package accepted before expiry", target_fixture="before_expiry"
)
def before_expiry() -> dt.datetime:
    """Verify the positive control.

    Returns
    -------
    datetime
        The last accepted microsecond before expiry.
    """
    instant = dt.datetime.fromisoformat(GRANT.expires_at) - dt.timedelta(microseconds=1)
    result = evaluate_batch(_ONE, _LOCAL, _POLICY, instant)
    assert result.outcome.status is Exit.CLEAR, "Pre-expiry control"
    assert result.decisions[0][1].is_accepted, "Exact grant required"
    return instant


@when("the grant expires", target_fixture="status")
def at_expiry(before_expiry: dt.datetime) -> Exit:
    """Evaluate the same facts at expiry.

    Returns
    -------
    Exit
        The status at the first unauthorized instant.
    """
    expiry = before_expiry + dt.timedelta(microseconds=1)
    return evaluate_batch(_ONE, _LOCAL, _POLICY, expiry).outcome.status


@then("the package blocks the audit")
def blocks(status: Exit) -> None:
    """Require the blocking status specifically."""
    assert status is Exit.BLOCKING, "Exclusive expiry"


@generate(st.permutations((0, 1, 2)))
def test_permutations(order: list[int]) -> None:
    """The summary is independent of evidence order."""
    rows = (
        FACTS,
        dc.replace(FACTS, pointer="/1", target_path="other"),
        dc.replace(FACTS, source=None),
    )
    batch = dc.replace(_BATCH, rows=tuple(("packages", rows[i]) for i in order))
    result = evaluate_batch(batch, _LOCAL, _POLICY, NOW)
    assert result.outcome.status is Exit.INCOMPLETE, "Missing source remains incomplete"
    assert [decision.is_accepted for _, decision in result.decisions] == [
        i == 0 for i in order
    ], "Use each occurrence scope"
    assert [d.reason for d in result.outcome.diagnostics] == [
        "unaccepted",
        "unaccepted",
        "duplicate_coordinate",
        "missing_source",
    ], "Canonical diagnostic order"


def test_partial_coverage() -> None:
    """An exact grant cannot repair incomplete coverage."""
    batch = dc.replace(_ONE, observations=(Observation("packages", Coverage.PARTIAL),))
    result = evaluate_batch(batch, _LOCAL, _POLICY, NOW)
    assert result.decisions[0][1].is_accepted, "Acceptance control"
    assert result.outcome.status is Exit.INCOMPLETE, "Partial observation survives"


def test_empty_policy_blocks_observed_occurrence() -> None:
    """A valid empty policy cannot silently discard a complete package row."""
    result = evaluate_batch(_ONE, _LOCAL, _EMPTY, NOW)
    assert result.outcome.status is Exit.BLOCKING, "This is a finding, not an outage"
    assert result.outcome.diagnostics == (
        Diagnostic(Exit.BLOCKING, "unaccepted", "packages"),
    ), "Report exactly one blocking occurrence"
    ((key, decision),) = result.decisions
    assert key == "packages", "Preserve the observed capability"
    assert decision.occurrence is FACTS, "Retain the occurrence"
    assert decision.is_complete, "Complete evidence"
    assert not decision.is_accepted, "No grant applies"
    assert not decision.assessments, "No grants were supplied"
