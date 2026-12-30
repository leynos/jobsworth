"""Verify proof membership and policy at the envelope storage boundary.

The file adapter and in-memory tests supply the same opaque byte operations.
"""

import dataclasses
import typing as typ

from jobsworth.cache_codec import _decode, _encode, _key
from jobsworth.policy_cache import GitProof, ProofError

if typ.TYPE_CHECKING:
    import collections.abc as cabc

    from jobsworth.authority_modes import Admission
    from jobsworth.authority_types import AuthorityObjects


@dataclasses.dataclass(frozen=True, slots=True)
class EnvelopeStorage:
    """Inject opaque envelope reads and writes, e.g. for a private directory."""

    read: cabc.Callable[[str], bytes | None]
    write: cabc.Callable[[str, bytes], None]


class VerifiedCache:
    """Admit policy proofs independently of envelope persistence."""

    def __init__(self, storage: EnvelopeStorage, admit: Admission) -> None:
        """Supply byte storage and policy admission, e.g. the TOML boundary."""
        self._storage = storage
        self._admit = admit

    def load(self, authority: str, commit: str, index: str) -> GitProof | None:
        """Read a verified generation, e.g. for a previously selected commit.

        Returns
        -------
        GitProof | None
            Verified policy membership or absence.

        ProofError, OSError and AuthorityError propagate for malformed
        evidence, failed file access and rejected policy respectively.
        """
        data = self._storage.read(_key(authority, commit, index))
        if data is None:
            return None
        proof = _decode(data, authority, commit, index)
        self._admit(proof, commit, index)
        return proof

    def store(self, authority: str, index: str, proof: AuthorityObjects) -> None:
        """Validate before replacing an entry, e.g. after cold admission.

        Raises
        ------
        ProofError
            Invalid proof or oversized envelope.
        """
        if not isinstance(proof, GitProof):
            raise ProofError("unsupported-membership")
        proof.verify()
        self._admit(proof, proof.commit, index)
        data = _encode(authority, index, proof)
        self._storage.write(_key(authority, proof.commit, index), data)
