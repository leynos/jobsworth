"""Compose policy admission, Git collection and filesystem failure handling.

The public command retains the original acquisition API. Resolve concrete
adapters only when wiring an acquisition so pure queries need no Git adapter.
"""

import typing as typ
from contextlib import contextmanager

from jobsworth.policy_cache import ProofError

if typ.TYPE_CHECKING:
    import collections.abc as cabc

    from jobsworth.authority_modes import (
        Admission,
        AuthorityRequest,
        AuthoritySelection,
        MembershipServices,
        SnapshotCache,
    )
    from jobsworth.authority_types import AuthorityObjects, AuthoritySnapshot


def default_admission(
    source: AuthorityObjects, ref: str, index: str
) -> AuthoritySnapshot:
    """Admit an exact policy revision, e.g. a verified cache hit.

    Returns
    -------
    AuthoritySnapshot
        The validated TOML documents.
    """
    from jobsworth.authority import acquire_snapshot

    return acquire_snapshot(source, ref, index)


def membership_services(
    admit: Admission | MembershipServices | None = None,
) -> MembershipServices:
    """Wire application defaults, e.g. when only a custom decoder is supplied.

    Returns
    -------
    MembershipServices
        One consistent pair for query and publication.
    """
    from jobsworth.authority_modes import MembershipServices
    from jobsworth.git_membership import git_membership

    if isinstance(admit, MembershipServices):
        return admit
    return MembershipServices(
        default_admission if admit is None else admit,
        git_membership,
        translate_filesystem_errors,
    )


@contextmanager
def translate_filesystem_errors(code: str) -> cabc.Generator[None]:
    """Convert file errors to a static label, e.g. cache-load-failed.

    Yields
    ------
    None
        A single bounded adapter interaction.

    Raises
    ------
    ProofError
        Filesystem access failed.
    """
    try:
        yield
    except OSError:
        raise ProofError(code) from None


def acquire_authority(
    request: AuthorityRequest,
    source: AuthorityObjects,
    cache: SnapshotCache,
    *,
    admit: Admission | MembershipServices | None = None,
) -> AuthoritySelection:
    """Query and publish a cold proof, e.g. for a newly resolved live ref.

    Returns
    -------
    AuthoritySelection
        A verified selection or an incomplete result without central grants.
    """
    from jobsworth.authority_modes import (
        PendingPublication,
        publish_proof,
        query_authority,
    )

    services = membership_services(admit)
    result = query_authority(request, source, cache, services=services)
    if isinstance(result, PendingPublication):
        return publish_proof(result, cache, services=services)
    return result
