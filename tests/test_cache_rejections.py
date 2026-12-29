"""Reject malformed cache envelopes and incomplete Git object witnesses."""

import json
import typing as typ

import pytest
from test_policy_cache import make_cache, make_proof

from jobsworth.policy_cache import GitProof, ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("version", True),
        ("version", 2),
        ("authority", "other"),
        ("index", "other.toml"),
        ("commit", "b" * 40),
        ("objects", []),
        ("objects", {"bad": None}),
        ("objects", {"bad": ["blob", 1]}),
        ("objects", {"bad": ["blob", "!!!"]}),
    ],
)
def test_cache_rejects_envelope_mutations(
    tmp_path: Path, field: str, replacement: object
) -> None:
    """One changed field cannot satisfy the original public cache request."""
    proof = make_proof()
    cache = make_cache(tmp_path)
    cache.store("authority", "policy.toml", proof)
    entry = next((tmp_path / "cache").iterdir())
    value = json.loads(entry.read_bytes())
    value[field] = replacement
    entry.write_text(json.dumps(value))
    with pytest.raises(ProofError):
        cache.load("authority", proof.commit, "policy.toml")


@pytest.mark.parametrize("data", [b"{", b"[]", b"null", b'{"version":1,"version":1}'])
def test_cache_rejects_invalid_json(tmp_path: Path, data: bytes) -> None:
    """Malformed and duplicate-key envelopes fail through public reads."""
    proof = make_proof()
    cache = make_cache(tmp_path)
    cache.store("authority", "policy.toml", proof)
    next((tmp_path / "cache").iterdir()).write_bytes(data)
    with pytest.raises(ProofError):
        cache.load("authority", proof.commit, "policy.toml")


@pytest.mark.parametrize(
    "path", ["", "/policy.toml", "../policy.toml", "a/./b", "a\\b", "absent"]
)
def test_proof_rejects_unproven_paths(path: str) -> None:
    """A valid proof rejects another or noncanonical tree path."""
    proof = make_proof()
    with pytest.raises(ProofError):
        proof.read_blob(proof.commit, path, 1048576)


@pytest.mark.parametrize("pin", ["main", "b" * 40, "", "0" * 64])
def test_proof_rejects_wrong_pins(pin: str) -> None:
    """Pin identity remains exact independently of the object contents."""
    with pytest.raises(ProofError):
        make_proof().resolve(pin)


def test_proof_requires_commit_object() -> None:
    """A syntactically valid pin needs its actual commit object."""
    with pytest.raises(ProofError):
        GitProof("a" * 40, {}).resolve("a" * 40)


def test_resolved_source_rejects_rebinding() -> None:
    """The acquisition wrapper enforces its selected commit at both ports."""
    from test_authority_modes import _authority

    from jobsworth.authority_modes import _Resolved

    source = _authority()
    resolved = _Resolved(source, source.proof.commit)
    assert resolved.resolve(source.proof.commit) == source.proof.commit, (
        "The original pin remains available"
    )
    with pytest.raises(ProofError, match="resolved-commit-mismatch"):
        resolved.resolve("b" * 40)
    with pytest.raises(ProofError, match="resolved-commit-mismatch"):
        resolved.read_blob("b" * 40, "index.toml", 1048576)


@pytest.mark.parametrize(
    "data", [b"bad", b"100644 x\0short", b"100644 /\0" + bytes(20)]
)
def test_tree_parser_rejects_malformed_entries(data: bytes) -> None:
    """Malformed, truncated and invalid-name entries remain distinguishable."""
    from jobsworth.policy_cache import _entries

    with pytest.raises(ProofError):
        _entries(data, 20)


@pytest.mark.parametrize("header", [b"parent bad", b"tree \xff"])
def test_commit_parser_rejects_invalid_headers(header: bytes) -> None:
    """A verified object still needs a parseable root tree header."""
    from jobsworth.policy_cache import _commit_tree_id

    with pytest.raises(ProofError):
        _commit_tree_id(lambda _identifier, _kind: header, "a" * 40)


@pytest.mark.parametrize("kind", ["tag", "tree"])
def test_proof_rejects_wrong_commit_type(kind: str) -> None:
    """Object kind remains part of its verified identity."""
    proof = make_proof()
    proof.objects[proof.commit] = (kind, proof.objects[proof.commit][1])
    with pytest.raises(ProofError):
        proof.verify()


@pytest.mark.parametrize("limit", [-1, True, 0, 1048577])
def test_proof_rejects_blob_limits(limit: int) -> None:
    """Exact limits cannot be replaced by booleans or excessive bounds."""
    proof = make_proof()
    with pytest.raises(ProofError):
        proof.read_blob(proof.commit, "policy.toml", limit)


@pytest.mark.parametrize(
    ("mode", "authority", "ref", "index"),
    [
        ("local-only", "github.com/example/policy", "", ""),
        ("live", "bad", "main", "index.toml"),
        ("pinned", "github.com/example/policy", "main", "index.toml"),
    ],
)
def test_mode_rejects_invalid_requests(
    mode: str, authority: str, ref: str, index: str, tmp_path: Path
) -> None:
    """Invalid mode inputs fail before any poisoned source is accessed."""
    from test_authority_modes import _authority

    from jobsworth.authority_modes import AuthorityRequest, select_authority

    source = _authority()
    with pytest.raises(ProofError):
        select_authority(
            AuthorityRequest(mode, authority, ref, index),
            source,
            make_cache(tmp_path),
        )


def test_cache_rejects_public_directory(tmp_path: Path) -> None:
    """Cache ownership privacy is checked before entry access."""
    cache = make_cache(tmp_path)
    cache.root.chmod(0o755)
    with pytest.raises(ProofError, match="unsafe-cache-directory"):
        cache.load("authority", "a" * 40, "policy.toml")


def test_cache_rejects_public_entry(tmp_path: Path) -> None:
    """Entry permissions cannot widen the cache's data access contract."""
    proof = make_proof()
    cache = make_cache(tmp_path)
    cache.store("authority", "policy.toml", proof)
    next(cache.root.iterdir()).chmod(0o644)
    with pytest.raises(ProofError, match="unsafe-cache-entry"):
        cache.load("authority", proof.commit, "policy.toml")


@pytest.mark.parametrize(
    "extra",
    [
        {"bad": ("blob", b"")},
        {"a" * 40: ("tag", b"")},
        {str(i): ("blob", b"") for i in range(513)},
    ],
)
def test_proof_rejects_excess_or_invalid_objects(
    extra: dict[str, tuple[str, bytes]],
) -> None:
    """Every retained object needs an admitted identifier, kind and bound."""
    proof = make_proof()
    proof.objects.update(extra)
    with pytest.raises(ProofError):
        proof.verify()


def test_tree_walk_rejects_nonregular_leaf() -> None:
    """A symlink never supplies policy file bytes."""
    from jobsworth.policy_cache import _collect_path

    with pytest.raises(ProofError, match="regular-file-required"):
        _collect_path(
            lambda _identifier, _kind: b"120000 x\0" + bytes(20), "a" * 40, ["x"], 20
        )
