"""Pure grant lifecycle eligibility at a caller-supplied UTC instant.

Temporal eligibility is one necessary condition for later occurrence matching.
No clock, policy authority, or scanner participates in these calculations.
This internal typed API expects datetime arguments and validated policy data.
"""

import dataclasses
import datetime as dt


def _utc(instant: dt.datetime) -> dt.datetime:
    """Normalize an aware, representable instant without rounding.

    For example, an aware UTC datetime returns the identical instant.

    Returns
    -------
    datetime
        The normalized instant.

    Raises
    ------
    ValueError
        If the instant is naive or cannot be represented in UTC.
    """
    if instant.tzinfo is None or instant.utcoffset() is None:
        msg = "instant must have a timezone"
        raise ValueError(msg)
    try:
        return instant.astimezone(dt.UTC)
    except (OverflowError, ValueError) as error:
        msg = "instant must be representable in UTC"
        raise ValueError(msg) from error


@dataclasses.dataclass(frozen=True, slots=True)
class LifecycleTimes:
    """Immutable temporal inputs for a structurally validated grant.

    For example, active state and equal creation/review times are admitted.
    Ordering is evaluated separately so every failed condition stays visible.
    """

    state: str
    created_at: dt.datetime
    reviewed_at: dt.datetime
    expires_at: dt.datetime

    def __post_init__(self) -> None:
        """Validate state and normalize each instant to UTC.

        Raises
        ------
        ValueError
            If state or timestamp representation is invalid.
        """
        if self.state not in {"active", "draft", "withdrawn"}:
            msg = "unsupported lifecycle state"
            raise ValueError(msg)
        object.__setattr__(self, "created_at", _utc(self.created_at))
        object.__setattr__(self, "reviewed_at", _utc(self.reviewed_at))
        object.__setattr__(self, "expires_at", _utc(self.expires_at))


@dataclasses.dataclass(frozen=True, slots=True)
class LifecycleResult:
    """Stable reasons explaining temporal eligibility.

    For example, an empty reasons tuple means temporal eligibility only.
    """

    reasons: tuple[str, ...]

    @property
    def is_eligible(self) -> bool:
        """Whether every lifecycle condition holds."""
        return not self.reasons


def evaluate_lifecycle(times: LifecycleTimes, now: dt.datetime) -> LifecycleResult:
    """Evaluate all lifecycle conditions at one explicit instant.

    For example, evaluation exactly at expiry includes the ``expired`` reason.
    Reasons follow state, creation ordering, review ordering, then expiry.
    Eligibility requires independent scope and occurrence checks by callers.
    Invalid evaluation instants raise ValueError during UTC normalization.

    Returns
    -------
    LifecycleResult
        Every failed lifecycle condition in a stable order.

    """
    instant = _utc(now)
    reasons: list[str] = []
    if times.state != "active":
        reasons.append(times.state)
    if times.created_at > times.reviewed_at:
        reasons.append("created_after_review")
    if times.reviewed_at > instant:
        reasons.append("review_in_future")
    if instant >= times.expires_at:
        reasons.append("expired")
    return LifecycleResult(tuple(reasons))
