"""Project a completed authority selection into a bounded logging event.

The default observer keeps the existing logger name for host configuration.
It receives elapsed seconds from the command and never accesses a policy port.
"""

import hashlib
import logging
import typing as typ

if typ.TYPE_CHECKING:
    from jobsworth.authority_modes import AuthoritySelection


_LOGGER = logging.getLogger("jobsworth.authority_wiring")
_LOGGER.addHandler(logging.NullHandler())
_MODES = frozenset({"live", "pinned", "local-only"})
_DIAGNOSTICS = frozenset({
    "cache-load-failed",
    "cache-publish-failed",
    "source-filesystem-error",
    "full-commit-required",
    "local-only-fields",
    "invalid-authority-mode",
    "authority-unavailable",
    "git-timeout",
    "git-object-unavailable",
    "publication-request-mismatch",
    "proof-snapshot-mismatch",
})


def observe_selection(result: AuthoritySelection, elapsed: float) -> None:
    """Emit one bounded event after selection, for example a verified hit."""
    level = logging.WARNING if result.diagnostic is not None else logging.INFO
    if not _LOGGER.isEnabledFor(level):
        return
    commit = result.commit
    fingerprint = (
        hashlib.sha256(commit.encode("ascii")).hexdigest()[:12] if commit else None
    )
    diagnostic = result.diagnostic
    if diagnostic is not None and diagnostic not in _DIAGNOSTICS:
        diagnostic = "other"
    _LOGGER.log(
        level,
        "jobsworth.authority.selection",
        extra={
            "operation": "acquire_authority",
            "mode": result.mode if result.mode in _MODES else "other",
            "cache": result.cache,
            "diagnostic": diagnostic,
            "elapsed_s": elapsed,
            "commit": fingerprint,
            "revocation_unchecked": result.revocation_unchecked,
        },
    )
