"""Private output adapter for decisions already made by the evaluator."""

import typing as typ

from jobsworth.explanation_json import EvidenceError, canonical, occurrence_id
from jobsworth.explanation_json import explain_record as explain_record

if typ.TYPE_CHECKING:
    from jobsworth.package_evaluation import GrantAssessment, PackageDecision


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
