"""Compose central and local policy from one verified authority selection.

The authority_modes module supplies AuthoritySelection and PendingPublication.
Failed acquisition and pending publication yield no composition. Only explicit
local-only mode omits central policy. Using one snapshot for indexed ledgers,
groups and guardrails prevents a newer ledger inheriting stale permissions.

The policy_authority adapter reads snapshot controls. The policy_composition
module applies them using context and result types from composition_core.
SelectedPolicy keeps the original selection with the result and diagnostic.
The caller supplies the evaluation instant separately to lifecycle checks.
"""

import dataclasses as dc
import re
import typing as typ

from jobsworth.authority import decode_ledger
from jobsworth.authority_modes import AuthoritySelection, PendingPublication
from jobsworth.composition_core import CompositionContext, Guardrails
from jobsworth.policy_authority import snapshot_guardrails
from jobsworth.policy_composition import compose_policy

if typ.TYPE_CHECKING:
    from jobsworth.composition_core import CompositionResult
    from jobsworth.policy import Ledger
    from jobsworth.policy_scopes import ScopeContext


@dc.dataclass(frozen=True, slots=True)
class SelectedPolicy:
    """Retain the original provenance even when composition is unavailable."""

    selection: AuthoritySelection | PendingPublication
    composition: CompositionResult | None
    diagnostic: str | None


def _matches_commit(selection: AuthoritySelection, commit: str) -> bool:
    """Require the full snapshot identifier, rejecting e.g. abbreviated pins.

    Returns
    -------
    bool
        Whether the selection names this exact full commit.
    """
    return (
        selection.commit == commit
        and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit) is not None
    )


def consistent_selection(selection: AuthoritySelection) -> bool:
    """Check acquisition invariants, e.g. only pins defer revocation checks.

    Returns
    -------
    bool
        Whether a successful selection has coherent provenance.
    """
    if selection.diagnostic is not None:
        return False
    if selection.mode == "local-only":
        return selection == AuthoritySelection("local-only", None)
    snapshot = selection.snapshot
    return (
        selection.mode in {"live", "pinned"}
        and snapshot is not None
        and _matches_commit(selection, snapshot.commit)
        and selection.cache in {"hit", "published"}
        and selection.document is None
        and selection.revocation_unchecked is (selection.mode == "pinned")
    )


def compose_selection(
    selection: AuthoritySelection | PendingPublication,
    local: tuple[Ledger, ...],
    scope: ScopeContext,
) -> SelectedPolicy:
    """Bind policy to one acquisition, e.g. compose a pin with no local grants.

    Parameters
    ----------
    selection : AuthoritySelection | PendingPublication
        Output of verified acquisition. This function cannot authenticate
        manually constructed snapshots or prove that a live ref was resolved.
    local : tuple[Ledger, ...]
        Admitted local policy documents.
    scope : ScopeContext
        Trusted target facts. The snapshot alone supplies group membership.

    Returns
    -------
    SelectedPolicy
        The original selection and either a composition or a diagnostic.
        For example, a failed live lookup never evaluates local grants.

    Notes
    -----
    CompositionError propagates for conflicting ledgers and AuthorityError
    propagates if a snapshot document cannot be decoded again.
    """
    if isinstance(selection, PendingPublication):
        return SelectedPolicy(selection, None, "publication-pending")
    if selection.diagnostic is not None:
        return SelectedPolicy(selection, None, selection.diagnostic)
    if not consistent_selection(selection):
        return SelectedPolicy(selection, None, "invalid-selection")

    snapshot = selection.snapshot
    if snapshot is None:
        central = ()
        context = CompositionContext(scope, (), Guardrails.local_only())
    else:
        context = CompositionContext(
            scope, snapshot.groups, snapshot_guardrails(snapshot)
        )
        central = tuple(decode_ledger(doc.content) for doc in snapshot.documents[1:])
    return SelectedPolicy(selection, compose_policy(central, local, context), None)
