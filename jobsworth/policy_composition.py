"""Admit review intervals and expose the stable public composition interface.

This adapter façade calls the shared policy value codec before the pure
composition_core evaluates any scope or lifetime. Original grants remain
available for replay and explanations.
"""

import typing as typ

from jobsworth import composition_core as core
from jobsworth import policy_values as fields
from jobsworth.composition_core import (
    CompositionContext,
    CompositionEntry,
    CompositionError,
    CompositionResult,
    Guardrails,
)

if typ.TYPE_CHECKING:
    from jobsworth import policy

__all__ = [
    "CompositionContext",
    "CompositionEntry",
    "CompositionError",
    "CompositionResult",
    "Guardrails",
    "compose_policy",
]


def _prepare(grant: policy.Grant, *, is_local: bool) -> core.PreparedGrant:
    """Bind the original evidence to its typed lifetime before evaluation.

    Returns
    -------
    core.PreparedGrant
        An exact interval, including UTC offset and microseconds.

    Raises
    ------
    CompositionError
        A directly constructed grant bypassed timestamp admission.
    """
    try:
        reviewed = fields.timestamp(grant.reviewed_at, "/reviewed_at")
        expires = fields.timestamp(grant.expires_at, "/expires_at")
    except fields.InvalidDocumentError:
        raise CompositionError(CompositionError.INVALID_INTERVAL) from None
    return core.PreparedGrant(
        is_local=is_local, grant=grant, duration=expires - reviewed
    )


def compose_policy(
    central: tuple[policy.Ledger, ...],
    local: tuple[policy.Ledger, ...],
    context: CompositionContext,
) -> CompositionResult:
    """Compose admitted ledgers, for example central grants with no local ledger.

    Returns
    -------
    CompositionResult
        Sorted entries and unmatched named withdrawals.

    Notes
    -----
    Admission propagates CompositionError for invalid ledger origins,
    identities, withdrawals or intervals.
    """
    indexed, withdrawals = core.collect_grants(central, local)
    prepared = {
        key: _prepare(grant, is_local=is_local)
        for key, (is_local, grant) in indexed.items()
    }
    return core.compose_prepared(prepared, withdrawals, context)
