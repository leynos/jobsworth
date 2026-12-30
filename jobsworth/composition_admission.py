"""Translate admitted grant timestamps into exact guardrail intervals.

Policy grants retain their original strings for evidence replay. This adapter
provides the typed elapsed duration required by policy composition without
changing those strings or interpreting calendar days in a local timezone.
"""

import datetime as dt
import typing as typ

if typ.TYPE_CHECKING:
    from jobsworth import policy


def review_interval(grant: policy.Grant) -> dt.timedelta:
    """Subtract review from expiry using the supplied UTC offsets.

    Parameters
    ----------
    grant : policy.Grant
        Structurally validated grant with offset-aware timestamps.

    Returns
    -------
    dt.timedelta
        Exact interval. An excess of one microsecond remains observable.
    """
    reviewed = dt.datetime.fromisoformat(grant.reviewed_at)
    expires = dt.datetime.fromisoformat(grant.expires_at)
    return expires - reviewed
