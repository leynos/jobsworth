"""Translate failed HTTPS protocol invariants into static proof diagnostics.

The transfer and loose-object adapters use this boundary to avoid retaining
remote input in exception messages. Policy decisions remain in authority_modes.
"""

from jobsworth.policy_cache import ProofError


def require(code: str, *, condition: bool) -> None:
    """Reject a failed transport invariant, for example an incomplete body.

    Raises
    ------
    ProofError
        The condition failed. Only supply a fixed diagnostic code.
    """
    if not condition:
        raise ProofError(code)
