"""Reject malformed cache envelopes and incomplete Git object witnesses."""

import base64
import dataclasses
import json
import os
import typing as typ

import pytest
from test_policy_cache import make_cache, make_proof, object_id

from jobsworth import cache_storage
from jobsworth.cache_files import FileOperations, ProofCache
from jobsworth.git_membership import GitProof
from jobsworth.policy_cache import ProofError

type AuthorityFields = tuple[str, str, str, str]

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
        ("objects", {"f" * 40: ["blob", "A" * 1398108]}),
        (
            "objects",
            {
                object_id("blob", data): ["blob", base64.b64encode(data).decode()]
                for i in range(17)
                for data in [bytes([i]) + bytes(1048575)]
            },
        ),
    ],
)
def test_cache_rejects_envelope_mutations(
    tmp_path: Path, field: str, replacement: object
) -> None:
    """One changed field cannot satisfy the original public cache request."""
    proof = make_proof()
    cache = make_cache(tmp_path, proof)
    entry = next((tmp_path / "cache").iterdir())
    value = json.loads(entry.read_bytes())
    if isinstance(value[field], dict) and isinstance(replacement, dict):
        value[field].update(replacement)
    else:
        value[field] = replacement
    entry.write_text(json.dumps(value))
    with pytest.raises(ProofError):
        cache.load("authority", proof.commit, "policy.toml")


@pytest.mark.parametrize("data", [b"{", b"[]", b"null", b'{"version":1,"version":1}'])
def test_cache_rejects_invalid_json(tmp_path: Path, data: bytes) -> None:
    """Malformed and duplicate-key envelopes fail through public reads."""
    proof = make_proof()
    cache = make_cache(tmp_path, proof)
    next((tmp_path / "cache").iterdir()).write_bytes(data)
    with pytest.raises(ProofError):
        cache.load("authority", proof.commit, "policy.toml")


@pytest.mark.parametrize(
    ("path", "limit"),
    [
        (path, 1048576)
        for path in ("", "/policy.toml", "../policy.toml", "a/./b", "a\\b", "absent")
    ]
    + [("policy.toml", limit) for limit in (-1, True, 0, 1048577)],
)
def test_proof_rejects_invalid_read(path: str, limit: int) -> None:
    """Paths and byte limits are independent admission dimensions."""
    proof = make_proof()
    with pytest.raises(ProofError):
        proof.read_blob(proof.commit, path, limit)


@pytest.mark.parametrize("pin", ["main", "b" * 40, "", "0" * 64])
def test_proof_rejects_wrong_pins(pin: str) -> None:
    """Pin identity remains exact independently of the object contents."""
    with pytest.raises(ProofError):
        make_proof().resolve(pin)


def test_proof_requires_commit_object() -> None:
    """A syntactically valid pin needs its actual commit object."""
    with pytest.raises(ProofError):
        GitProof("a" * 40, {}).resolve("a" * 40)


def test_resolved_source_rejects_rebinding(monkeypatch: pytest.MonkeyPatch) -> None:
    """The acquisition wrapper enforces its selected commit at both ports."""
    from test_authority_modes import Source

    from jobsworth.authority_modes import _Resolved

    source = Source()
    resolved = _Resolved(source, source.proof.commit)
    assert resolved.resolve(source.proof.commit) == source.proof.commit, "Pin"
    with pytest.raises(ProofError, match="resolved-commit-mismatch"):
        resolved.resolve("b" * 40)
    with pytest.raises(ProofError, match="resolved-commit-mismatch"):
        resolved.read_blob("b" * 40, "index.toml", 1048576)
    with pytest.raises(ProofError, match="fixture-commit-mismatch"):
        source.read_blob("b" * 40, "index.toml", 1048576)
    with pytest.raises(ProofError, match="source-limit"):
        source.read_object(source.proof.commit, 0)
    from jobsworth.git_proof_codec import _bounded_reader

    monkeypatch.setattr(Source, "read_object", lambda *_: ("commit", b"xx"))
    for slots, code in [(0, "proof-limit"), (512, "source-limit")]:
        reader = _bounded_reader(source, {}, source.proof._object, (1, 1, slots))
        with pytest.raises(ProofError, match=code):
            reader(source.proof.commit, "commit")


@pytest.mark.parametrize(
    "data", [b"bad", b"100644 x\0short", b"100644 /\0" + bytes(20)]
)
def test_tree_parser_rejects_malformed_entries(data: bytes) -> None:
    """Malformed, truncated and invalid-name entries remain distinguishable."""
    from jobsworth.git_proof_codec import _entries

    with pytest.raises(ProofError):
        _entries(data, 20)


@pytest.mark.parametrize("header", [b"parent bad", b"tree \xff"])
def test_commit_parser_rejects_invalid_headers(header: bytes) -> None:
    """A verified object still needs a parseable root tree header."""
    from jobsworth.git_proof_codec import _commit_tree_id

    with pytest.raises(ProofError):
        _commit_tree_id(lambda _identifier, _kind: header, "a" * 40)


@pytest.mark.parametrize("kind", ["tag", "tree"])
def test_proof_rejects_wrong_commit_type(kind: str) -> None:
    """Object kind remains part of its verified identity."""
    proof = make_proof()
    proof.objects[proof.commit] = (kind, proof.objects[proof.commit][1])
    with pytest.raises(ProofError):
        proof.verify()


@pytest.mark.parametrize(
    "selection",
    [
        ("local-only", "github.com/e/p", "", ""),
        ("live", "bad", "main", "index.toml"),
        ("pinned", "github.com/e/p", "main", "index.toml"),
        ("live", "github.com/e/p", "main", "index.toml"),
    ],
)
def test_mode_rejects_invalid_requests(
    selection: AuthorityFields, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Invalid mode inputs fail before authority acquisition."""
    from test_authority_modes import Source

    from jobsworth.authority_modes import AuthorityRequest
    from jobsworth.authority_wiring import acquire_authority

    source = Source()
    monkeypatch.setattr(
        Source,
        "read_blob",
        lambda obj, *args: obj.proof.read_blob(*args).replace(b"Synthetic", b"Changed"),
    )
    selected = acquire_authority(
        AuthorityRequest(*selection), source, make_cache(tmp_path)
    )
    assert selected.status == "incomplete", "Contradictory inputs cannot authorize"
    assert selected.snapshot is None, "No partial central snapshot"


def test_cache_rejects_public_directory(tmp_path: Path) -> None:
    """Cache ownership privacy is checked before entry access."""
    cache = make_cache(tmp_path)
    cache.root.chmod(0o755)
    with pytest.raises(ProofError, match="unsafe-cache-directory"):
        cache.load("authority", "a" * 40, "policy.toml")


def test_private_entry_required(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Entry permissions cannot widen the cache's data access contract."""
    proof = make_proof()
    cache = make_cache(tmp_path, proof)
    next(cache.root.iterdir()).chmod(0o644)
    with pytest.raises(ProofError, match="unsafe-cache-entry"):
        cache.load("authority", proof.commit, "policy.toml")

    monkeypatch.setattr("jobsworth.cache_codec.ENCODED_LIMIT", 1)
    with pytest.raises(ProofError, match="cache-size"):
        cache.store("authority", "policy.toml", proof)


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
    from jobsworth.git_proof_codec import _collect_path

    with pytest.raises(ProofError, match="regular-file-required"):
        _collect_path(
            lambda _identifier, _kind: b"120000 x\0" + bytes(20), "a" * 40, ["x"], 20
        )


def test_interruption_after_replace_remains_interruption(tmp_path: Path) -> None:
    """Cleanup of an already renamed temporary file cannot mask interruption."""
    from test_authority_modes import Source

    source = Source()
    cache = make_cache(tmp_path)
    replacement = os.replace

    def interrupted_replace(
        src: str, dst: str, *, src_dir_fd: int, dst_dir_fd: int
    ) -> None:
        """Publish the complete generation, then inject interruption.

        Raises
        ------
        KeyboardInterrupt
            Exercise cleanup after a completed atomic replacement.
        """
        replacement(src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)
        raise KeyboardInterrupt

    cache = ProofCache(
        cache.root, operations=FileOperations(replace=interrupted_replace)
    )
    with pytest.raises(KeyboardInterrupt):
        cache.store("authority", "index.toml", source.proof)
    restored = cache.load("authority", source.proof.commit, "index.toml")
    assert restored is not None, "Readers may retain the fully published generation"


def test_cache_detects_growth_after_metadata_admission(tmp_path: Path) -> None:
    """File growth between metadata inspection and reading remains bounded."""
    from jobsworth.cache_storage import _is_safe_cache_file

    proof = make_proof()
    cache = make_cache(tmp_path, proof)
    entry = next(cache.root.iterdir())

    def grow_after_stat(info: os.stat_result) -> bool:
        """Inject a writer's append after the real metadata check.

        Returns
        -------
        bool
            The admission result for the original, unchanged file metadata.
        """
        admitted = _is_safe_cache_file(info)
        assert admitted, "The original cache entry must satisfy every metadata check"
        with entry.open("ab") as stream:
            stream.truncate(cache_storage.ENCODED_LIMIT + 1)
        return admitted

    cache = ProofCache(
        cache.root, operations=FileOperations(inspect_entry=grow_after_stat)
    )
    with pytest.raises(ProofError, match="cache-size"):
        cache.load("authority", proof.commit, "policy.toml")


@pytest.mark.parametrize("missing", ["index.toml", "ledger.toml"])
def test_public_load_requires_every_policy_blob(tmp_path: Path, missing: str) -> None:
    """Valid retained hashes cannot hide a missing required policy document."""
    from test_authority_modes import Source

    source = Source()
    cache = make_cache(tmp_path)
    cache.store("authority", "index.toml", source.proof)
    entry = next(cache.root.iterdir())
    value = json.loads(entry.read_bytes())
    content = source.proof.read_blob(source.proof.commit, missing, 1048576)
    del value["objects"][object_id("blob", content)]
    entry.write_text(json.dumps(value))
    with pytest.raises(ProofError, match="missing-object"):
        cache.load("authority", source.proof.commit, "index.toml")
    del source.proof.objects[object_id("blob", content)]
    with pytest.raises(ProofError, match="missing-object"):
        cache.store("authority", "index.toml", source.proof)


def test_public_load_refuses_fifo_without_waiting(tmp_path: Path) -> None:
    """Nonblocking admission rejects a FIFO before any read or writer wait."""
    from jobsworth.cache_codec import cache_key

    cache = make_cache(tmp_path)
    os.mkfifo(cache.root / cache_key("authority", "a" * 40, "index.toml"), 0o600)
    with pytest.raises(ProofError, match="unsafe-cache-entry"):
        cache.load("authority", "a" * 40, "index.toml")


@pytest.mark.parametrize("width", [12, 64])
def test_bad_pin_never_touches_ports(width: int) -> None:
    """A short pin or a non-hex digit in a long pin fails before lookup."""
    from test_authority_modes import Source, TracedCache

    from jobsworth.authority_modes import AuthorityRequest
    from jobsworth.authority_wiring import acquire_authority

    source = Source()
    cache = TracedCache("warm", source.proof)
    ref = source.proof.commit[:12] if width == 12 else "a" * 63 + "z"
    request = AuthorityRequest("pinned", "github.com/example/policy", ref, "index.toml")
    result = acquire_authority(request, source, cache)
    assert (result.status, result.diagnostic, result.snapshot) == (
        "incomplete",
        "full-commit-required",
        None,
    ), "Refuse an invalid pin at request admission"
    assert (source.resolutions, source.reads, cache.loads, cache.stores) == (
        0,
        0,
        0,
        0,
    ), "Never consult ports for a malformed pin"


def test_publication_refuses_authority_substitution() -> None:
    """An independently valid authority cannot adopt another pending proof."""
    from test_authority_modes import Source, TracedCache

    from jobsworth.authority_modes import (
        AuthorityRequest,
        PendingPublication,
        publish_proof,
        query_authority,
    )
    from jobsworth.authority_wiring import membership_services

    source = Source()
    cache = TracedCache("cold", source.proof)
    request = AuthorityRequest(
        "pinned", "github.com/example/policy", source.proof.commit, "index.toml"
    )
    pending = query_authority(request, source, cache, services=membership_services())
    assert isinstance(pending, PendingPublication), "Cold acquisition"
    other = dataclasses.replace(request, authority="github.com/example/other")
    result = publish_proof(
        dataclasses.replace(pending, request=other),
        cache,
        services=membership_services(),
    )
    assert (cache.stores, result.diagnostic) == (0, "publication-request-mismatch"), (
        "Do not rebind"
    )
    switched = dataclasses.replace(request, ref="1" * 64)
    refused = publish_proof(
        dataclasses.replace(pending, request=switched),
        cache,
        services=membership_services(),
    )
    assert (refused.diagnostic, refused.cache, refused.snapshot, cache.stores) == (
        "resolved-commit-mismatch",
        "publication-failed",
        None,
        0,
    ), "Refuse a different full commit before replay or publication"
    assert publish_proof(
        pending, cache, services=membership_services()
    ).revocation_unchecked, "Pin remains historical"
