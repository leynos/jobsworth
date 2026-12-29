"""Exercise Git membership proofs independently of policy decisions."""

import hashlib
import typing as typ

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.cache_files import ProofCache
from jobsworth.git_proof_codec import GIT_SHA1_NAME, ProofError
from jobsworth.policy_cache import GitProof

if typ.TYPE_CHECKING:
    from pathlib import Path


def object_id(kind: str, data: bytes, algorithm: str = GIT_SHA1_NAME) -> str:
    """Compute the public Git hash contract for a fixture object.

    Returns
    -------
    str
        The Git-compatible object identifier.
    """
    content = kind.encode() + b" " + str(len(data)).encode() + b"\0" + data
    return hashlib.new(algorithm, content, usedforsecurity=False).hexdigest()


def make_tree_proof(
    files: dict[str, bytes], algorithm: str = GIT_SHA1_NAME
) -> GitProof:
    """Build a commit whose root tree contains the supplied regular files.

    Returns
    -------
    GitProof
        The commit, root tree and each named blob.
    """
    objects = {}
    entries = []
    for path, content in sorted(files.items()):
        blob_id = object_id("blob", content, algorithm)
        objects[blob_id] = ("blob", content)
        entries.append(b"100644 " + path.encode() + b"\0" + bytes.fromhex(blob_id))
    tree = b"".join(entries)
    tree_id = object_id("tree", tree, algorithm)
    objects[tree_id] = ("tree", tree)
    commit = b"tree " + tree_id.encode() + b"\n\nfixture\n"
    commit_id = object_id("commit", commit, algorithm)
    objects[commit_id] = ("commit", commit)
    return GitProof(commit_id, objects)


def make_central_authority_proof() -> GitProof:
    """Build the exact index and ledger inputs used by authority-mode tests.

    Returns
    -------
    GitProof
        A commit containing an index and one draft ledger.
    """
    index = b"""schema_version = 1
namespace = "central"
exception_files = ["ledger.toml"]
[groups]
[guardrails]
allow_local_exceptions = false
max_exception_days = 7
max_local_exception_days = 7
"""
    ledger = b"""schema_version = 1
document_type = "central-exceptions"
namespace = "central"
[[exceptions]]
id = "DRAFT"
state = "draft"
category = "misconfiguration"
owner = "team:example"
reviewed_by = "team:example"
issue = "https://example.invalid/1"
rationale = "Synthetic witness"
removal_criteria = "Never activated"
created_at = "2026-01-01T00:00:00Z"
reviewed_at = "2026-01-01T00:00:00Z"
expires_at = "2026-01-02T00:00:00Z"
[exceptions.scope]
kind = "global"
[exceptions.match]
identifier = "checkov:CKV_GHA_2"
[exceptions.match.subject]
type = "file"
path = "ci.yml"
content_digest = "PLACEHOLDER"
""".replace(b"PLACEHOLDER", b"sha256:" + b"0" * 64)
    return make_tree_proof({"index.toml": index, "ledger.toml": ledger})


FIXTURE_BLOB = b"policy"


def make_proof(blob: bytes = FIXTURE_BLOB, path: str = "policy.toml") -> GitProof:
    """Build a minimal commit and regular-file tree witness.

    Returns
    -------
    GitProof
        The commit, root tree and requested blob.
    """
    return make_tree_proof({path: blob})


def make_cache(root: Path) -> ProofCache:
    """Create the standard private test cache beneath one temporary root.

    Returns
    -------
    ProofCache
        The cache used by the public read and write tests.
    """
    return ProofCache(root / "cache")


def test_proof_rejects_recomputed_blob_without_tree_membership() -> None:
    """A self-consistent replacement blob cannot inherit an old commit."""
    proof = make_proof(b"original")
    assert proof.read_blob(proof.commit, "policy.toml", 100) == b"original", (
        "The original tree blob is a positive membership witness"
    )
    objects = {
        key: record for key, record in proof.objects.items() if record[0] != "blob"
    }
    objects[object_id("blob", b"replacement")] = ("blob", b"replacement")
    bad = GitProof(proof.commit, objects)
    with pytest.raises(ProofError):
        bad.read_blob(proof.commit, "policy.toml", 100)


def _assert_cache_round_trip(cache: ProofCache, proof: GitProof) -> None:
    """Store and reread the same policy proof through the public cache."""
    cache.store("github.com/example/policy", "policy.toml", proof)
    loaded = cache.load("github.com/example/policy", proof.commit, "policy.toml")
    assert loaded is not None, "Cache evidence must preserve the tested contract"
    assert loaded.read_blob(proof.commit, "policy.toml", 100) == FIXTURE_BLOB, (
        "Cache evidence must preserve the tested contract"
    )


def test_cache_round_trip_and_mutation(tmp_path: Path) -> None:
    """The public cache path rejects modified bytes and wrong request metadata."""
    proof = make_proof()
    cache = make_cache(tmp_path)
    _assert_cache_round_trip(cache, proof)
    assert cache.load("github.com/other/policy", proof.commit, "policy.toml") is None, (
        "Cache evidence must preserve the tested contract"
    )
    entry = next((tmp_path / "cache").iterdir())
    entry.write_bytes(entry.read_bytes().replace(b"cG9saWN5", b"ZXZpbCEh"))
    with pytest.raises(ProofError):
        cache.load("github.com/example/policy", proof.commit, "policy.toml")


def test_cache_rejects_symlink_entry(tmp_path: Path) -> None:
    """Cache lookup never follows a linked entry."""
    from jobsworth.cache_files import _key

    cache = make_cache(tmp_path)
    target = tmp_path / "target"
    target.write_text("{}")
    (tmp_path / "cache" / _key("authority", "a" * 40, "index.toml")).symlink_to(target)
    with pytest.raises(OSError, match="Too many levels of symbolic links"):
        cache.load("authority", "a" * 40, "index.toml")


def test_concurrent_cache_writers_publish_complete_entries(tmp_path: Path) -> None:
    """Every concurrent reader sees one complete immutable generation."""
    from concurrent.futures import ThreadPoolExecutor

    proof = make_proof()
    cache = make_cache(tmp_path)

    def write_and_read(_: int) -> None:
        """Race a complete publication with a public read."""
        _assert_cache_round_trip(cache, proof)

    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(write_and_read, range(16)))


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
