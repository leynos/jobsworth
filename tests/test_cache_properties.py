"""Generate Git membership witnesses and deliberate digest violations."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from test_policy_cache import make_tree_proof

from jobsworth.git_proof_codec import ProofError


@pytest.mark.parametrize("algorithm", ["sha1", "sha256"])
@given(content=st.binary(max_size=2048))
def test_exact_tree_membership_preserves_generated_blob(
    content: bytes, algorithm: str
) -> None:
    """Every generated witness admits its bytes and rejects a changed blob."""
    proof = make_tree_proof({"policy.toml": content}, algorithm)
    commit_id = proof.commit
    blob_id = next(key for key, (kind, _) in proof.objects.items() if kind == "blob")
    assert proof.read_blob(commit_id, "policy.toml", 1048576) == content, (
        "Proven blob bytes must survive"
    )
    proof.objects[blob_id] = ("blob", content + b"changed")
    with pytest.raises(ProofError, match="object-digest"):
        proof.read_blob(commit_id, "policy.toml", 1048576)
