"""Translate validated authority evidence into pure composition controls.

For example, snapshot_guardrails preserves an authority's explicit denial of
local exceptions. The index codec owns all TOML and field interpretation.
"""

import typing as typ

from jobsworth.authority_index import decode_index
from jobsworth.authority_types import AuthorityError
from jobsworth.policy_composition import Guardrails

if typ.TYPE_CHECKING:
    from jobsworth.authority_types import AuthoritySnapshot


def snapshot_guardrails(snapshot: AuthoritySnapshot) -> Guardrails:
    """Read exact guardrails from an acquired snapshot's original index bytes.

    For example, an authority that disables local exceptions produces
    ``Guardrails(allow_local_exceptions=False, ...)``. Snapshot acquisition
    establishes index provenance and full validation before this conversion.
    The index codec remains the sole owner of its TOML interpretation.

    Returns
    -------
    Guardrails
        Explicit permission and both literal lifetime limits.

    Raises
    ------
    AuthorityError
        If original index bytes or required guardrails are unavailable or invalid.
    """
    if not snapshot.documents:
        raise AuthorityError("snapshot-index-missing")
    index = decode_index(snapshot.documents[0].content)
    return Guardrails(
        allow_local_exceptions=index.allow_local_exceptions,
        max_exception_days=index.max_exception_days,
        max_local_exception_days=index.max_local_exception_days,
    )
