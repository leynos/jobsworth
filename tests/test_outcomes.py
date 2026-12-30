"""Independent oracles for the ordered exit contract and coverage inventory."""

import itertools
from collections import Counter

import hypothesis
import pytest
from hypothesis import strategies as st
from pytest_bdd import given as given_step
from pytest_bdd import scenario, then, when

from jobsworth.outcomes import (
    Coverage,
    Diagnostic,
    Exit,
    Observation,
    Outcome,
    summarize,
)

_COMPLETE = Observation("live", Coverage.COMPLETE)
_INTERRUPTED = Diagnostic(Exit.INTERRUPTED, "signal")
_BLOCKING = Diagnostic(Exit.BLOCKING, "blocked")
_PARTIAL = Observation("live", Coverage.PARTIAL)


@pytest.mark.parametrize("flags", list(itertools.product((True, False), repeat=5)))
def test_precedence(flags: tuple[bool, ...]) -> None:
    """Compare every subset with the design's first-applicable priority list."""
    codes = (130, 4, 3, 2, 1)
    selected = [code for code, flag in zip(codes, flags, strict=True) if flag]
    problems = tuple(Diagnostic(Exit(code), str(code)) for code in reversed(selected))
    result = summarize(("live",), (_COMPLETE,), problems)
    assert result.status == next(iter(selected), 0), "Wrong precedence"
    assert Counter(result.diagnostics) == Counter(problems), (
        "Diagnostic multiset changed"
    )


@pytest.mark.parametrize(
    ("required", "observations", "reason"),
    [
        ((), (), "empty_inventory"),
        (("live",), (), "missing"),
        (("live", "live"), (_COMPLETE,), "duplicate_requirement"),
        (("live",), (_COMPLETE, _COMPLETE), "duplicate_observation"),
        (("live",), (_COMPLETE, Observation("other", Coverage.COMPLETE)), "unexpected"),
        ((" ",), (Observation(" ", Coverage.COMPLETE),), "empty_key"),
        (("live",), (_PARTIAL,), "partial"),
        (("live",), (Observation("live", Coverage.FAILED),), "failed"),
    ],
)
def test_incomplete(
    required: tuple[str, ...], observations: tuple[Observation, ...], reason: str
) -> None:
    """Require a specific reason even when another error masks the exit."""
    result = summarize(required, observations, (_BLOCKING,))
    assert result.status is Exit.INCOMPLETE, "Incomplete inventory passed"
    assert reason in {item.reason for item in result.diagnostics}, (
        "Missing coverage reason"
    )
    interrupted = summarize(required, observations, (_BLOCKING, _INTERRUPTED))
    assert interrupted.status is Exit.INTERRUPTED, "Interruption lost priority"
    assert interrupted.diagnostics == (*result.diagnostics, _INTERRUPTED), (
        "Interruption erased diagnostics"
    )


_REQUIRED = ("live", "graph")
_OBSERVED = (_COMPLETE, Observation("graph", Coverage.COMPLETE))
_PROBLEMS = (_BLOCKING, _INTERRUPTED, _BLOCKING)


@hypothesis.given(
    st.permutations(_REQUIRED), st.permutations(_OBSERVED), st.permutations(_PROBLEMS)
)
def test_permutations(
    required: list[str], observations: list[Observation], problems: list[Diagnostic]
) -> None:
    """Permutations preserve duplicate diagnostics and the complete summary."""
    result = summarize(tuple(required), tuple(observations), tuple(problems))
    assert result == summarize(_REQUIRED, _OBSERVED, _PROBLEMS), (
        "Ordering changed result"
    )
    assert Counter(result.diagnostics) == Counter(_PROBLEMS), (
        "Duplicate diagnostic lost"
    )
    assert Counter(result.observations) == Counter(_OBSERVED), "Observation changed"


@scenario(
    "features/outcomes.feature",
    "Interruption wins without hiding partial coverage or findings",
)
def test_interrupted() -> None:
    """Exercise the simultaneous failure contract."""


@given_step(
    "a partial required capability and a blocking finding", target_fixture="initial"
)
def initial_result() -> Outcome:
    """Establish incomplete status before interruption.

    Returns
    -------
    Outcome
        Partial result with a blocking finding.
    """
    return summarize(("live",), (_PARTIAL,), (_BLOCKING,))


@when("the evaluation is interrupted", target_fixture="final_result")
def interrupt(initial: Outcome) -> Outcome:
    """Add the interruption to the reported finding.

    Returns
    -------
    Outcome
        Interrupted result with both earlier causes.
    """
    assert initial.status is Exit.INCOMPLETE, "Expected incomplete status"
    return summarize(("live",), initial.observations, (_BLOCKING, _INTERRUPTED))


@then("status 130 retains the finding and the coverage gap")
def check_interruption(final_result: Outcome) -> None:
    """Check all independent reasons."""
    assert final_result.status == 130, "Expected interruption"
    assert final_result.diagnostics == (
        _BLOCKING,
        Diagnostic(Exit.INCOMPLETE, "partial", "live"),
        _INTERRUPTED,
    ), "Missing secondary reasons"
