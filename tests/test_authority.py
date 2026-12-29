"""Exercise coherent authority acquisition with disposable Git evidence."""

import dataclasses
import hashlib
import typing as typ

import pytest
from cuprum import ExecutionContext, scoped, sh
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.authority import AuthorityError, acquire_snapshot
from jobsworth.git_authority import LocalGitAuthority
from jobsworth.git_commands import CATALOGUE, GIT

if typ.TYPE_CHECKING:
    from pathlib import Path

INDEX = b"""schema_version = 1
namespace = "central"
exception_files = ["first.toml", "second.toml"]
[groups]
products = ["github.com/example/product"]
[guardrails]
allow_local_exceptions = true
max_exception_days = 90
max_local_exception_days = 30
"""
LEDGER = b"""schema_version = 1
document_type = "central-exceptions"
namespace = "central"
exceptions = []
"""


@dataclasses.dataclass(slots=True)
class MemoryAuthority:
    """Record immutable object reads independently of branch movement."""

    files: dict[str, bytes]
    commits: list[str] = dataclasses.field(default_factory=list)
    resolutions: int = 0
    references: list[str] = dataclasses.field(default_factory=list)

    def resolve(self, ref: str) -> str:
        """Resolve once to an immutable witness.

        Returns
        -------
        object
            The validated result described above.
        """
        self.references.append(ref)
        self.resolutions += 1
        return "a" * 40

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read an object while checking the caller's remaining bound.

        Returns
        -------
        object
            The validated result described above.

        Raises
        ------
        AuthorityError
            Policy or object evidence violates the required contract.
        """
        self.commits.append(commit)
        content = self.files[path]
        if len(content) > limit:
            raise AuthorityError("object-limit")
        return content


@pytest.fixture
def authority() -> MemoryAuthority:
    """Supply a valid authority with two independently retrieved ledgers.

    Returns
    -------
    object
        The validated result described above.
    """
    return MemoryAuthority({
        "index.toml": INDEX,
        "first.toml": LEDGER,
        "second.toml": LEDGER,
    })


def test_resolves_once_and_preserves_every_original_byte(
    authority: MemoryAuthority,
) -> None:
    """Moving refs cannot affect object reads after resolution."""
    snapshot = acquire_snapshot(authority, "main", "index.toml")
    assert authority.resolutions == 1, "ref resolved twice"
    assert set(authority.commits) == {"a" * 40}, "mixed commits"
    assert tuple(document.content for document in snapshot.documents) == (
        INDEX,
        LEDGER,
        LEDGER,
    ), "raw bytes changed"
    assert (
        snapshot.documents[0].digest == "sha256:" + hashlib.sha256(INDEX).hexdigest()
    ), "digest changed"
    assert snapshot.commit == "a" * 40, "commit changed"


@pytest.mark.parametrize("replacement", [b"invalid = true", b"schema_version = 'bad'"])
def test_invalid_last_document_never_publishes(
    authority: MemoryAuthority, replacement: bytes
) -> None:
    """A valid first ledger cannot hide a rejected final ledger."""
    authority.files["second.toml"] = replacement
    with pytest.raises(AuthorityError):
        acquire_snapshot(authority, "main", "index.toml")


@pytest.mark.parametrize(
    "path", ["../bad", "/bad", "a//b", "./a", "a/../b", "a\\b", ""]
)
def test_noncanonical_paths_fail_before_read(
    authority: MemoryAuthority, path: str
) -> None:
    """Index paths never escape or alias an authority document."""
    authority.files["index.toml"] = INDEX.replace(b"first.toml", path.encode())
    with pytest.raises(AuthorityError):
        acquire_snapshot(authority, "main", "index.toml")
    assert len(authority.commits) == 1, "unsafe path fetched"


def test_aggregate_bound_includes_index(authority: MemoryAuthority) -> None:
    """A collection of individually small documents can exceed the total."""
    with pytest.raises(AuthorityError):
        acquire_snapshot(
            authority, "main", "index.toml", total_limit=len(INDEX) + len(LEDGER)
        )


@pytest.mark.parametrize(
    "change",
    [
        (b'"second.toml"', b'"first.toml"'),
        (
            b'"github.com/example/product"',
            b'"github.com/example/product", "github.com/example/product"',
        ),
        (b'namespace = "central"', b'namespace = "other"'),
    ],
)
def test_duplicate_paths_members_and_namespace_rejected(
    authority: MemoryAuthority, change: tuple[bytes, bytes]
) -> None:
    """Index and ledger relationships are validated as one transaction."""
    authority.files["index.toml"] = INDEX.replace(*change)
    with pytest.raises(AuthorityError):
        acquire_snapshot(authority, "main", "index.toml")


def git(repository: Path, *args: str) -> str:
    """Run controlled fixture-only Git commands and return their output.

    Returns
    -------
    object
        The validated result described above.
    """
    with scoped(catalogue=CATALOGUE):
        result = sh.make(GIT)("-C", str(repository), *args).run_sync(
            context=ExecutionContext(),
            timeout=10,
        )
    assert result.ok, "fixture Git failed"
    return (result.stdout or "").strip()


@pytest.fixture
def git_repository(tmp_path: Path) -> Path:
    """Initialize an isolated Git repository with an inert commit identity.

    Returns
    -------
    Path
        An empty repository ready for fixture commits.
    """
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "user.email", "fixture@example.invalid")
    return tmp_path


def commit_changes(repository: Path, message: str) -> None:
    """Commit fixture changes to make them available through Git objects."""
    git(repository, "add", ".")
    git(repository, "commit", "-qm", message)


def test_real_git_commit_survives_branch_movement(git_repository: Path) -> None:
    """A real local repository supplies immutable commit and blob witnesses."""
    (git_repository / "index.toml").write_bytes(INDEX)
    for name in ("first.toml", "second.toml"):
        (git_repository / name).write_bytes(LEDGER)
    commit_changes(git_repository, "Initial")
    source = LocalGitAuthority(git_repository / ".git")
    git(git_repository, "branch", "authority-witness")
    commit = source.resolve("authority-witness")
    for object_id, kind in (
        (commit, "commit"),
        (git(git_repository, "rev-parse", "HEAD^{tree}"), "tree"),
    ):
        assert source.read_object(object_id, 1048576)[0] == kind, "object kind changed"
    with pytest.raises(AuthorityError, match="invalid-object-limit"):
        source.read_object(commit, 1048577)
    (git_repository / "second.toml").write_bytes(b"invalid")
    commit_changes(git_repository, "Move")
    assert source.read_blob(commit, "second.toml", 1024) == LEDGER, "old blob changed"
    assert (
        source.read_blob(source.resolve("HEAD"), "second.toml", 1024) == b"invalid"
    ), "new blob missing"
    with pytest.raises(AuthorityError):
        source.read_blob(commit, "second.toml", 1)
    with pytest.raises(AuthorityError):
        source.resolve("HEAD:second.toml")


def grant(identifier: str, *, group: str = "products") -> bytes:
    """Build an inert reviewed-record fixture without creating real policy.

    Returns
    -------
    object
        The validated result described above.
    """
    return LEDGER.replace(
        b"exceptions = []",
        f"""[[exceptions]]
id = "{identifier}"
state = "draft"
category = "misconfiguration"
owner = "example"
reviewed_by = "example"
issue = "https://example.invalid/1"
rationale = "Fixture"
removal_criteria = "Fixture removal"
created_at = "2026-01-01T00:00:00Z"
reviewed_at = "2026-01-01T00:00:00Z"
expires_at = "2026-02-01T00:00:00Z"
[exceptions.scope]
kind = "group"
groups = ["{group}"]
[exceptions.match]
identifier = "checkov:CKV_GHA_2"
[exceptions.match.subject]
type = "file"
path = "ci.yml"
content_digest = "sha256:{"0" * 64}"
""".encode(),
    )


def test_qualified_ids_unique_across_documents(authority: MemoryAuthority) -> None:
    """A second valid grant proves that global duplicate detection is active."""
    authority.files["first.toml"] = grant("FIRST")
    authority.files["second.toml"] = grant("SECOND")
    assert len(acquire_snapshot(authority, "main", "index.toml").documents) == 3, (
        "ledger missing"
    )
    authority.files["second.toml"] = grant("FIRST")
    with pytest.raises(AuthorityError, match="duplicate-qualified-id"):
        acquire_snapshot(authority, "main", "index.toml")


def test_unknown_group_cannot_publish(authority: MemoryAuthority) -> None:
    """A valid ledger referring to an undeclared group is rejected."""
    authority.files["second.toml"] = grant("FIRST", group="unknown")
    with pytest.raises(AuthorityError, match="unknown-group"):
        acquire_snapshot(authority, "main", "index.toml")


def test_symlink_blob_is_rejected(git_repository: Path) -> None:
    """Git symlink entries cannot become central policy documents."""
    (git_repository / "ledger.toml").symlink_to("/etc/passwd")
    commit_changes(git_repository, "Symlink")
    source = LocalGitAuthority(git_repository / ".git")
    with pytest.raises(AuthorityError, match="regular-blob-required"):
        source.read_blob(source.resolve("HEAD"), "ledger.toml", 1024)


@pytest.mark.parametrize("limit", [True, 8388609, 0, -1])
def test_aggregate_limit_cannot_be_raised(
    authority: MemoryAuthority, limit: int
) -> None:
    """The configurable limit can tighten the immutable resource ceiling."""
    with pytest.raises(AuthorityError, match="invalid-acquisition"):
        acquire_snapshot(authority, "main", "index.toml", total_limit=limit)
    assert authority.resolutions == 0, "invalid request resolved"


@given(
    st.permutations((
        "github.com/example/a",
        "github.com/example/b",
        "github.com/example/c",
    ))
)
def test_group_order_never_changes_membership(members: list[str]) -> None:
    """Every generated member order normalizes to the same exact group."""
    literal = ", ".join('"' + member + '"' for member in members).encode()
    content = INDEX.replace(b'"github.com/example/product"', literal)
    source = MemoryAuthority({
        "index.toml": content,
        "first.toml": LEDGER,
        "second.toml": LEDGER,
    })
    snapshot = acquire_snapshot(source, "main", "index.toml")
    assert snapshot.groups == (("products", tuple(sorted(members))),), (
        "group order changed"
    )


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (b"schema_version = 1", b"schema_version = 2"),
        (b"schema_version = 1", b"schema_version = ["),
        (b"schema_version = 1", b"\xff"),
        (b'["first.toml", "second.toml"]', b"[" + b'"a",' * 129 + b"]"),
        (b'[groups]\nproducts = ["github.com/example/product"]', b"groups = []"),
        (b"github.com/example/product", b"-host/example/product"),
        (b"github.com/example/product", b"github.com/example/product.git"),
        (b"allow_local_exceptions = true", b"allow_local_exceptions = 1"),
        (b"max_exception_days = 90", b"max_exception_days = true"),
        (b"max_exception_days = 90", b"max_exception_days = 0"),
    ],
)
def test_invalid_index_cannot_publish(
    authority: MemoryAuthority, old: bytes, new: bytes
) -> None:
    """Malformed and incoherent index facts never publish a partial snapshot."""
    authority.files["index.toml"] = INDEX.replace(old, new)
    with pytest.raises(AuthorityError):
        acquire_snapshot(authority, "main", "index.toml")
