"""Private projection of composition and lifecycle without occurrence acceptance."""

import dataclasses
import typing as typ

from jobsworth.package_evaluation import temporal_reasons
from jobsworth.policy_composition import compose_policy

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.policy import Ledger
    from jobsworth.policy_composition import CompositionContext, CompositionEntry


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyInputs:
    """Complete admitted authority, for example local-only with a null pin."""

    local: Ledger
    central: tuple[Ledger, ...]
    commit: str | None
    context: CompositionContext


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


def describe_policy(inputs: PolicyInputs, instant: dt.datetime) -> dict[str, object]:
    """Explain each grant once for an admitted context and explicit UTC instant.

    Returns
    -------
    dict[str, object]
        Version-one private evidence including, for example, unmatched withdrawals.
    """
    result = compose_policy(inputs.central, (inputs.local,), inputs.context)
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
