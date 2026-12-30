"""Decide eligibility for offline policy review.

Compose scoped ledgers and evaluate each lifecycle at one instant. Preserve
reasons for the renderer without accepting an occurrence.
"""

import dataclasses
import typing as typ

from jobsworth import lifecycle, package_admission
from jobsworth.policy_composition import CompositionEntry, compose_policy

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.policy import Ledger
    from jobsworth.policy_composition import CompositionContext


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyInputs:
    """Complete admitted authority, for example local-only with a null pin."""

    local: Ledger
    central: tuple[Ledger, ...]
    commit: str | None
    context: CompositionContext


@dataclasses.dataclass(frozen=True, slots=True)
class ReviewedGrant:
    """A composed grant and all lifecycle reasons at the review instant."""

    entry: CompositionEntry
    timing: tuple[str, ...]

    @property
    def eligible(self) -> bool:
        """Whether the grant can participate in matching.

        Returns
        -------
        bool
            False for an expired grant even when its scope matches.
        """
        return not (self.entry.reasons or self.timing)


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyReview:
    """One composed policy and its exact review instant, before presentation."""

    context: CompositionContext
    commit: str | None
    instant: dt.datetime
    grants: tuple[ReviewedGrant, ...]
    unmatched_withdrawals: tuple[str, ...]


def describe_policy(inputs: PolicyInputs, instant: dt.datetime) -> PolicyReview:
    """Compose the admitted ledgers once, retaining the explicit review time.

    Returns
    -------
    PolicyReview
        All grants and unmatched withdrawals for this scope.
    """
    result = compose_policy(inputs.central, (inputs.local,), inputs.context)
    grants = tuple(
        ReviewedGrant(
            entry,
            lifecycle.evaluate_lifecycle(
                package_admission.grant_times(entry.grant), instant
            ).reasons,
        )
        for entry in result.entries
    )
    return PolicyReview(
        inputs.context, inputs.commit, instant, grants, result.unmatched_withdrawals
    )
