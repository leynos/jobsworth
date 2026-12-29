"""Finite interaction checks for supplied package and coverage evidence."""

import dataclasses
import datetime as dt
import itertools
from collections import Counter

import pytest
from pytest_bdd import given, parsers, scenario, then, when

from jobsworth.outcomes import Coverage, Diagnostic, Exit, Observation, Outcome
from jobsworth.package_evaluation import (
    PackageDecision,
    PackagePolicy,
    evaluate_package,
)
from jobsworth.package_outcomes import summarize_packages
from tests.composition_support import make_ledger
from tests.package_examples import CENTRAL, FACTS, GRANT, POLICY

_EXPIRY = dt.datetime.fromisoformat("2026-12-02T00:00:00+00:00")
_OTHER = make_ledger(
    (dataclasses.replace(GRANT, expires_at="2026-12-03T00:00:00Z"),),
    namespace="alternate",
)
_WITHDRAWAL = make_ledger(
    (), namespace="local", is_local=True, withdrawals=("alternate:FIX",)
)
_KEYS = ("packages", "authority")
_SOURCES = {"exact": FACTS.source, "changed": f"{FACTS.source}x", "absent": None}
_ALTERNATIVES = ("absent", "active", "withdrawn")
_OFFSETS = (-1, 0, 1)
_PACKAGES = (Coverage.COMPLETE, Coverage.PARTIAL)
_AUTHORITY = (Coverage.COMPLETE, Coverage.FAILED)


@dataclasses.dataclass(frozen=True, slots=True)
class Case:
    """One labelled interaction, independent of evaluated results."""

    offset: int
    alternative: str
    source: str
    packages: Coverage
    authority: Coverage

    def policy(self) -> PackagePolicy:
        """Supply the alternate and optional named withdrawal.

        Returns
        -------
        PackagePolicy
            Two ledgers for an active alternate.
        """
        central = (CENTRAL,) if self.alternative == "absent" else (CENTRAL, _OTHER)
        local = (_WITHDRAWAL,) if self.alternative == "withdrawn" else ()
        return dataclasses.replace(POLICY, central=central, local=local)

    def matches(self) -> set[str]:
        """Select eligible IDs directly from the independent truth table.

        Returns
        -------
        set[str]
            For example, no IDs for a changed source.
        """
        if self.source != "exact":
            return set()
        expected = {"central:FIX"} if self.offset == -1 else set()
        if self.alternative == "active":
            expected.add("alternate:FIX")
        return expected

    def reasons(self) -> dict[str, tuple[str, ...]]:
        """Keep all causes, including simultaneous withdrawal and mismatch.

        Returns
        -------
        dict[str, tuple[str, ...]]
            Ordered reasons by qualified ID.
        """
        source = {
            "exact": (),
            "changed": ("source_mismatch",),
            "absent": ("missing_source",),
        }[self.source]
        expiry = () if self.offset == -1 else ("expired",)
        reasons = {"central:FIX": expiry + source}
        if self.alternative != "absent":
            disabled = ("withdrawn",) if self.alternative == "withdrawn" else ()
            reasons["alternate:FIX"] = disabled + source
        return reasons

    def diagnostics(self) -> tuple[Diagnostic, ...]:
        """List independent causes in the canonical reporting order.

        Returns
        -------
        tuple[Diagnostic, ...]
            One entry per independent failure.
        """
        expected = []
        if not self.matches():
            expected.append(Diagnostic(Exit.BLOCKING, "unaccepted", "packages"))
        if self.authority == Coverage.FAILED:
            expected.append(Diagnostic(Exit.INCOMPLETE, "failed", "authority"))
        if self.source == "absent":
            expected.append(Diagnostic(Exit.INCOMPLETE, "missing_source", "packages"))
        if self.packages == Coverage.PARTIAL:
            expected.append(Diagnostic(Exit.INCOMPLETE, "partial", "packages"))
        return tuple(expected)

    def status(self) -> Exit:
        """Give missing evidence precedence over blocking.

        Returns
        -------
        Exit
            For example, incomplete on authority failure.
        """
        incomplete = (
            self.packages == Coverage.PARTIAL or self.authority == Coverage.FAILED
        )
        if self.source == "absent" or incomplete:
            return Exit.INCOMPLETE
        return Exit.CLEAR if self.matches() else Exit.BLOCKING


_CASES = tuple(
    itertools.starmap(
        Case,
        itertools.product(_OFFSETS, _ALTERNATIVES, _SOURCES, _PACKAGES, _AUTHORITY),
    )
)


def _check_decision(case: Case) -> PackageDecision:
    """Verify all assessments before summarizing independent coverage.

    Returns
    -------
    PackageDecision
        The evaluated occurrence with all original reasons.
    """
    instant = _EXPIRY + dt.timedelta(microseconds=case.offset)
    facts = dataclasses.replace(FACTS, source=_SOURCES[case.source])
    policy = case.policy()
    decision = evaluate_package(facts, policy, instant)
    reverse = dataclasses.replace(policy, central=policy.central[::-1])
    assert decision == evaluate_package(facts, reverse, instant), "Ledger order"
    matched = {a.entry.qualified_id for a in decision.assessments if a.is_match}
    assert matched == case.matches(), "Exact match identities"
    assert decision.is_accepted == bool(case.matches()), "Occurrence acceptance"
    expected = tuple(sorted(case.reasons().items()))
    actual = tuple((a.entry.qualified_id, a.reasons) for a in decision.assessments)
    assert actual == expected, "One ordered explanation per grant"
    gaps = ("missing_source",) if case.source == "absent" else ()
    assert decision.evidence_gaps == gaps, "Missing identity remains unknown"
    return decision


def _check_case(case: Case) -> Outcome:
    """Compare a real decision and its summary with both independent oracles.

    Returns
    -------
    Outcome
        The full canonical summary for this case.
    """
    decision = _check_decision(case)
    observed = (
        Observation("authority", case.authority),
        Observation("packages", case.packages),
    )
    rows = (("packages", decision),)
    result = summarize_packages(_KEYS, observed, rows)
    assert result == summarize_packages(_KEYS[::-1], observed[::-1], rows), "Replay"
    assert result.observations == observed, "Both capabilities survive"
    assert result.diagnostics == case.diagnostics(), "Exact diagnostic sequence"
    assert result.status == case.status(), "Coverage precedence"
    return result


@pytest.mark.parametrize("case", _CASES, ids=str)
def test_interaction(case: Case) -> None:
    """Each point in the product has its own reproducible failure witness."""
    _check_case(case)


def test_matrix_totals() -> None:
    """Anchor cardinalities independently of per-case expectations."""
    assert len(set(_CASES)) == 108, "Every combination occurs"
    for axis in dataclasses.fields(Case):
        counts = Counter(getattr(case, axis.name) for case in _CASES)
        expected = [54, 54] if axis.name in _KEYS else [36, 36, 36]
        assert sorted(counts.values()) == expected, f"Partition for {axis.name}"
    results = [_check_case(case) for case in _CASES]
    exits = Counter(result.status for result in results)
    assert exits == {Exit.CLEAR: 5, Exit.BLOCKING: 13, Exit.INCOMPLETE: 90}, (
        "Exit totals"
    )
    reasons = Counter(d.reason for result in results for d in result.diagnostics)
    expected_counts = {
        "failed": 54,
        "partial": 54,
        "missing_source": 36,
        "unaccepted": 88,
    }
    assert reasons == expected_counts, "Independent diagnostic totals"


def test_empty_source_is_unknown() -> None:
    """An empty source supplies no more evidence than a missing one."""
    case = dataclasses.replace(matching_pair(), source="absent")
    expected = _check_case(case)
    instant = _EXPIRY - dt.timedelta(microseconds=1)
    decision = evaluate_package(
        dataclasses.replace(FACTS, source=""), case.policy(), instant
    )
    rows = (("packages", decision),)
    assert summarize_packages(_KEYS, expected.observations, rows) == expected, (
        "Empty identity"
    )


@scenario("package_matrix.feature", "An alternate grant survives the first expiry")
def test_alternate_at_expiry() -> None:
    """An active alternate cannot cure two independent gaps."""


@given(
    "two matching package grants with distinct expiry instants", target_fixture="pair"
)
def matching_pair() -> Case:
    """Require both grants to match before advancing time.

    Returns
    -------
    Case
        The positive control immediately before expiry.
    """
    case = Case(-1, "active", "exact", Coverage.COMPLETE, Coverage.COMPLETE)
    assert len(_check_decision(case).assessments) == 2, "Overlapping grants"
    return case


@when(
    parsers.parse("the first expires with {evidence} evidence"),
    target_fixture="boundary",
)
def at_boundary(pair: Case, evidence: str) -> Case:
    """Move to the exclusive boundary with independent coverage.

    Returns
    -------
    Case
        The same package at the first expiry.
    """
    packages, authority = {
        "complete": (Coverage.COMPLETE, Coverage.COMPLETE),
        "incomplete": (Coverage.PARTIAL, Coverage.FAILED),
    }[evidence]
    return dataclasses.replace(pair, offset=0, packages=packages, authority=authority)


@then(parsers.parse("only the alternate matches and the outcome is {status}"))
def alternate_status(boundary: Case, status: str) -> None:
    """Compare the full decision against the surviving grant and named exit."""
    assert boundary.matches() == {"alternate:FIX"}, "Expected survivor"
    assert _check_case(boundary).status.name == status, "Expected outcome"


@scenario(
    "package_matrix.feature", "Changing the source invalidates both active grants"
)
def test_changed_source() -> None:
    """A known source mismatch blocks even with complete coverage."""


@when("only the resolved package source changes", target_fixture="changed")
def change_source(pair: Case) -> Case:
    """Keep both grants active and every capability complete.

    Returns
    -------
    Case
        The positive control with a different known source.
    """
    return dataclasses.replace(pair, source="changed")


@then("both grants reject the source and complete coverage yields a blocking outcome")
def both_reject_source(changed: Case) -> None:
    """Distinguish two exact source mismatches from missing evidence."""
    decision = _check_decision(changed)
    reasons = tuple(item.reasons for item in decision.assessments)
    assert reasons == (("source_mismatch",), ("source_mismatch",)), "Both reject"
    assert _check_case(changed).status == Exit.BLOCKING, "Complete but unaccepted"
