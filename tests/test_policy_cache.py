"""Exercise Git membership proofs independently of policy decisions."""

import base64
import errno
import hashlib
import json
import typing as typ

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.cache_files import ProofCache
from jobsworth.git_membership import GitProof
from jobsworth.git_proof_codec import GIT_SHA1_NAME
from jobsworth.policy_cache import ProofError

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


CENTRAL_PROOF = make_central_authority_proof()
FIXTURE_BLOB = CENTRAL_PROOF.read_blob(CENTRAL_PROOF.commit, "index.toml", 1048576)


def make_proof(blob: bytes = FIXTURE_BLOB, path: str = "policy.toml") -> GitProof:
    """Build a minimal commit and regular-file tree witness.

    Returns
    -------
    GitProof
        The commit, root tree and requested blob.
    """
    files = {path: blob}
    if blob == FIXTURE_BLOB:
        files["ledger.toml"] = CENTRAL_PROOF.read_blob(
            CENTRAL_PROOF.commit, "ledger.toml", 1048576
        )
    return make_tree_proof(files)


def make_cache(root: Path, proof: GitProof | None = None) -> ProofCache:
    """Create a private cache, optionally initialized with valid policy evidence.

    Returns
    -------
    ProofCache
        The cache used by the public read and write tests.
    """
    directory = root / "cache"
    directory.mkdir(mode=0o700)
    cache = ProofCache(directory)
    if proof is not None:
        cache.store("authority", "policy.toml", proof)
    return cache


def test_proof_rejects_recomputed_blob_without_tree_membership(tmp_path: Path) -> None:
    """A self-consistent replacement blob cannot inherit an old cached commit."""
    proof = make_proof()
    cache = make_cache(tmp_path)
    _assert_cache_round_trip(cache, proof)
    entry = next(cache.root.iterdir())
    value = json.loads(entry.read_bytes())
    del value["objects"][object_id("blob", FIXTURE_BLOB)]
    raw = b"replacement"
    value["objects"][object_id("blob", raw)] = ["blob", base64.b64encode(raw).decode()]
    entry.write_text(json.dumps(value))
    with pytest.raises(ProofError, match="missing-object"):
        cache.load("github.com/example/policy", proof.commit, "policy.toml")


def _assert_cache_round_trip(cache: ProofCache, proof: GitProof) -> None:
    """Store and reread the same policy proof through the public cache."""
    cache.store("github.com/example/policy", "policy.toml", proof)
    loaded = cache.load("github.com/example/policy", proof.commit, "policy.toml")
    assert loaded is not None, "Stored proof must be readable"
    restored = loaded.read_blob(proof.commit, "policy.toml", 1048576)
    assert restored == FIXTURE_BLOB, "Retain original blob bytes"


def test_cache_round_trip_and_mutation(tmp_path: Path) -> None:
    """The public cache path rejects modified bytes and wrong request metadata."""
    proof = make_proof()
    cache = make_cache(tmp_path)
    _assert_cache_round_trip(cache, proof)
    other = cache.load("github.com/other/policy", proof.commit, "policy.toml")
    assert other is None, "Separate authority cache"
    entry = next((tmp_path / "cache").iterdir())
    entry.write_bytes(
        entry.read_bytes().replace(
            base64.b64encode(FIXTURE_BLOB), base64.b64encode(b"changed")
        )
    )
    with pytest.raises(ProofError):
        cache.load("github.com/example/policy", proof.commit, "policy.toml")


def test_cache_rejects_symlink_entry(tmp_path: Path) -> None:
    """Cache lookup never follows a linked entry."""
    from jobsworth.cache_codec import cache_key

    cache = make_cache(tmp_path)
    target = tmp_path / "target"
    target.write_text("{}")
    (tmp_path / "cache" / cache_key("authority", "a" * 40, "index.toml")).symlink_to(
        target
    )
    with pytest.raises(OSError, match=rf"\[Errno {errno.ELOOP}\]") as caught:
        cache.load("authority", "a" * 40, "index.toml")
    assert caught.value.errno == errno.ELOOP, "Reject the link before reading"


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
    restored = proof.read_blob(commit_id, "policy.toml", 1048576)
    assert restored == content, "Proven blob bytes must survive"
    proof.objects[blob_id] = ("blob", content + b"changed")
    with pytest.raises(ProofError, match="object-digest"):
        proof.read_blob(commit_id, "policy.toml", 1048576)


@pytest.mark.parametrize("width", [20, 32])
@given(
    names=st.lists(
        st.from_regex(rb"[a-z][a-z0-9]{0,8}", fullmatch=True),
        min_size=1,
        max_size=6,
        unique=True,
    ),
    raw=st.binary(min_size=32, max_size=32),
)
def test_generated_tree_frames(width: int, names: list[bytes], raw: bytes) -> None:
    """Exact framing preserves every entry and rejects even one missing byte."""
    from jobsworth.git_proof_codec import _entries

    ids = {name: bytes([index]) + raw[1:width] for index, name in enumerate(names)}
    data = b"".join(b"100644 " + name + b"\0" + oid for name, oid in ids.items())
    expected = {name: (b"100644", oid.hex()) for name, oid in ids.items()}
    assert _entries(data, width) == expected, "Preserve exact name and object width"
    for broken in (data[:-1], data + b"100644 extra", data + data):
        with pytest.raises(ProofError, match="invalid-tree"):
            _entries(broken, width)


def test_mode_service_accepts_document_only_membership() -> None:
    """Injected membership can collect admitted documents without raw Git reads."""
    from jobsworth.authority import acquire_snapshot
    from jobsworth.authority_modes import (
        AuthorityRequest,
        PendingPublication,
        _Resolved,
        query_authority,
    )
    from jobsworth.verified_cache import EnvelopeStorage, VerifiedCache

    proof = make_central_authority_proof()
    source = _Resolved(proof, proof.commit)
    request = AuthorityRequest(
        "pinned", "github.com/example/policy", proof.commit, "index.toml"
    )
    data: dict[str, bytes] = {}
    cache = VerifiedCache(EnvelopeStorage(data.get, data.__setitem__), acquire_snapshot)
    import dataclasses

    from jobsworth.authority_wiring import acquire_authority, membership_services

    services = membership_services()
    missing = query_authority(request, source, cache, services=services)
    assert not isinstance(missing, PendingPublication), "Raw Git is unavailable"
    assert missing.diagnostic == "missing-membership-source", "No implicit evidence"
    services = dataclasses.replace(
        services, collect=lambda documents, _snapshot: documents
    )
    selected = query_authority(request, source, cache, services=services)
    assert isinstance(selected, PendingPublication), "Injected adapter selected"
    assert selected.proof is source, "Opaque document source"
    with pytest.raises(ProofError, match="unsupported-membership"):
        cache.store(request.authority, request.index, source)
    assert not data, "Git storage rejects an unsupported witness"
    injected = dataclasses.replace(
        services, collect=lambda _documents, _snapshot: proof
    )
    published = acquire_authority(request, source, cache, admit=injected)
    assert published.cache == "published", "Orchestrator uses injected collector"
    assert published.snapshot is not None, "Successful replay exposes the snapshot"
    assert len(data) == 1, "Exactly one generation was published"


def test_opaque_storage_roundtrip() -> None:
    """A byte-only adapter can round-trip verified evidence without files."""
    from jobsworth.authority import acquire_snapshot
    from jobsworth.verified_cache import EnvelopeStorage, VerifiedCache

    data: dict[str, bytes] = {}
    storage = EnvelopeStorage(data.get, data.__setitem__)
    cache = VerifiedCache(storage, acquire_snapshot)
    proof = make_central_authority_proof()
    authority = "github.com/example/policy"
    cache.store(authority, "index.toml", proof)
    assert len(data) == 1, "Exactly one envelope"
    assert cache.load(authority, proof.commit, "index.toml") == proof, "Replayed proof"


def test_pure_query_imports_without_concrete_adapters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An injected query needs no filesystem, Git or TOML adapter at import time."""
    import importlib
    import sys
    from contextlib import nullcontext
    from unittest import mock

    from test_authority_modes import Source, TracedCache

    import jobsworth

    source = Source()
    cache = TracedCache("warm", source.proof)
    for name in (
        "authority_modes",
        "authority_wiring",
        "authority",
        "git_authority",
        "git_membership",
        "git_proof_codec",
        "cache_files",
        "cache_storage",
    ):
        monkeypatch.delattr(jobsworth, name, raising=False)
        module = f"jobsworth.{name}"
        if name == "authority_modes":
            monkeypatch.delitem(sys.modules, module, raising=False)
        else:
            monkeypatch.setitem(sys.modules, module, None)
    modes = importlib.import_module("jobsworth.authority_modes")
    request = modes.AuthorityRequest(
        "pinned", "github.com/example/policy", source.proof.commit, "index.toml"
    )

    reject = mock.Mock(side_effect=ProofError("injected"))
    services = modes.MembershipServices(
        reject, lambda *_: source.proof, lambda _: nullcontext()
    )
    result = modes.query_authority(request, source, cache, services=services)
    reject.assert_called_once()
    assert isinstance(result, modes.AuthoritySelection), "Rejection cannot publish"
    assert result.diagnostic == "injected", (
        "An injected policy decision must reach the caller"
    )
    assert cache.loads == 1, "The fake port must actually serve a warm proof"
