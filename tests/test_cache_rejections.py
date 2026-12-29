"""Reject malformed cache envelopes and incomplete Git object witnesses."""

import json
import typing as typ

import pytest
from test_policy_cache import make_proof

from jobsworth.cache_files import ProofCache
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
    cache = ProofCache(tmp_path / "cache")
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
    cache = ProofCache(tmp_path / "cache")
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
