"""Check the normalized configuration adapter in ``jobsworth.check_coverage``.

Notes
-----
``tests/features/check_coverage.feature`` exercises execution and skip scenarios.
Unit examples check exact diagnostics, evidence retention and invalid pointers.
Properties verify permutations, the completeness criterion and path admission.
"""

import dataclasses as dc

import pytest
from hypothesis import example
from hypothesis import given as generated
from hypothesis import strategies as st
from pytest_bdd import given, parsers, scenarios, then, when

from jobsworth.check_coverage import (
    CheckPair,
    CheckRecord,
    CheckResult,
    reconcile_checks,
)
from jobsworth.outcomes import Coverage, Exit

_MAIN = CheckPair("main.tf", "checkov:CKV_A")
_OTHER = CheckPair("other.tf", _MAIN.rule)
_PASS = CheckRecord(_MAIN, "passed", "/passed/0")
_FAIL = CheckRecord(_OTHER, "failed", "/failed/0")

scenarios("features/check_coverage.feature")


@given("a required configuration check", target_fixture="selected")
def required_check() -> CheckPair:
    """Supply one pair.

    Returns
    -------
    CheckPair
        The selected check.
    """
    return _MAIN


@when(parsers.parse("its recorded outcome is {state}"), target_fixture="result")
def observe_check(selected: CheckPair, state: str) -> CheckResult:
    """Record one observation.

    Returns
    -------
    CheckResult
        Reconciled evidence.
    """
    record = CheckRecord(selected, state, f"/{state}/0")
    return reconcile_checks((selected,), (record,))


@then(parsers.parse("its execution coverage is {coverage}"))
def assert_coverage(result: CheckResult, coverage: str) -> None:
    """Distinguish a failed finding from an unevaluated check."""
    expected = Coverage(coverage)
    assert result.coverage.observations[0].state == expected, "bad state"
    expected_status = Exit.CLEAR if expected == Coverage.COMPLETE else Exit.INCOMPLETE
    assert result.coverage.status == expected_status, "bad status"


@pytest.mark.parametrize(
    ("expected", "records", "reason"),
    [
        ((), (), "empty_inventory"),
        ((_MAIN,), (), "missing"),
        ((_MAIN, _MAIN), (_PASS,), "duplicate_requirement"),
        ((_MAIN,), (_PASS, _PASS), "duplicate_observation"),
        ((_MAIN,), (_PASS, dc.replace(_FAIL, pair=_MAIN)), "duplicate_observation"),
        ((_MAIN,), (_PASS, _FAIL), "unexpected"),
        (
            (_MAIN, _OTHER),
            (_PASS, dc.replace(_FAIL, pointer=_PASS.pointer)),
            "duplicate_pointer",
        ),
        ((_MAIN,), (dc.replace(_PASS, outcome="skipped"),), "skipped"),
        ((_MAIN,), (dc.replace(_PASS, outcome="unrecognized"),), "unknown_outcome"),
        (
            (_MAIN,),
            (CheckRecord(CheckPair("main.tf", ""), "parsing_error", "/errors/1"),),
            "parsing_error",
        ),
    ],
)
def test_incomplete(
    expected: tuple[CheckPair, ...], records: tuple[CheckRecord, ...], reason: str
) -> None:
    """Every discrepancy survives alongside the complete original evidence."""
    result = reconcile_checks(expected, records)
    assert result.coverage.status == Exit.INCOMPLETE, "missed gap"
    reasons = {item.reason for item in result.coverage.diagnostics}
    assert reason in reasons, "missing reason"
    assert result.records == tuple(sorted(records)), "lost records"
    assert result.expected == tuple(sorted(expected)), "lost pairs"


@pytest.mark.parametrize("pointer", ["", "passed/0", "/x~", "/x~2", "#/passed/0"])
def test_invalid_pointer(pointer: str) -> None:
    """Unusable pointers survive as evidence without establishing coverage."""
    record = dc.replace(_PASS, pointer=pointer)
    result = reconcile_checks((_MAIN,), (record,))
    assert result.records == (record,), "changed pointer"
    assert result.coverage.status == Exit.INCOMPLETE, "accepted pointer"
    reasons = {item.reason for item in result.coverage.diagnostics}
    assert "invalid_pointer" in reasons, "missing reason"


@pytest.mark.parametrize(
    "pair",
    [
        CheckPair("", _MAIN.rule),
        CheckPair("main.tf ", _MAIN.rule),
        CheckPair(" main.tf", _MAIN.rule),
        CheckPair("a\x7fb", _MAIN.rule),
        CheckPair("dir/ ../main.tf", _MAIN.rule),
        CheckPair("C:main.tf", _MAIN.rule),
        CheckPair("main.tf", "checkov:CKV_A!"),
        CheckPair("../main.tf", _MAIN.rule),
        CheckPair("/main.tf", _MAIN.rule),
        CheckPair("a//b", _MAIN.rule),
        CheckPair("a\\b", _MAIN.rule),
        CheckPair("main.tf", "checkov:"),
        CheckPair("main.tf", "CKV_A"),
    ],
)
def test_invalid_pair(pair: CheckPair) -> None:
    """Identical malformed keys on both sides cannot establish execution."""
    _assert_invalid_pair(pair)


def _aligned_result(pair: CheckPair) -> CheckResult:
    """Supply the same pair on both sides of reconciliation.

    Returns
    -------
    CheckResult
        A malformed path remains incomplete despite exact agreement.
    """
    return reconcile_checks((pair,), (dc.replace(_PASS, pair=pair),))


def _assert_invalid_pair(pair: CheckPair) -> None:
    """Check that the inventory retains its malformed coordinate diagnostic."""
    result = _aligned_result(pair)
    assert result.coverage.status == Exit.INCOMPLETE, "accepted pair"
    reasons = {item.reason for item in result.coverage.diagnostics}
    assert "invalid_pair" in reasons, "missing reason"


def test_complete_relation() -> None:
    """A distinct execution per pair suffices even if a finding exists."""
    escaped = dc.replace(_FAIL, pointer="/~0path~1/0")
    result = reconcile_checks((_OTHER, required_check()), (escaped, _PASS))
    assert result.coverage.status == Exit.CLEAR, "rejected execution"
    assert result.records == (_PASS, escaped), "lost failure"
    assert result.pairs == (_MAIN, _OTHER), "bad index"


_EXPECTED = (_MAIN, _OTHER, _OTHER)
_RECORDS = (_FAIL, _PASS, _PASS, dc.replace(_FAIL, outcome="skipped"))


@generated(st.permutations(_EXPECTED), st.permutations(_RECORDS))
def test_permutations(expected: list[CheckPair], records: list[CheckRecord]) -> None:
    """The complete result is invariant under independent input permutations."""
    assert reconcile_checks(tuple(expected), tuple(records)) == reconcile_checks(
        _EXPECTED, _RECORDS
    ), "order mattered"


def test_shared_pointer_diagnostics() -> None:
    """Every affected key receives exactly one reason per evidence gap."""
    shared = dc.replace(_FAIL, pointer=_PASS.pointer)
    result = reconcile_checks((_MAIN, _OTHER), (_PASS, shared))
    actual = tuple((item.reason, item.key) for item in result.coverage.diagnostics)
    expected = (
        ("duplicate_pointer", "check:0"),
        ("duplicate_pointer", "check:1"),
        ("partial", "check:0"),
        ("partial", "check:1"),
    )
    assert actual == expected, "shared pointer diagnostic distribution changed"


def test_ruleless_parser_diagnostics() -> None:
    """A missing rule preserves both the parser error and the identity gap."""
    error = CheckRecord(CheckPair("main.tf", ""), "parsing_error", "/errors/1")
    result = reconcile_checks((_MAIN,), (error,))
    actual = tuple((item.reason, item.key) for item in result.coverage.diagnostics)
    expected = (
        ("invalid_pair", "check:0"),
        ("missing", "check:1"),
        ("parsing_error", "check:0"),
        ("partial", "check:0"),
        ("unexpected", "check:0"),
    )
    assert actual == expected, "parser evidence lost a coordinate or reason"


_BAD = CheckPair("../main.tf", _MAIN.rule)
_PAIRS = st.sampled_from((_MAIN, _OTHER, _BAD))
_LOCATIONS = (_PASS.pointer, _FAIL.pointer, "/0", "/1", "/a~0b", "/a~1b")
_OBSERVED = st.builds(
    CheckRecord,
    pair=_PAIRS,
    outcome=st.sampled_from(("passed", "failed", "skipped", "parsing_error", "other")),
    pointer=st.sampled_from((*_LOCATIONS, "", "/~2", "relative")),
)


@generated(
    expected=st.lists(_PAIRS, max_size=4),
    records=st.lists(_OBSERVED, max_size=4),
)
@example(expected=[_MAIN, _OTHER], records=[_FAIL, _PASS])
def test_complete_iff_bijection(
    expected: list[CheckPair], records: list[CheckRecord]
) -> None:
    """Compare coverage to an independent finite matching oracle."""
    observed = [record.pair for record in records]
    matched = sorted(expected) == sorted(observed)
    distinct = len(set(expected)) == len(expected)
    unique = len({record.pointer for record in records}) == len(records)
    usable = all(
        item.outcome in {"passed", "failed"} and item.pointer in _LOCATIONS
        for item in records
    )
    complete = all((expected, _BAD not in expected, matched, distinct, usable, unique))
    status = Exit.CLEAR if complete else Exit.INCOMPLETE
    result = reconcile_checks(tuple(expected), tuple(records))
    assert result.coverage.status == status, "inventory matching disagrees"


@generated(st.text(alphabet="abcXYZ012_", min_size=1, max_size=20))
def test_path_admission(segment: str) -> None:
    """Each path perturbation must change an otherwise complete result."""
    valid = f"{segment}/main.tf"
    invalid = (
        f"{segment}:main.tf",
        f"{segment}\\main.tf",
        f"{segment}//main.tf",
        f"{segment}/../main.tf",
        f"{segment}/ . /main.tf",
        f" {valid}",
        f"{valid} ",
    )
    for path in (valid, *invalid):
        pair = CheckPair(path, _MAIN.rule)
        result = _aligned_result(pair)
        status = Exit.CLEAR if path == valid else Exit.INCOMPLETE
        assert result.coverage.status == status, "path admission disagrees"


@pytest.mark.parametrize(
    "path",
    [
        "module/./main.tf",
        "module/main.tf/",
        "module//main.tf",
        "module/ .. /main.tf",
        "module/   /main.tf",
        "module/part:one/main.tf",
    ],
)
def test_exact_component_rejection(path: str) -> None:
    """Canonical validation must precede any normalization by pathlib."""
    _assert_invalid_pair(CheckPair(path, _MAIN.rule))


@pytest.mark.parametrize("path", ["module/.cache/main.tf", "module/..name/main.tf"])
def test_literal_component(path: str) -> None:
    """A dot prefix alone does not make an otherwise canonical name traversal."""
    pair = CheckPair(path, _MAIN.rule)
    result = _aligned_result(pair)
    assert result.coverage.status == Exit.CLEAR, "Literal component rejected"
    assert result.pairs == (pair,), "Canonical name changed"
