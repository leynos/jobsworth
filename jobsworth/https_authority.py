"""Bind protected HTTPS configuration to the authority selection command.

HttpsAuthority creates a fresh transport and loose-object store per selection.
The existing command still owns cache admission, membership and publication.
"""

import dataclasses
import typing as typ

from jobsworth.authority_modes import AuthoritySelection
from jobsworth.authority_wiring import acquire_authority
from jobsworth.https_objects import LooseObjects
from jobsworth.https_transfer import HttpsTransfer

if typ.TYPE_CHECKING:
    from pathlib import Path

    from jobsworth.authority_modes import AuthorityRequest, SnapshotCache


@dataclasses.dataclass(frozen=True, slots=True)
class HttpsAuthority:
    """Trusted repository identity, numeric peer and optional trust bundle.

    For example, HttpsAuthority("git.example.org/org/policy", "192.0.2.1")
    verifies the peer certificate against git.example.org on port 443.
    """

    authority: str
    address: str
    cafile: Path | None = None

    def acquire(
        self, request: AuthorityRequest, cache: SnapshotCache
    ) -> AuthoritySelection:
        """Select policy with fresh transfer budgets, e.g. for a live branch.

        Parameters
        ----------
        request : AuthorityRequest
            Mode, canonical repository identity, revision and index.
        cache : SnapshotCache
            Verified storage scoped to the protected authority.

        Returns
        -------
        AuthoritySelection
            A complete selection or a diagnostic without a partial snapshot.
        """
        if request.mode != "local-only" and request.authority != self.authority:
            return AuthoritySelection(request.mode, None, diagnostic="https-origin")
        host, _, repository = self.authority.partition("/")
        transfer: HttpsTransfer | None = None

        def get(path: str, limit: int) -> bytes:
            """Start one transfer budget only when remote evidence is needed.

            Returns
            -------
            bytes
                A bounded branch or compressed object response.
            """
            nonlocal transfer
            if transfer is None:
                transfer = HttpsTransfer(host, self.address, cafile=self.cafile)
            return transfer.get(path, limit)

        source = LooseObjects(get, f"/{repository}.git")
        return acquire_authority(request, source, cache)
