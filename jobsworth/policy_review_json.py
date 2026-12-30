"""Render private policy reviews for the CLI without raw selectors or credentials."""

import dataclasses
import typing as typ

from jobsworth.package_evaluation import temporal_reasons

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.policy_composition import CompositionEntry
    from jobsworth.policy_explanation import PolicyReview


def _grant_details(entry: CompositionEntry, instant: dt.datetime) -> dict[str, object]:
    """Project accountability fields, excluding all raw occurrence selectors.

    Returns
    -------
    dict[str, object]
        One review record, for example an expired and withdrawn grant.
    """
    grant = entry.grant
    timing = temporal_reasons(grant, instant)
    return {
        "qualified_id": entry.qualified_id,
        "is_local": entry.is_local,
        "state": grant.state,
        "category": grant.category,
        "scope_kind": grant.scope.kind,
        "scope_status": entry.scope.status,
        "scope_reasons": entry.scope.reasons,
        "composition_reasons": entry.reasons,
        "timing_reasons": timing,
        "eligible": not (entry.reasons or timing),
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
    result = inputs.result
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
        "unmatched_withdrawals": result.unmatched_withdrawals,
        "grants": [_grant_details(entry, instant) for entry in result.entries],
    }
