"""Translate package evidence coordinates and policy instants for evaluation.

The application accepts serialized references for stable replay. These helpers
keep the wire grammars outside selector and lifecycle decisions. Callers still
verify the original report bytes and resolve the pointer independently.
"""

import dataclasses
import datetime as dt
import re

from jobsworth import lifecycle, policy


@dataclasses.dataclass(frozen=True, slots=True)
class CoordinateValidity:
    """Independent results, for example a valid digest with a malformed pointer."""

    has_digest: bool
    has_pointer: bool


def coordinates(digest: str | None, pointer: str | None) -> CoordinateValidity:
    """Check reference syntax without claiming the report exists.

    Parameters
    ----------
    digest : str | None
        Report digest text, if available.
    pointer : str | None
        Report location, for example /records/0.

    Returns
    -------
    CoordinateValidity
        Independent syntax checks. A trailing tilde invalidates the pointer.
    """
    return CoordinateValidity(
        has_digest=re.fullmatch(r"sha256:[a-f0-9]{64}", digest or "") is not None,
        has_pointer=(pointer or "").startswith("/")
        and re.search(r"~(?![01])", pointer or "") is None,
    )


def grant_times(grant: policy.Grant) -> lifecycle.LifecycleTimes:
    """Translate admitted timestamps without consulting a clock.

    Parameters
    ----------
    grant : policy.Grant
        Structurally validated policy entry.

    Returns
    -------
    lifecycle.LifecycleTimes
        Typed state and instants, preserving offsets such as +01:00.
    """
    return lifecycle.LifecycleTimes(
        grant.state,
        dt.datetime.fromisoformat(grant.created_at),
        dt.datetime.fromisoformat(grant.reviewed_at),
        dt.datetime.fromisoformat(grant.expires_at),
    )
