"""Project private historical decisions and verify their evidence locations."""

import datetime as dt
import typing as typ

from jobsworth.explanation_json import (
    EvidenceError,
    canonical,
    decode_json,
    digest,
    members,
    occurrence_id,
    require,
    verify_pointer,
)

if typ.TYPE_CHECKING:
    from jobsworth.package_evaluation import GrantAssessment, PackageDecision

_FIELDS = frozenset({
    "schema_version",
    "occurrence",
    "report_digest",
    "pointer",
    "evaluated_at",
    "evidence_gaps",
    "unmatched_withdrawals",
    "grants",
})
_GRANT = frozenset({
    "qualified_id",
    "owner",
    "expires_at",
    "removal_criteria",
    "reasons",
    "scope_reasons",
})


def _project(item: GrantAssessment) -> dict[str, object]:
    """Select only accountable metadata for the private reader.

    Returns
    -------
    dict[str, object]
        For example, a withdrawn grant retains its owner and reasons.
    """
    grant = item.entry.grant
    return {
        "qualified_id": item.entry.qualified_id,
        "owner": grant.owner,
        "expires_at": grant.expires_at,
        "removal_criteria": grant.removal_criteria,
        "reasons": item.reasons,
        "scope_reasons": item.entry.scope.reasons,
    }


def encode_decision(decision: PackageDecision) -> bytes:
    """Project one immutable assessment into its private sidecar.

    Returns
    -------
    bytes
        Canonical JSON preserving even rejected overlapping grants.

    Raises
    ------
    EvidenceError
        If no original location exists to identify this record.
    """
    original = decision.occurrence
    if not original.report_digest or not original.pointer:
        raise EvidenceError
    return canonical({
        "schema_version": 1,
        "occurrence": occurrence_id(original.report_digest, original.pointer),
        "report_digest": original.report_digest,
        "pointer": original.pointer,
        "evaluated_at": decision.evaluated_at.isoformat(),
        "evidence_gaps": decision.evidence_gaps,
        "unmatched_withdrawals": decision.unmatched_withdrawals,
        "grants": [_project(item) for item in decision.assessments],
    })


def _text(value: object) -> str:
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


def _strings(value: object) -> list[str]:
    """Admit lists of nonblank text.

    Returns
    -------
    list[str]
        Original order, for example the reasons for one rejection.
    """
    return [_text(item) for item in _array(value)]


def _accepted(value: object) -> bool:
    """Check every record, including those after the first match.

    Returns
    -------
    bool
        True if any grant matched, even when another was rejected.
    """
    identifiers: list[str] = []
    matches: list[bool] = []
    for item in _array(value):
        entry = members(item)
        require(condition=entry.keys() == _GRANT)
        identifiers.append(_text(entry["qualified_id"]))
        _text(entry["owner"])
        _text(entry["removal_criteria"])
        expiry = dt.datetime.fromisoformat(_text(entry["expires_at"]))
        require(condition=expiry.tzinfo is not None)
        _strings(entry["scope_reasons"])
        matches.append(not _strings(entry["reasons"]))
    require(condition=identifiers == sorted(set(identifiers)))
    return any(matches)


def explain_record(occurrence: str, sidecar: bytes, report: bytes) -> bytes:
    """Verify recorded coordinates and render a historical explanation.

    Returns
    -------
    bytes
        Private JSON. For example, no grants gives accepted false.
    """
    data = members(decode_json(sidecar))
    require(condition=data.keys() == _FIELDS)
    version = data["schema_version"]
    require(condition=type(version) is int and version == 1)
    pointer = _text(data["pointer"])
    expected = _text(data["report_digest"])
    require(
        condition=occurrence == data["occurrence"] == occurrence_id(expected, pointer)
    )
    require(condition=expected == digest(report))
    verify_pointer(report, pointer)
    instant = dt.datetime.fromisoformat(_text(data["evaluated_at"]))
    require(condition=instant.utcoffset() == dt.timedelta(0))
    _strings(data["unmatched_withdrawals"])
    return canonical({
        **data,
        "accepted": _accepted(data["grants"]),
        "complete": not _strings(data["evidence_gaps"]),
    })
