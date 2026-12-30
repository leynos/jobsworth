"""Private projection of composition and lifecycle without occurrence acceptance."""

import dataclasses
import typing as typ

from jobsworth.policy_composition import compose_policy

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.policy import Ledger
    from jobsworth.policy_composition import CompositionContext, CompositionResult


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyInputs:
    """Complete admitted authority, for example local-only with a null pin."""

    local: Ledger
    central: tuple[Ledger, ...]
    commit: str | None
    context: CompositionContext


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyReview:
    """One composed policy and its exact review instant, before presentation."""

    context: CompositionContext
    commit: str | None
    instant: dt.datetime
    result: CompositionResult


def describe_policy(inputs: PolicyInputs, instant: dt.datetime) -> PolicyReview:
    """Compose the admitted ledgers once, retaining the explicit review time.

    Returns
    -------
    PolicyReview
        All grants and unmatched withdrawals for this scope.
    """
    result = compose_policy(inputs.central, (inputs.local,), inputs.context)
    return PolicyReview(inputs.context, inputs.commit, instant, result)
