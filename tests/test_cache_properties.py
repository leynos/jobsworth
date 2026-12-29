"""Generate Git membership witnesses and deliberate digest violations."""

import hashlib

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.policy_cache import GitProof, ProofError


def _git_id(kind: str, data: bytes, algorithm: str) -> str:
    """Compute independent public Git object identities for generated witnesses.

    Returns
    -------
    str
        The Git object identifier computed from type, size and original bytes.
    """
    header = kind.encode() + b" " + str(len(data)).encode() + b"\0"
    return hashlib.new(algorithm, header + data, usedforsecurity=False).hexdigest()


@pytest.mark.parametrize("algorithm", ["sha1", "sha256"])
@given(content=st.binary(max_size=2048))
def test_exact_tree_membership_preserves_generated_blob(
    content: bytes, algorithm: str
) -> None:
    """Every generated witness admits its bytes and rejects a changed blob."""
    blob_id = _git_id("blob", content, algorithm)
    tree = b"100644 policy.toml\0" + bytes.fromhex(blob_id)
    tree_id = _git_id("tree", tree, algorithm)
    commit = b"tree " + tree_id.encode() + b"\n\nfixture\n"
    commit_id = _git_id("commit", commit, algorithm)
    objects = {
        commit_id: ("commit", commit),
        tree_id: ("tree", tree),
        blob_id: ("blob", content),
    }
    proof = GitProof(commit_id, objects)
    assert proof.read_blob(commit_id, "policy.toml", 1048576) == content, (
        "Proven blob bytes must survive"
    )
    objects[blob_id] = ("blob", content + b"changed")
    with pytest.raises(ProofError, match="object-digest"):
        proof.read_blob(commit_id, "policy.toml", 1048576)
