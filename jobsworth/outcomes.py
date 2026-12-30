"""Combine independent capability observations and reported audit problems.

The domain preserves every reason even when interruption wins. Callers supply
required observations only and retain the original evidence separately.
"""

import dataclasses as dc
import enum
from collections import Counter


class Coverage(enum.StrEnum):
    """State of one required capability, for example Coverage.PARTIAL."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"


class Exit(enum.IntEnum):
    """Severity in declaration order, with stable numeric values for callers."""

    CLEAR = 0
    BLOCKING = 1
    INCOMPLETE = 2
    INVALID = 3
    INTERNAL = 4
    INTERRUPTED = 130


@dc.dataclass(slots=True, frozen=True, order=True)
class Observation:
    """One capability result, for example Observation("live", Coverage.FAILED)."""

    key: str
    state: Coverage


@dc.dataclass(slots=True, frozen=True, order=True)
class Diagnostic:
    """A stable reason, for example Diagnostic(Exit.INVALID, "duplicate_id")."""

    status: Exit
    reason: str
    key: str = ""


@dc.dataclass(slots=True, frozen=True)
class Outcome:
    """Canonical evidence summary, with status such as Exit.INTERRUPTED."""

    status: Exit
    observations: tuple[Observation, ...]
    diagnostics: tuple[Diagnostic, ...]


def _inventory_errors(
    required: tuple[str, ...], observed: tuple[Observation, ...]
) -> list[Diagnostic]:
    """Explain inventory discrepancies, for example a missing live authority.

    Returns
    -------
    list[Diagnostic]
        Inventory errors in discovery order.
    """
    expected = Counter(required)
    actual = Counter(item.key for item in observed)
    errors: list[Diagnostic] = []
    if not expected:
        errors.append(Diagnostic(Exit.INCOMPLETE, "empty_inventory"))
    for key in expected.keys() | actual.keys():
        for applies, reason in (
            (not key.strip(), "empty_key"),
            (expected[key] > 1, "duplicate_requirement"),
            (actual[key] > 1, "duplicate_observation"),
            (expected[key] == 0, "unexpected"),
            (actual[key] == 0, "missing"),
        ):
            if applies:
                errors.append(Diagnostic(Exit.INCOMPLETE, reason, key))
    return errors


def summarize(
    required: tuple[str, ...],
    observations: tuple[Observation, ...],
    diagnostics: tuple[Diagnostic, ...] = (),
) -> Outcome:
    """Retain all reasons and choose the most urgent status.

    For example, summarize(("live",), ()).status is Exit.INCOMPLETE.

    Returns
    -------
    Outcome
        Canonical observations, diagnostics and the winning status.
    """
    reasons = _inventory_errors(required, observations)
    reasons.extend(
        Diagnostic(Exit.INCOMPLETE, item.state.value, item.key)
        for item in observations
        if item.state is not Coverage.COMPLETE
    )
    reasons.extend(diagnostics)
    status = max(
        (reason.status for reason in reasons), key=tuple(Exit).index, default=Exit.CLEAR
    )
    return Outcome(status, tuple(sorted(observations)), tuple(sorted(reasons)))
