"""Exercise the evaluator and status boundary together."""

import dataclasses
import datetime as dt

import pytest
from hypothesis import given as generate
from hypothesis import strategies as st
from pytest_bdd import given, scenario, then, when

from jobsworth.outcomes import Coverage, Diagnostic, Exit, Observation, Outcome
from jobsworth.package_evaluation import evaluate_package
from jobsworth.package_outcomes import PackageRow, summarize_packages
from tests.package_examples import CENTRAL, FACTS, NOW, POLICY

_KEYS = ("packages",)
_SEEN = (Observation("packages", Coverage.COMPLETE),)
_ALLOWED = evaluate_package(FACTS, POLICY, NOW)
_DENIED = evaluate_package(
    dataclasses.replace(FACTS, pointer="/2", version="9.9.9"), POLICY, NOW
)
_UNKNOWN = evaluate_package(
    dataclasses.replace(FACTS, source=None, pointer="private"), POLICY, NOW
)
_ROWS = (("packages", _ALLOWED), ("packages", _DENIED), ("packages", _UNKNOWN))


@scenario(
    "features/package_outcomes.feature",
    "An accepted package cannot replace missing coverage",
)
def test_independence() -> None:
    """Keep the original missing capability."""


@given("a package with an exact grant")
def exact_grant() -> None:
    """Confirm the positive control."""
    assert _ALLOWED.is_accepted, "Fixture must authorize"


@when("another required observation is missing", target_fixture="summary")
def missing_authority() -> Outcome:
    """Summarize an unobserved authority.

    Returns
    -------
    Outcome
        An incomplete result with one capability missing.
    """
    return summarize_packages((*_KEYS, "authority"), _SEEN, _ROWS[:1])


@then("coverage remains incomplete without a blocking finding")
def incomplete(summary: Outcome) -> None:
    """Identify the single missing capability."""
    gap = Diagnostic(Exit.INCOMPLETE, "missing", "authority")
    assert summary.diagnostics == (gap,), "Preserve authority gap"


def test_clear() -> None:
    """Zero and accepted findings can both be clear."""
    exact_grant()
    for rows in ((), _ROWS[:1]):
        result = summarize_packages(_KEYS, _SEEN, rows)
        assert result.status == Exit.CLEAR, "Complete coverage"
    empty = summarize_packages((), (), ())
    assert empty.status == Exit.INCOMPLETE, "Empty requirements"


def test_blocking() -> None:
    """Retain a blocking occurrence alongside a match."""
    result = summarize_packages(_KEYS, _SEEN, _ROWS[:2])
    assert result.status == Exit.BLOCKING, "Changed version"


@generate(st.permutations(_ROWS))
def test_gaps(order: list[PackageRow]) -> None:
    """An incomplete occurrence is independently blocking."""
    result = summarize_packages(_KEYS, _SEEN, tuple(order))
    assert result == summarize_packages(_KEYS, _SEEN, _ROWS), "Order independence"
    assert result.status == Exit.INCOMPLETE, "Evidence outranks findings"
    reasons = [item.reason for item in result.diagnostics]
    expected = ["unaccepted", "unaccepted", "invalid_pointer", "missing_source"]
    assert reasons == expected, "Keep all causes"
    assert "private" not in repr(result), "Hide malformed pointer"


@pytest.mark.parametrize("higher", [Exit.INVALID, Exit.INTERNAL, Exit.INTERRUPTED])
def test_precedence(higher: Exit) -> None:
    """Preserve higher priority failures."""
    failure = Diagnostic(higher, "external")
    result = summarize_packages(_KEYS, _SEEN, _ROWS, (failure,))
    assert result.status == higher, "Preserve precedence"
    assert failure in result.diagnostics, "Preserve external cause"


def test_binding() -> None:
    """Reject orphan, repeated and inconsistent observations."""
    later = evaluate_package(FACTS, POLICY, NOW + dt.timedelta(seconds=1))
    rows = (_ROWS[0], ("packages", later), ("other", _ALLOWED))
    result = summarize_packages(_KEYS, _SEEN, rows)
    expected = {
        "duplicate_coordinate",
        "mixed_instants",
        "unobserved_capability",
    }
    actual = {item.reason for item in result.diagnostics}
    assert actual == expected, "Report all binding failures"


def test_overlap() -> None:
    """Independent overlapping matches cannot erase an authority gap."""
    alternate = dataclasses.replace(CENTRAL, namespace="alternate")
    inputs = dataclasses.replace(POLICY, central=(CENTRAL, alternate))
    decision = evaluate_package(FACTS, inputs, NOW)
    assert sum(entry.is_match for entry in decision.assessments) == 2, "Both match"
    unknown = dataclasses.replace(decision, evidence_gaps=("scope_unknown",))
    result = summarize_packages(_KEYS, _SEEN, (("packages", unknown),))
    gap = Diagnostic(Exit.INCOMPLETE, "scope_unknown", "packages")
    assert result.diagnostics == (gap,), "Keep authority gap"


def test_all_failures_together() -> None:
    """An interruption wins without hiding simultaneous lower-priority causes."""
    supplied = (
        Diagnostic(Exit.INTERRUPTED, "cancelled"),
        Diagnostic(Exit.INTERNAL, "unexpected_error"),
        Diagnostic(Exit.INVALID, "invalid_configuration"),
    )
    result = summarize_packages(_KEYS, _SEEN, _ROWS, supplied)
    blocked = Diagnostic(Exit.BLOCKING, "unaccepted", "packages")
    expected = (
        blocked,
        blocked,
        Diagnostic(Exit.INCOMPLETE, "invalid_pointer", "packages"),
        Diagnostic(Exit.INCOMPLETE, "missing_source", "packages"),
        *reversed(supplied),
    )
    assert result.status == Exit.INTERRUPTED, "Interruption outranks every failure"
    assert result.diagnostics == expected, "Preserve all five statuses and duplicates"


def test_absent_pointer() -> None:
    """An otherwise exact grant cannot compensate for a missing pointer."""
    occurrence = dataclasses.replace(FACTS, pointer=None)
    decision = evaluate_package(occurrence, POLICY, NOW)
    assert decision.evidence_gaps == ("invalid_pointer",), "Only the pointer is absent"
    result = summarize_packages(_KEYS, _SEEN, (("packages", decision),))
    expected = (
        Diagnostic(Exit.BLOCKING, "unaccepted", "packages"),
        Diagnostic(Exit.INCOMPLETE, "invalid_pointer", "packages"),
    )
    assert result.status == Exit.INCOMPLETE, "Missing evidence outranks rejection"
    assert result.diagnostics == expected, "Keep the rejection and evidence gap"
