"""Encode inventory obligations for correlation with supplied observations.

Keep version-one wire details here. The inventory_outcomes entry point uses
this adapter for both public keys and independently derived requirements.
"""

import typing as typ

from jobsworth.explanation_json import canonical, digest

if typ.TYPE_CHECKING:
    from jobsworth.inventory_binding import CoverageIdentity


def encode(identity: CoverageIdentity) -> str:
    """Encode the ordered five-field identity with the existing evidence codec.

    Returns
    -------
    str
        A versioned key beginning with the inventory-v1 prefix.
    """
    return "inventory-v1:" + digest(canonical(identity))
