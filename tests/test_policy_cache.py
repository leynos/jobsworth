"""Exercise Git membership proofs independently of policy decisions."""

import hashlib
import typing as typ

import pytest

from jobsworth.policy_cache import GIT_SHA1_NAME, GitProof, ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path


def object_id(kind: str, data: bytes) -> str:
    """Compute the public Git hash contract for a fixture object.

    Returns
    -------
    str
        The Git-compatible object identifier.
    """
    content = kind.encode() + b" " + str(len(data)).encode() + b"\0" + data
    return hashlib.new(GIT_SHA1_NAME, content, usedforsecurity=False).hexdigest()


def make_proof(blob: bytes = b"policy", path: str = "policy.toml") -> GitProof:
    """Build a minimal commit and regular-file tree witness.

    Returns
    -------
    GitProof
        The commit, root tree and requested blob.
    """
    blob_id = object_id("blob", blob)
    tree = b"100644 " + path.encode() + b"\0" + bytes.fromhex(blob_id)
    tree_id = object_id("tree", tree)
    commit = b"tree " + tree_id.encode() + b"\n\nfixture\n"
    commit_id = object_id("commit", commit)
    return GitProof(
        commit_id,
        {
            commit_id: ("commit", commit),
            tree_id: ("tree", tree),
            blob_id: ("blob", blob),
        },
    )


def test_proof_rejects_recomputed_blob_without_tree_membership() -> None:
    """A self-consistent replacement blob cannot inherit an old commit."""
    blob = b"original"
    blob_id = object_id("blob", blob)
    tree = b"100644 policy.toml\0" + bytes.fromhex(blob_id)
    tree_id = object_id("tree", tree)
    commit = b"tree " + tree_id.encode() + b"\nauthor fixture\n\nfixture\n"
    commit_id = object_id("commit", commit)
    proof = GitProof(
        commit_id,
        {
            commit_id: ("commit", commit),
            tree_id: ("tree", tree),
            blob_id: ("blob", blob),
        },
    )
    assert proof.read_blob(commit_id, "policy.toml", 100) == blob, (
        "Cache evidence must preserve the tested contract"
    )
    replacement = b"replacement"
    replacement_id = object_id("blob", replacement)
    bad = GitProof(
        commit_id,
        {
            commit_id: ("commit", commit),
            tree_id: ("tree", tree),
            replacement_id: ("blob", replacement),
        },
    )
    with pytest.raises(ProofError):
        bad.read_blob(commit_id, "policy.toml", 100)


def test_cache_round_trip_and_mutation(tmp_path: Path) -> None:
    """The public cache path rejects modified bytes and wrong request metadata."""
    from jobsworth.cache_files import ProofCache

    blob = b"policy"
    proof = make_proof(blob)
    cache = ProofCache(tmp_path / "cache")
    cache.store("github.com/example/policy", "policy.toml", proof)
    loaded = cache.load("github.com/example/policy", proof.commit, "policy.toml")
    assert loaded is not None, "Cache evidence must preserve the tested contract"
    assert loaded.read_blob(proof.commit, "policy.toml", 100) == blob, (
        "Cache evidence must preserve the tested contract"
    )
    assert cache.load("github.com/other/policy", proof.commit, "policy.toml") is None, (
        "Cache evidence must preserve the tested contract"
    )
    entry = next((tmp_path / "cache").iterdir())
    entry.write_bytes(entry.read_bytes().replace(b"cG9saWN5", b"ZXZpbCEh"))
    with pytest.raises(ProofError):
        cache.load("github.com/example/policy", proof.commit, "policy.toml")


def test_cache_rejects_symlink_entry(tmp_path: Path) -> None:
    """Cache lookup never follows a linked entry."""
    from jobsworth.cache_files import ProofCache, _key

    cache = ProofCache(tmp_path / "cache")
    target = tmp_path / "target"
    target.write_text("{}")
    (tmp_path / "cache" / _key("authority", "a" * 40, "index.toml")).symlink_to(target)
    with pytest.raises(OSError, match="Too many levels of symbolic links"):
        cache.load("authority", "a" * 40, "index.toml")


def test_concurrent_cache_writers_publish_complete_entries(tmp_path: Path) -> None:
    """Every concurrent reader sees one complete immutable generation."""
    from concurrent.futures import ThreadPoolExecutor

    from jobsworth.cache_files import ProofCache

    blob = b"policy"
    proof = make_proof(blob)
    cache = ProofCache(tmp_path / "cache")
    cache.store("authority", "policy.toml", proof)

    def write_and_read(_: int) -> None:
        """Race a complete publication with a public read."""
        cache.store("authority", "policy.toml", proof)
        loaded = cache.load("authority", proof.commit, "policy.toml")
        assert loaded is not None, "Cache evidence must preserve the tested contract"
        assert loaded.read_blob(proof.commit, "policy.toml", 100) == blob, (
            "Cache evidence must preserve the tested contract"
        )

    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(write_and_read, range(16)))
