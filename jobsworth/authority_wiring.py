"""Compose policy admission, verified local storage and authority commands.

ProofCache binds the Linux storage adapter to the default TOML admission.
The mode query depends only on explicit services and does not import this
application boundary.
"""

import dataclasses
import time
import typing as typ
from contextlib import suppress

from jobsworth.authority_events import observe_selection
from jobsworth.cache_storage import (
    FileOperations,
    file_storage,
    translate_filesystem_errors,
)
from jobsworth.verified_cache import VerifiedCache

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path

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


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Acquisition:
    """Bind admission and observation once for a host application.

    For example, Acquisition(clock=fake_clock).run(request, source, cache)
    uses the supplied clock for elapsed seconds only.
    """

    admit: Admission | MembershipServices | None = None
    clock: cabc.Callable[[], float] = time.monotonic
    observe: cabc.Callable[[AuthoritySelection, float], None] = observe_selection

    def run(
        self, request: AuthorityRequest, source: AuthorityObjects, cache: SnapshotCache
    ) -> AuthoritySelection:
        """Select policy and report the final outcome, e.g. a verified hit.

        Returns
        -------
        AuthoritySelection
            The final selection after any required publication.
        """
        from jobsworth.authority_modes import (
            PendingPublication,
            publish_proof,
            query_authority,
        )

        started = self.clock()
        services = membership_services(self.admit)
        result = query_authority(request, source, cache, services=services)
        if isinstance(result, PendingPublication):
            result = publish_proof(result, cache, services=services)
        # An observer cannot undo publication or replace the policy decision.
        with suppress(Exception):
            self.observe(result, self.clock() - started)
        return result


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
    return Acquisition(admit=admit).run(request, source, cache)


class ProofCache(VerifiedCache):
    """Wire a verified policy cache to private local storage."""

    def __init__(
        self,
        root: Path,
        *,
        admit: Admission = default_admission,
        operations: FileOperations | None = None,
    ) -> None:
        """Configure without I/O, e.g. ProofCache(private_directory)."""
        self.root = root
        files = FileOperations() if operations is None else operations
        super().__init__(file_storage(root, files), admit)
