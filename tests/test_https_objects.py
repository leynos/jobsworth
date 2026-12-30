"""Check Git loose-object bounds independently of TLS and cache storage.

Build exact Git frames from the existing authority proof fixture and exercise
the raw reader as well as policy path membership after branch selection.
"""

import typing as typ
import zlib
from unittest import mock

import pytest
from hypothesis import given
from hypothesis import strategies as st
from test_policy_cache import make_central_authority_proof

from jobsworth import https_objects
from jobsworth.https_objects import LooseObjects
from jobsworth.policy_cache import ProofError

if typ.TYPE_CHECKING:
    from jobsworth.git_membership import GitProof

PREFIX = "/org/policy.git"


def loose_files(proof: GitProof) -> dict[str, bytes]:
    """Encode a Git fixture as paths served by a static origin.

    Returns
    -------
    dict[str, bytes]
        A branch file and compressed objects.
    """
    files = {f"{PREFIX}/refs/heads/main": f"{proof.commit}\n".encode()}
    for oid, (kind, data) in proof.objects.items():
        frame = f"{kind} {len(data)}\0".encode() + data
        files[f"{PREFIX}/objects/{oid[:2]}/{oid[2:]}"] = zlib.compress(frame)
    return files


@pytest.mark.parametrize("ref", ["main", "refs/heads/main"])
def test_branch_move(ref: str) -> None:
    """Keep immutable object reads on the selected commit without retransfers."""
    proof = make_central_authority_proof()
    files = loose_files(proof)
    get = mock.Mock(side_effect=lambda path, _limit: files.pop(path))
    source = LooseObjects(get, PREFIX)
    commit = source.resolve(ref)
    assert commit == proof.commit, "Unexpected selected revision"
    expected = proof.read_blob(commit, "index.toml", 4096)
    assert source.read_blob(commit, "index.toml", 4096) == expected, "Wrong index"
    assert source.read_object(commit, 4096) == proof.objects[commit], "Lost commit"
    with pytest.raises(ProofError, match="object-limit"):
        source.read_object(commit, 0)


@pytest.mark.parametrize(
    "name",
    [
        "HEAD",
        "refs/tags/a",
        "../main",
        "a//b",
        "foo..bar",
        ".hidden",
        "a.lock",
        "x?y",
        "x#y",
        "a.",
        "a/",
        "-x",
        "a" * 40,
        "refs/heads/",
        "a/.x",
    ],
)
def test_invalid_branch(name: str) -> None:
    """Invalid branch selectors fail before a request is made."""
    get = mock.Mock()
    with pytest.raises(ProofError, match="https-branch"):
        LooseObjects(get, PREFIX).resolve(name)
    get.assert_not_called()


@pytest.mark.parametrize(
    "body", [b"", b"0" * 40, b"f" * 40 + b"\nextra", b"A" * 40 + b"\n"]
)
def test_bad_branch_body(body: bytes) -> None:
    """Do not trim, dereference or repair invalid ref files."""
    with pytest.raises(ProofError, match="https-ref"):
        LooseObjects(mock.Mock(return_value=body), PREFIX).resolve("main")


@pytest.mark.parametrize(
    "frame",
    [b"tag 1\0x", b"blob 01\0x", b"blob 2\0x", b"blob 1x", b"tree -1\0", b"blob 1\0x"],
)
def test_bad_object(frame: bytes) -> None:
    """Even a valid loose object must match the requested ID."""
    source = LooseObjects(mock.Mock(return_value=zlib.compress(frame)), PREFIX)
    with pytest.raises(ProofError):
        source.read_object("a" * 40, 100)


@pytest.mark.parametrize(
    "bad",
    [
        b"bad",
        zlib.compress(b"blob 0\0")[:-1],
        zlib.compress(b"blob 0\0") * 2,
        zlib.compress(bytes(10000)),
    ],
)
def test_bad_compression(bad: bytes) -> None:
    """Reject malformed streams, truncated data, surplus streams and overflow."""
    with pytest.raises(ProofError, match="https-compression"):
        LooseObjects(mock.Mock(return_value=bad), PREFIX).read_object("1" * 40, 32)


@given(st.binary(min_size=1, max_size=1024))
def test_exact_expansion(payload: bytes) -> None:
    """A blob fitting the limit must fail under a one-byte smaller allowance."""
    compressed = zlib.compress(f"blob {len(payload)}\0".encode() + payload)
    result = https_objects.decode_loose(compressed, len(payload))
    assert result == ("blob", payload), "The complete payload must survive"
    with pytest.raises(ProofError):
        https_objects.decode_loose(compressed, len(payload) - 1)


def test_cumulative_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    """Deny the first excess byte across distinct records, even on a valid proof."""
    proof = make_central_authority_proof()
    files = loose_files(proof)
    total = sum(len(data) for _, data in proof.objects.values())
    for allowance in (total, total - 1):
        monkeypatch.setattr(https_objects, "PROOF_LIMIT", allowance)
        get = mock.Mock(side_effect=lambda path, _limit: files[path])
        source = LooseObjects(get, PREFIX)
        *initial, last = proof.objects
        for oid in initial:
            source.read_object(oid, 4096)
        if allowance == total:
            assert source.read_object(last, 4096) == proof.objects[last], "Lost bytes"
        else:
            with pytest.raises(ProofError):
                source.read_object(last, 4096)


def test_count_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    """An excess identifier cannot start a second request."""
    proof = make_central_authority_proof()
    files = loose_files(proof)
    get = mock.Mock(side_effect=lambda path, _limit: files[path])
    monkeypatch.setattr(https_objects, "MAX_OBJECTS", 1)
    source = LooseObjects(get, PREFIX)
    first, second, *_ = proof.objects
    source.read_object(first, 4096)
    with pytest.raises(ProofError, match="proof-limit"):
        source.read_object(second, 4096)
    with pytest.raises(ProofError, match="invalid-object-id"):
        source.read_object("../x", 4096)
    get.assert_called_once()
