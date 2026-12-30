"""Check inventory and package aggregation with independent counting models.

Both properties call the public summaries and compare full diagnostic
multiplicity. The package model starts with real grant decisions.
"""

import dataclasses
import datetime as dt
from collections import Counter

from hypothesis import given
from hypothesis import strategies as st

from jobsworth.outcomes import Coverage, Diagnostic, Exit, Observation, summarize
from jobsworth.package_evaluation import PackageOccurrence, evaluate_package
from jobsworth.package_outcomes import summarize_packages
from tests.package_examples import FACTS, NOW, POLICY

_NONBLANK = st.text(min_size=1).filter(lambda key: bool(key.strip()))
_POOL = st.shared(st.lists(_NONBLANK, min_size=2, max_size=6, unique=True))
_KEYS = st.one_of(st.sampled_from(("", " ")), _POOL.flatmap(st.sampled_from))


def _counts(keys: tuple[str, ...], group: str) -> list[Diagnostic]:
    """Count duplicates independently using tuple membership.

    Returns
    -------
    list[Diagnostic]
        One diagnostic per repeated key, even for three copies.
    """
    return [
        Diagnostic(Exit.INCOMPLETE, "duplicate_" + group, key)
        for key in set(keys)
        if keys.count(key) > 1
    ]


def _coverage_reasons(observations: tuple[Observation, ...]) -> list[Diagnostic]:
    """Group each non-complete state independently of the production mapping.

    Returns
    -------
    list[Diagnostic]
        One reason for every partial or failed observation.
    """
    expected: list[Diagnostic] = []
    for state, reason in ((Coverage.PARTIAL, "partial"), (Coverage.FAILED, "failed")):
        keys = [item.key for item in observations if item.state == state]
        expected.extend(Diagnostic(Exit.INCOMPLETE, reason, key) for key in keys)
    return expected


@given(
    required=st.lists(_KEYS, max_size=8).map(tuple),
    observations=st.lists(
        st.builds(Observation, _KEYS, st.sampled_from(Coverage)), max_size=8
    ).map(tuple),
    supplied=st.lists(
        st.builds(Diagnostic, st.sampled_from(Exit), st.text(), _KEYS), max_size=6
    ).map(tuple),
)
def test_inventory_counts(
    required: tuple[str, ...],
    observations: tuple[Observation, ...],
    supplied: tuple[Diagnostic, ...],
) -> None:
    """Compare every occurrence and reason with a set-difference oracle."""
    observed = tuple(item.key for item in observations)
    expected = list(supplied)
    expected.extend(_counts(required, "requirement"))
    expected.extend(_counts(observed, "observation"))
    if not required:
        expected.append(Diagnostic(Exit.INCOMPLETE, "empty_inventory"))
    blank = {k for k in required + observed if not k.strip()}
    for reason, keys in (
        ("empty_key", blank),
        ("missing", set(required) - set(observed)),
        ("unexpected", set(observed) - set(required)),
    ):
        expected.extend(Diagnostic(Exit.INCOMPLETE, reason, key) for key in keys)
    expected.extend(_coverage_reasons(observations))
    result = summarize(required, observations, supplied)
    assert Counter(result.diagnostics) == Counter(expected), "Exact reason counts"
    assert Counter(result.observations) == Counter(observations), "All observations"
    assert result.status == max((r.status for r in expected), default=Exit.CLEAR), (
        "Priority"
    )
    assert result == summarize(required[::-1], observations, supplied), "Requirements"
    assert result == summarize(required, observations[::-1], supplied), "Observations"
    assert result == summarize(required, observations, supplied[::-1]), "Reasons"


def _pointer(token: str) -> str:
    """Encode a generated token, for example a/b as /a~1b.

    Returns
    -------
    str
        A single-token JSON pointer.
    """
    return "/" + token.replace("~", "~0").replace("/", "~1")


_REPORTS = st.shared(
    st.lists(st.binary(min_size=32, max_size=32), min_size=2, max_size=4, unique=True)
)
_POINTERS = st.shared(
    st.lists(st.text().map(_pointer), min_size=2, max_size=4, unique=True)
)


def _facts(report: bytes, pointer: str) -> PackageOccurrence:
    """Reuse the admitted fixture with generated evidence coordinates.

    Returns
    -------
    PackageOccurrence
        The same package with a lower-case digest and exact pointer.
    """
    return dataclasses.replace(
        FACTS, pointer=pointer, report_digest="sha256:" + report.hex()
    )


@given(
    keys=_POOL,
    samples=st.lists(
        st.tuples(
            _POOL.flatmap(st.sampled_from),
            _REPORTS.flatmap(st.sampled_from),
            _POINTERS.flatmap(st.sampled_from),
            st.booleans(),
        ),
        max_size=8,
    ),
)
def test_package_counts(
    keys: list[str],
    samples: list[tuple[str, bytes, str, bool]],
) -> None:
    """Compare repeated generated coordinates across capabilities and instants."""
    rows = []
    expected = []
    if len({s[3] for s in samples}) > 1:
        expected.append(Diagnostic(Exit.INCOMPLETE, "mixed_instants"))
    for index, (key, report, pointer, later) in enumerate(samples):
        facts = _facts(report, pointer)
        decision = evaluate_package(
            facts, POLICY, NOW + dt.timedelta(seconds=int(later))
        )
        assert decision.is_accepted, "Positive fixture"
        rows.append((key, decision))
        if key != keys[0]:
            expected.append(Diagnostic(Exit.INCOMPLETE, "unobserved_capability", key))
        if any(s[:3] == samples[index][:3] for s in samples[:index]):
            expected.append(Diagnostic(Exit.INCOMPLETE, "duplicate_coordinate", key))
    observed = (Observation(keys[0], Coverage.COMPLETE),)
    result = summarize_packages((keys[0],), observed, tuple(rows))
    assert Counter(result.diagnostics) == Counter(expected), "Package multiplicities"
    assert result == summarize_packages((keys[0],), observed, tuple(reversed(rows))), (
        "Row order"
    )


@given(keys=_POOL, reports=_REPORTS, pointers=_POINTERS)
def test_coordinate_dimensions(
    keys: list[str], reports: list[bytes], pointers: list[str]
) -> None:
    """Only repeating the same three generated dimensions counts as a duplicate."""
    first, second = keys[:2]
    observed = tuple(Observation(key, Coverage.COMPLETE) for key in (first, second))
    rows = []
    for key, report, pointer in (
        (first, reports[0], pointers[0]),
        (second, reports[0], pointers[0]),
        (first, reports[1], pointers[0]),
        (first, reports[0], pointers[1]),
    ):
        facts = _facts(report, pointer)
        rows.append((key, evaluate_package(facts, POLICY, NOW)))
    distinct = summarize_packages((first, second), observed, tuple(rows))
    assert distinct.status == Exit.CLEAR, "Distinct coordinates collided"
    repeated = summarize_packages((first, second), observed, (*rows, rows[0]))
    duplicate = Diagnostic(Exit.INCOMPLETE, "duplicate_coordinate", first)
    assert repeated.diagnostics == (duplicate,), "Expected one exact duplicate"
