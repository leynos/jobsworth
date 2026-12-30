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
from jobsworth.package_evaluation import evaluate_package
from jobsworth.package_outcomes import summarize_packages
from tests.package_examples import FACTS, NOW, POLICY

_KEY = st.sampled_from(("", " ", "packages", "authority"))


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
    st.lists(_KEY, max_size=7).map(tuple),
    st.lists(st.builds(Observation, _KEY, st.sampled_from(Coverage)), max_size=7).map(
        tuple
    ),
    st.lists(st.builds(Diagnostic, st.sampled_from(Exit), st.text()), max_size=6).map(
        tuple
    ),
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


@given(
    st.lists(
        st.tuples(st.booleans(), st.booleans(), st.booleans(), st.booleans()),
        max_size=8,
    )
)
def test_package_counts(samples: list[tuple[bool, bool, bool, bool]]) -> None:
    """Repeated coordinates count only within a capability and across instants."""
    rows = []
    expected = []
    if len({s[3] for s in samples}) > 1:
        expected.append(Diagnostic(Exit.INCOMPLETE, "mixed_instants"))
    for index, (seen, report, pointer, later) in enumerate(samples):
        key = "packages" if seen else "other"
        facts = dataclasses.replace(
            FACTS,
            pointer=f"/{int(pointer)}",
            report_digest="sha256:" + ("a" if report else "b") * 64,
        )
        decision = evaluate_package(
            facts, POLICY, NOW + dt.timedelta(seconds=int(later))
        )
        assert decision.is_accepted, "Positive fixture"
        rows.append((key, decision))
        if not seen:
            expected.append(Diagnostic(Exit.INCOMPLETE, "unobserved_capability", key))
        if any(s[:3] == samples[index][:3] for s in samples[:index]):
            expected.append(Diagnostic(Exit.INCOMPLETE, "duplicate_coordinate", key))
    observed = (Observation("packages", Coverage.COMPLETE),)
    result = summarize_packages(("packages",), observed, tuple(rows))
    assert Counter(result.diagnostics) == Counter(expected), "Package multiplicities"
    assert result == summarize_packages(
        ("packages",), observed, tuple(reversed(rows))
    ), "Row order"
