"""Exhaust finite playbook reports against independent multiplicity counts."""

import itertools
import typing as typ

import pytest

from jobsworth import check_coverage as checks
from jobsworth import configuration_profile as profile
from jobsworth import policy
from tests.test_ansible_profile import BOTH, RULE, SECOND, SOURCE, evaluate

if typ.TYPE_CHECKING:
    import collections.abc as cabc

_RULES = (RULE, "checkov:CKV_ANSIBLE_999")
_FILES = (SOURCE, SECOND)
_DIGESTS = {file.path: file.digest for file in _FILES}
_PAIRS = tuple(checks.CheckPair(file.path, rule) for file in _FILES for rule in _RULES)
_POINTERS = ("/0", "/1", "/2", "/3")
_FAILURES = tuple(
    checks.CheckRecord(pair, "failed", pointer)
    for pair in _PAIRS
    for pointer in _POINTERS
)
type Report = tuple[checks.CheckRecord, ...]


def _expected(records: Report) -> tuple[profile.Finding, ...]:
    """Count coordinates and locations directly without production diagnostics.

    Returns
    -------
    tuple[profile.Finding, ...]
        A repeated location, for example, leaves each affected identity unknown.
    """
    pairs = tuple(record.pair for record in records)
    locations = tuple(record.pointer for record in records)
    findings = []
    failures = (record for record in records if record.outcome == "failed")
    for record in sorted(failures):
        identity = None
        pair = record.pair
        if pairs.count(pair) == locations.count(record.pointer) == 1:
            identity = policy.Match(
                "file", pair.rule, path=pair.path, content_digest=_DIGESTS[pair.path]
            )
        findings.append(profile.Finding(record, identity))
    return tuple(findings)


def _observe(records: Report) -> profile.ProfileResult:
    """Invoke the public adapter via the shared playbook fixture.

    Returns
    -------
    profile.ProfileResult
        All evidence, including failures at repeated coordinates.
    """
    return evaluate(target=BOTH, files=_FILES, rules=_RULES, records=records)


def _classes(first: int) -> cabc.Iterator[Report]:
    """Partition sorted multisets by their smallest record index.

    Yields
    ------
    Report
        Representatives, including the empty report only in the first shard.
    """
    if first == 0:
        yield ()
    for size in range(4):
        for tail in itertools.combinations_with_replacement(_FAILURES[first:], size):
            yield (_FAILURES[first], *tail)


@pytest.mark.parametrize("first", range(16))
def test_exhaustive_failures(first: int) -> None:
    """Check all ordered reports of at most four failures in disjoint shards."""
    visited = 0
    for records in _classes(first):
        pairs = tuple(record.pair for record in records)
        locations = {record.pointer for record in records}
        complete = set(pairs) == set(_PAIRS) and len(locations) == 4
        baseline = _observe(records)
        assert baseline.complete is complete, records
        assert baseline.checks.records == tuple(sorted(records)), records
        assert baseline.findings == _expected(records), records
        for ordering in set(itertools.permutations(records)):
            visited += 1
            if ordering != records:
                assert _observe(ordering) == baseline, ordering
    expected = sum((16 - first) ** n - (15 - first) ** n for n in range(1, 5))
    assert visited == expected + int(first == 0), "Incomplete enumeration"


def test_exhaustive_outcomes() -> None:
    """Check the complete outcome product for one observation at each pair."""
    states = ("failed", "passed", "skipped", "parsing_error", "unknown")
    for outcomes in itertools.product(states, repeat=4):
        records = tuple(
            map(checks.CheckRecord, _PAIRS, outcomes, _POINTERS, strict=True)
        )
        result = _observe(records)
        complete = all(state in {"failed", "passed"} for state in outcomes)
        assert result.complete is complete, outcomes
        assert result.findings == _expected(records), outcomes
