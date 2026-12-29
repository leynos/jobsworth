"""Exercise trust modes against an independent in-memory Git authority."""

import dataclasses
import hashlib
import typing as typ

import pytest

from jobsworth.authority_modes import AuthorityRequest, select_authority
from jobsworth.cache_files import ProofCache
from jobsworth.policy_cache import GIT_SHA1_NAME, GitProof, ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path


def _object(kind: str, data: bytes) -> str:
    """Build fixture Git identity independently of production hashing.

    Returns
    -------
    str
        The Git-compatible object identifier.
    """
    content = kind.encode() + b" " + str(len(data)).encode() + b"\0" + data
    return hashlib.new(GIT_SHA1_NAME, content, usedforsecurity=False).hexdigest()


def _authority() -> Source:
    """Build an object graph containing an index and a central ledger.

    Returns
    -------
    Source
        The test authority with an index and ledger in one commit.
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
    objects = {}
    entries = []
    for name, content in [("index.toml", index), ("ledger.toml", ledger)]:
        oid = _object("blob", content)
        objects[oid] = ("blob", content)
        entries.append(b"100644 " + name.encode() + b"\0" + bytes.fromhex(oid))
    tree = b"".join(entries)
    tree_id = _object("tree", tree)
    objects[tree_id] = ("tree", tree)
    commit = b"tree " + tree_id.encode() + b"\n\nfixture\n"
    commit_id = _object("commit", commit)
    objects[commit_id] = ("commit", commit)
    return Source(GitProof(commit_id, objects))


@dataclasses.dataclass(slots=True)
class Source:
    """Expose raw objects with independently counted mutable ref lookups."""

    proof: GitProof
    resolutions: int = 0
    available: bool = True

    def resolve(self, ref: str) -> str:
        """Resolve a named ref or fail, regardless of cached availability.

        Returns
        -------
        str
            The immutable fixture commit.

        Raises
        ------
        ProofError
            The authority has been marked unavailable.
        """
        self.resolutions += 1
        if not self.available:
            raise ProofError("authority-unavailable")
        return self.proof.commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read exact membership-verified bytes from this fixture.

        Returns
        -------
        bytes
            The matching blob content.

        Raises
        ------
        ProofError
            The request differs from the selected immutable commit.
        """
        if commit != self.proof.commit:
            raise ProofError("fixture-commit-mismatch")
        return self.proof.read_blob(commit, path, limit)

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Supply raw bounded immutable object evidence.

        Returns
        -------
        tuple[str, bytes]
            The Git object type and content.

        Raises
        ------
        ProofError
            The object exceeds the requested limit.
        """
        kind, data = self.proof.objects[object_id]
        if len(data) > limit:
            raise ProofError("source-limit")
        return kind, data


def test_warm_cache_cannot_hide_live_outage(tmp_path: Path) -> None:
    """Live resolution must happen even after a complete cached success."""
    source = _authority()
    cache = ProofCache(tmp_path / "cache")
    selected = select_authority(
        AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
        source,
        cache,
    )
    assert selected.snapshot is not None, (
        "Cache evidence must preserve the tested contract"
    )
    assert len(selected.snapshot.documents) == 2, (
        "Cache evidence must preserve the tested contract"
    )
    assert source.resolutions == 1, "Cache evidence must preserve the tested contract"
    source.available = False
    with pytest.raises(ProofError, match="authority-unavailable"):
        select_authority(
            AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
            source,
            cache,
        )
    pinned = select_authority(
        AuthorityRequest(
            "pinned",
            "github.com/example/policy",
            selected.snapshot.commit,
            "index.toml",
        ),
        source,
        cache,
    )
    assert pinned.snapshot == selected.snapshot, (
        "Cache evidence must preserve the tested contract"
    )
    assert pinned.revocation_unchecked, (
        "Cache evidence must preserve the tested contract"
    )


def test_local_only_never_touches_poisoned_ports(tmp_path: Path) -> None:
    """Explicit local mode performs no authority or cache access."""
    source = _authority()
    cache = ProofCache(tmp_path / "cache")
    selected = select_authority(
        AuthorityRequest("local-only", "", "", ""), source, cache
    )
    assert selected.snapshot is None, "Cache evidence must preserve the tested contract"
    assert not selected.revocation_unchecked, (
        "Cache evidence must preserve the tested contract"
    )
    assert source.resolutions == 0, "Cache evidence must preserve the tested contract"
