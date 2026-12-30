"""Translate recorded grant fields into immutable evaluator outcomes.

Admit the whole ordered grant list, including rejected and out-of-scope
entries. The historical adapter makes no new lifecycle decision.
"""

import datetime as dt
import typing as typ

from jobsworth import package_evaluation as evaluation
from jobsworth.explanation_json import EvidenceError, members, require

_GRANT = frozenset({
    "qualified_id",
    "owner",
    "expires_at",
    "removal_criteria",
    "reasons",
    "scope_reasons",
})


def text_field(value: object) -> str:
    """Check a scalar before interpretation.

    Returns
    -------
    str
        Original nonblank text, for example a qualified grant ID.

    Raises
    ------
    EvidenceError
        On absent or blank text.
    """
    if not isinstance(value, str) or not value.strip():
        raise EvidenceError
    return value


def _array(value: object) -> list[object]:
    """Check a list before interpretation.

    Returns
    -------
    list[object]
        Original array, including an empty array.

    Raises
    ------
    EvidenceError
        On any other JSON shape.
    """
    if not isinstance(value, list):
        raise EvidenceError
    return typ.cast("list[object]", value)


def string_list(value: object) -> list[str]:
    """Admit lists of nonblank text.

    Returns
    -------
    list[str]
        Original order, for example the reasons for one rejection.
    """
    return [text_field(item) for item in _array(value)]


def grant_outcomes(value: object) -> tuple[evaluation.GrantOutcome, ...]:
    """Check every record, including those after the first match.

    Returns
    -------
    tuple[evaluation.GrantOutcome, ...]
        One status per grant, for example a match and an expired rejection.
    """
    identifiers: list[str] = []
    matches: list[evaluation.GrantOutcome] = []
    for item in _array(value):
        entry = members(item)
        require(condition=entry.keys() == _GRANT)
        identifiers.append(text_field(entry["qualified_id"]))
        text_field(entry["owner"])
        text_field(entry["removal_criteria"])
        expiry = dt.datetime.fromisoformat(text_field(entry["expires_at"]))
        require(condition=expiry.tzinfo is not None)
        scope = string_list(entry["scope_reasons"])
        reasons = tuple(string_list(entry["reasons"]))
        require(condition=not scope or bool(reasons))
        matches.append(
            evaluation.GrantOutcome(reasons=reasons, scope_matched=not scope)
        )
    require(condition=identifiers == sorted(set(identifiers)))
    return tuple(matches)
