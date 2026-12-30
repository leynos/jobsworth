"""Adapt one target's supplied configuration inventory to coverage evidence.

Notes
-----
``reconcile_checks`` compares expected ``CheckPair`` coordinates with normalized
``CheckRecord`` evidence. At this boundary, ``_valid_pair`` uses the policy path
and rule validators in ``policy_values``. Record outcomes and pointer syntax
determine each observation's ``outcomes.Coverage``. The adapter retains malformed
evidence for diagnosis and delegates inventory accounting to ``outcomes.summarize``.
The resulting ``outcomes.Outcome`` describes execution gaps alone. It neither
authorizes findings nor determines the gate verdict.
"""

import dataclasses as dc
import re
from collections import Counter
from pathlib import PurePosixPath

from jobsworth import outcomes, policy_values


@dc.dataclass(frozen=True, order=True, slots=True)
class CheckPair:
    """One selected coordinate, for example main.tf and checkov:CKV_A.

    Attributes
    ----------
    path : str
        Exact repository-relative POSIX path supplied for validation.
    rule : str
        Scanner-qualified rule identifier.
    """

    path: str
    rule: str


@dc.dataclass(frozen=True, order=True, slots=True)
class CheckRecord:
    """Original normalized evidence, including e.g. a skipped check at /skips/0.

    Attributes
    ----------
    pair : CheckPair
        File and rule reported together.
    outcome : str
        Reported state, including skips, parsing errors and unknown values.
    pointer : str
        JSON pointer into the single original report.
    """

    pair: CheckPair
    outcome: str
    pointer: str


@dc.dataclass(frozen=True, slots=True)
class CheckResult:
    """Private inventory and coverage, e.g. check:0 refers to pairs[0].

    Attributes
    ----------
    expected : tuple[CheckPair, ...]
        Sorted requirements with duplicates preserved.
    records : tuple[CheckRecord, ...]
        Sorted evidence with original pointers and multiplicity intact.
    pairs : tuple[CheckPair, ...]
        Sorted distinct coordinates used to interpret diagnostic keys.
    coverage : outcomes.Outcome
        Execution completeness independent of finding acceptance.
    """

    expected: tuple[CheckPair, ...]
    records: tuple[CheckRecord, ...]
    pairs: tuple[CheckPair, ...]
    coverage: outcomes.Outcome


def _valid_pair(pair: CheckPair) -> bool:
    """Reject malformed coordinates, for example an unqualified rule.

    Returns
    -------
    bool
        Whether both parts are usable as supplied.
    """
    try:
        policy_values.path(pair.path, "/path", is_file=True)
        policy_values.checkov_rule(pair.rule, "/rule")
    except policy_values.InvalidDocumentError:
        return False
    # Keep the stricter inventory exclusions for drive names and padded traversal.
    return ":" not in pair.path and all(
        part.strip() not in {"", ".", ".."} for part in PurePosixPath(pair.path).parts
    )


def _record_reasons(record: CheckRecord, references: int) -> tuple[str, ...]:
    """Collect independent gaps, for example a skip at a repeated pointer.

    Returns
    -------
    tuple[str, ...]
        All applicable stable reasons.
    """
    reasons: list[str] = []
    if references > 1:
        reasons.append("duplicate_pointer")
    if not record.pointer.startswith("/") or re.search(r"~(?![01])", record.pointer):
        reasons.append("invalid_pointer")
    if record.outcome in {"skipped", "parsing_error"}:
        reasons.append(record.outcome)
    elif record.outcome not in {"passed", "failed"}:
        reasons.append("unknown_outcome")
    return tuple(reasons)


def reconcile_checks(
    expected: tuple[CheckPair, ...], records: tuple[CheckRecord, ...]
) -> CheckResult:
    """Compare bounded, typed inputs for one report and one canonical target.

    For example, reconcile_checks((), ()).coverage.status is outcomes.Exit.INCOMPLETE.
    A failed check establishes execution but still requires finding evaluation.
    The caller must bound both inventories before supplying them and verify
    that all records refer to one report for the same canonical target.

    Parameters
    ----------
    expected : tuple[CheckPair, ...]
        Independently declared file and rule pairs for that target.
    records : tuple[CheckRecord, ...]
        All normalized observations from that report, including rejected,
        repeated and skipped records with their original pointers.

    Returns
    -------
    CheckResult
        Private normalized evidence and coverage alone, without a gate verdict.
    """
    # Index the union only for diagnostics. Preserve both multisets for summarize.
    pairs = tuple(sorted(set(expected).union(record.pair for record in records)))
    keys = {pair: f"check:{index}" for index, pair in enumerate(pairs)}
    references = Counter(record.pointer for record in records)
    diagnostics = [
        outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "invalid_pair", key)
        for pair, key in keys.items()
        if not _valid_pair(pair)
    ]
    observations: list[outcomes.Observation] = []
    for record in records:
        key = keys[record.pair]
        reasons = _record_reasons(record, references[record.pointer])
        diagnostics.extend(
            outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, reason, key)
            for reason in reasons
        )
        state = outcomes.Coverage.PARTIAL if reasons else outcomes.Coverage.COMPLETE
        observations.append(outcomes.Observation(key, state))
    coverage = outcomes.summarize(
        tuple(keys[pair] for pair in expected), tuple(observations), tuple(diagnostics)
    )
    return CheckResult(tuple(sorted(expected)), tuple(sorted(records)), pairs, coverage)


def executed_pairs(result: CheckResult) -> frozenset[CheckPair]:
    """Select unambiguous executions for file attribution.

    Returns
    -------
    frozenset[CheckPair]
        Pairs without gaps, including failures but excluding shared pointers.
    """
    rejected = {diagnostic.key for diagnostic in result.coverage.diagnostics}
    return frozenset(
        pair
        for index, pair in enumerate(result.pairs)
        if f"check:{index}" not in rejected
    )
