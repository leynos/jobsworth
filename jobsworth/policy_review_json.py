"""Render private version-one policy JSON.

Map domain decisions to the CLI field list. Omit selectors and retain reasons
without repeating the eligibility evaluation.
"""

import dataclasses
import typing as typ

if typ.TYPE_CHECKING:
    from jobsworth.policy_explanation import PolicyReview, ReviewedGrant


def _grant_details(reviewed: ReviewedGrant) -> dict[str, object]:
    """Project accountability fields, excluding all raw occurrence selectors.

    Returns
    -------
    dict[str, object]
        One review record, for example an expired and withdrawn grant.
    """
    entry = reviewed.entry
    grant = entry.grant
    return {
        "qualified_id": entry.qualified_id,
        "is_local": entry.is_local,
        "state": grant.state,
        "category": grant.category,
        "scope_kind": grant.scope.kind,
        "scope_status": entry.scope.status,
        "scope_reasons": entry.scope.reasons,
        "composition_reasons": entry.reasons,
        "timing_reasons": reviewed.timing,
        "eligible": reviewed.eligible,
        "owner": grant.owner,
        "issue": grant.issue,
        "rationale": grant.rationale,
        "reviewed_by": grant.reviewed_by,
        "removal_criteria": grant.removal_criteria,
        "created_at": grant.created_at,
        "reviewed_at": grant.reviewed_at,
        "expires_at": grant.expires_at,
    }


def render_review(inputs: PolicyReview) -> dict[str, object]:
    """Project a typed review without serializing source or advisory selectors.

    Returns
    -------
    dict[str, object]
        A version-one object, for example a private local-only review.
    """
    instant = inputs.instant
    target = inputs.context.target
    pinned = inputs.commit is not None
    return {
        "schema_version": 1,
        "repository": target.repository,
        "root": target.target_path,
        "profile": target.profile,
        "evaluated_at": instant.isoformat().replace("+00:00", "Z"),
        "authority": {
            "mode": "pinned" if pinned else "local-only",
            "commit": inputs.commit,
            "revocation_unchecked": pinned,
        },
        "guardrails": dataclasses.asdict(inputs.context.guardrails),
        "unmatched_withdrawals": inputs.unmatched_withdrawals,
        "grants": [_grant_details(entry) for entry in inputs.grants],
    }
