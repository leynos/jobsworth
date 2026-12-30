"""Verify immutable Git membership independently of cache storage.

cache_files.py stores; cache_codec.py decodes; git_proof_codec.py verifies proofs.
"""

import dataclasses
import typing as typ

from jobsworth.git_proof_codec import (
    _bounded_reader,
    _collect_path,
    _commit_tree_id,
    _path_parts,
    _verify_object_identity,
)
from jobsworth.policy_cache import ProofError, ProofObjects

if typ.TYPE_CHECKING:
    from jobsworth.authority_types import AuthorityObjects, AuthoritySnapshot

OBJECT_LIMIT = 1024 * 1024
PROOF_LIMIT = 16 * OBJECT_LIMIT
MAX_OBJECTS = 512


@dataclasses.dataclass(frozen=True, slots=True)
class GitProof:
    """A complete bounded object witness rooted in one requested commit."""

    commit: str
    objects: dict[str, tuple[str, bytes]]

    def _object(self, identifier: str, kind: str) -> bytes:
        """Verify an object type and identity before interpreting bytes.

        Returns
        -------
        bytes
            The verified Git object content.

        Raises
        ------
        ProofError
            The object is absent, oversized or has the wrong identity.
        """
        record = self.objects.get(identifier)
        if record is None:
            raise ProofError("missing-object")
        actual_kind, content = record
        if actual_kind != kind or len(content) > OBJECT_LIMIT:
            raise ProofError("object-type-or-size")
        _verify_object_identity(identifier, kind, content, len(self.commit))
        return content

    def verify(self) -> None:
        """Verify every retained object before publishing the witness.

        Raises
        ------
        ProofError
            An object is invalid or the proof exceeds its bounds.
        """
        self.resolve(self.commit)
        for identifier, (kind, _) in self.objects.items():
            if kind not in {"commit", "tree", "blob"}:
                raise ProofError("object-kind")
            self._object(identifier, kind)

    def resolve(self, ref: str) -> str:
        """Admit only the requested immutable commit, for example a full pin.

        Returns
        -------
        str
            The admitted full commit identifier.

        Raises
        ------
        ProofError
            The pin, object set or commit object is invalid.
        """
        if ref != self.commit:
            raise ProofError("pin-mismatch")
        self._check_limits()
        self._object(self.commit, "commit")
        return self.commit

    def _check_limits(self) -> None:
        """Bound aggregate bytes and object count before reading a commit.

        Raises
        ------
        ProofError
            For example, a witness containing too many small blobs.
        """
        if (
            len(self.objects) > MAX_OBJECTS
            or sum(len(data) for _, data in self.objects.values()) > PROOF_LIMIT
        ):
            raise ProofError("proof-limit")

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read only a regular blob proven under the exact commit and path.

        Returns
        -------
        bytes
            The requested blob content.

        Raises
        ------
        ProofError
            The path, proof, blob type or size is invalid.
        """
        self.resolve(commit)
        parts = _path_parts(path)
        tree_id = _commit_tree_id(self._object, commit)
        tree_id = _collect_path(self._object, tree_id, parts, len(commit) // 2)
        data = self._object(tree_id, "blob")
        if type(limit) is not int or not 0 <= len(data) <= limit <= OBJECT_LIMIT:
            raise ProofError("blob-limit")
        return data


def collect_proof(
    source: ProofObjects, commit: str, paths: tuple[str, ...]
) -> GitProof:
    """Collect bounded object witnesses for exact policy document paths.

    Returns
    -------
    GitProof
        The verified commit and needed tree and blob objects.
    """
    proof = GitProof(commit, {})
    read = _bounded_reader(
        source, proof.objects, proof._object, (OBJECT_LIMIT, PROOF_LIMIT, MAX_OBJECTS)
    )
    root = _commit_tree_id(read, commit)
    for path in paths:
        tree = _collect_path(read, root, _path_parts(path), len(commit) // 2)
        read(tree, "blob")
    _replay_paths(proof, paths)
    return proof


def _replay_paths(proof: GitProof, paths: tuple[str, ...]) -> None:
    """Replay the finished witness without touching the original object store.

    For example, a missing index propagates the proof rejection from read_blob.
    """
    for path in paths:
        proof.read_blob(proof.commit, path, OBJECT_LIMIT)


def git_membership(source: AuthorityObjects, snapshot: AuthoritySnapshot) -> GitProof:
    """Collect membership for all admitted documents at a fixed commit.

    Returns
    -------
    GitProof
        The Git adapter witness, e.g. for a newly admitted local policy.

    Raises
    ------
    ProofError
        The selected object store cannot provide raw membership evidence.
    """
    if not isinstance(source, ProofObjects):
        raise ProofError("missing-membership-source")
    paths = tuple(document.path for document in snapshot.documents)
    return collect_proof(source, snapshot.commit, paths)
