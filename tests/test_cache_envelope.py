"""Test cache envelope identity, byte preservation and admission bounds.

Build content-addressed trees with the shared policy cache fixtures. Compare
the codec against the original objects and documented byte budgets, then
exercise the same encoded bound through the private cache file adapter.
"""

import base64
import json
import typing as typ

import hypothesis
import pytest
import test_policy_cache as fixtures
from hypothesis import strategies as st

from jobsworth.cache_codec import _decode_objects, decode_envelope, encode_envelope
from jobsworth.policy_cache import ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path

MIB = 1024 * 1024
AUTHORITY = "github.com/example/policy"
INDEX = "policy.toml"


@pytest.mark.parametrize("algorithm", ["sha1", "sha256"])
@hypothesis.given(
    authority=st.integers(0, 9999).map(lambda n: f"github.com/team-{n}/policy"),
    index=st.integers(0, 9999).map(lambda n: f"index-{n}.toml"),
    blobs=st.lists(st.binary(max_size=256), min_size=1, max_size=12),
)
def test_envelope_binds_each_coordinate(
    algorithm: str, authority: str, index: str, blobs: list[bytes]
) -> None:
    """Each generated envelope admits its own request and no substitution."""
    files = {f"ledger-{i}": blob for i, blob in enumerate(blobs)}
    proof = fixtures.make_tree_proof(files | {index: blobs[0]}, algorithm)
    # Both pins resolve. A missing object cannot mask a lost identity check.
    alternate = fixtures.make_tree_proof(files | {index: blobs[0] + b"!"}, algorithm)
    proof.objects.update(alternate.objects)
    expected = proof.objects.copy()
    data = encode_envelope(authority, index, proof)
    restored = decode_envelope(data, authority, proof.commit, index)
    assert restored.commit == proof.commit, "Preserve the exact pin"
    assert restored.objects == expected, "Preserve every object type and byte"
    for request in (
        (authority + "-other", proof.commit, index),
        (authority, alternate.commit, index),
        (authority, proof.commit, "other.toml"),
    ):
        with pytest.raises(ProofError, match=r"^invalid-cache$"):
            decode_envelope(data, *request)


def test_base64_boundary_distinguishes_decoded_size() -> None:
    """One more raw byte still fits the last base64 group."""
    content = b"x" * MIB
    proof = fixtures.make_tree_proof({INDEX: content})
    data = encode_envelope(AUTHORITY, INDEX, proof)
    exact = decode_envelope(data, AUTHORITY, proof.commit, INDEX)
    assert exact.objects == proof.objects, "Admit exactly one MiB"
    envelope = json.loads(data)
    record = envelope["objects"][fixtures.object_id("blob", content)]
    assert record[1] == base64.b64encode(content).decode("ascii"), "Exact width"
    record[1] += "A"
    with pytest.raises(ProofError, match=r"^cache-object-size$"):
        _decode_objects(envelope["objects"])

    larger = fixtures.make_tree_proof({INDEX: content + b"!"})
    with pytest.raises(ProofError, match=r"^object-type-or-size$"):
        larger.verify()
    with pytest.raises(ProofError, match=r"^invalid-cache$"):
        decode_envelope(
            encode_envelope(AUTHORITY, INDEX, larger), AUTHORITY, larger.commit, INDEX
        )


@pytest.mark.parametrize("excess", [0, 1])
def test_decoded_proof_limit_includes_metadata(excess: int) -> None:
    """Count every distinct blob, tree and commit towards the aggregate."""
    files = {str(i): bytes([i]) * MIB for i in range(15)}
    empty = fixtures.make_tree_proof(files | {INDEX: b""})
    metadata = sum(len(raw) for kind, raw in empty.objects.values() if kind != "blob")
    files[INDEX] = b"x" * (MIB - metadata + excess)
    proof = fixtures.make_tree_proof(files)
    total = sum(len(raw) for _, raw in proof.objects.values())
    assert total == 16 * MIB + excess, "Exact decoded proof size"
    data = encode_envelope(AUTHORITY, INDEX, proof)
    if excess:
        with pytest.raises(ProofError, match=r"^cache-total$"):
            _decode_objects(json.loads(data)["objects"])
        with pytest.raises(ProofError, match=r"^invalid-cache$"):
            decode_envelope(data, AUTHORITY, proof.commit, INDEX)
    else:
        restored = decode_envelope(data, AUTHORITY, proof.commit, INDEX)
        assert restored.objects == proof.objects, "Admit the complete proof"


def test_file_boundary_admits_exact_encoded_limit(tmp_path: Path) -> None:
    """Whitespace grows the stored JSON without changing the proof."""
    proof = fixtures.make_proof()
    cache = fixtures.make_cache(tmp_path, proof)
    (entry,) = cache.root.iterdir()
    entry.write_bytes(entry.read_bytes().ljust(32 * MIB))
    restored = cache.load("authority", proof.commit, INDEX)
    assert restored is not None, "Exact file limit permits the cached proof"
    assert restored.commit == proof.commit, "The same generation was selected"
    with entry.open("ab") as stream:
        stream.write(b" ")
    with pytest.raises(ProofError, match=r"^unsafe-cache-entry$"):
        cache.load("authority", proof.commit, INDEX)


@pytest.mark.parametrize("field", ["version", "unexpected"])
def test_envelope_rejects_repeated_or_unknown_field(field: str) -> None:
    """Only the inserted member distinguishes each rejection from a valid proof."""
    proof = fixtures.make_tree_proof({INDEX: b"index"})
    data = encode_envelope(AUTHORITY, INDEX, proof)
    restored = decode_envelope(data, AUTHORITY, proof.commit, INDEX)
    assert restored.objects == proof.objects, "The original proof must be admissible"
    version = json.loads(data)["version"]
    member = json.dumps({field: version}).encode()
    changed = member[:-1] + b"," + data[1:]
    with pytest.raises(ProofError, match=r"^invalid-cache$"):
        decode_envelope(changed, AUTHORITY, proof.commit, INDEX)
