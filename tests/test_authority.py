"""Exercise coherent authority acquisition with disposable Git evidence."""

import dataclasses
import hashlib
from pathlib import Path

import pytest
from cuprum import ExecutionContext, scoped, sh

from jobsworth import git_commands
from jobsworth.authority import AuthorityError, acquire_snapshot
from jobsworth.git_authority import LocalGitAuthority
from jobsworth.git_commands import CATALOGUE, GIT

FIXTURES = Path(__file__).parent / "fixtures"
INDEX = (FIXTURES / "authority-index.toml").read_bytes()
LEDGER = (FIXTURES / "authority-empty.toml").read_bytes()


@dataclasses.dataclass(slots=True)
class MemoryAuthority:
    """Record immutable object reads independently of branch movement."""

    files: dict[str, bytes]
    commits: list[str] = dataclasses.field(default_factory=list)
    resolutions: int = 0
    commit: str = "a" * 40

    def resolve(self, ref: str) -> str:
        """Resolve once to an immutable witness.

        Returns
        -------
        str
        """
        assert ref == "main", "unexpected fixture reference"
        self.resolutions += 1
        return self.commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read an object while checking the caller's remaining bound.

        Returns
        -------
        bytes

        Raises
        ------
        AuthorityError
        """
        self.commits.append(commit)
        if path not in self.files:
            raise AuthorityError("missing-blob")
        content = self.files[path]
        if len(content) > limit:
            raise AuthorityError("object-limit")
        return content


@pytest.fixture
def authority() -> MemoryAuthority:
    """Supply a valid authority with two independently retrieved ledgers.

    Returns
    -------
    MemoryAuthority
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


@pytest.mark.parametrize(
    "replacement",
    [b"invalid = true", b"schema_version = 'bad'", b"x = [", b"\xff", None],
)
def test_invalid_last_document_never_publishes(
    authority: MemoryAuthority, replacement: bytes | None
) -> None:
    """A valid first ledger cannot hide a rejected final ledger."""
    if replacement is None:
        authority.files.pop("second.toml")
    else:
        authority.files["second.toml"] = replacement
    with pytest.raises(AuthorityError) as rejected:
        acquire_snapshot(authority, "main", "index.toml")
    assert rejected.value.document == 2, "failed document not identified"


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
    str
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


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class MovingAuthority(LocalGitAuthority):
    """Move the real audited branch at the transaction read boundary."""

    is_head_relative: bool = False

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Move the selected branch after reading the transaction index.

        Returns
        -------
        bytes
            Original bytes, or head-relative bytes under the seeded fault.
        """
        commit = self.resolve("HEAD") if self.is_head_relative else commit
        content = LocalGitAuthority.read_blob(self, commit, path, limit)
        if path == "index.toml":
            (self.git_dir.parent / "second.toml").write_bytes(b"invalid")
            commit_changes(self.git_dir.parent, "Move")
        return content


@pytest.mark.parametrize("is_head_relative", [False, True])
def test_real_git_commit_survives_branch_movement(
    git_repository: Path, *, is_head_relative: bool
) -> None:
    """A real local repository supplies immutable commit and blob witnesses."""
    (git_repository / "index.toml").write_bytes(INDEX)
    for name in ("first.toml", "second.toml"):
        (git_repository / name).write_bytes(LEDGER)
    (git_repository / "nested").mkdir()
    (git_repository / "nested/ledger.toml").write_bytes(LEDGER)
    commit_changes(git_repository, "Initial")
    source = LocalGitAuthority(git_repository / ".git")
    git(git_repository, "checkout", "-qb", "authority-witness")
    commit = source.resolve("authority-witness")
    for object_id, kind in (
        (commit, "commit"),
        (git(git_repository, "rev-parse", "HEAD^{tree}"), "tree"),
    ):
        assert source.read_object(object_id, 1048576)[0] == kind, "object kind changed"
    assert source.read_blob(commit, "nested/ledger.toml", len(LEDGER)) == LEDGER, (
        "nested blob changed"
    )
    with pytest.raises(AuthorityError, match="invalid-object-limit"):
        source.read_object(commit, 1048577)
    moving = MovingAuthority(source.git_dir, is_head_relative=is_head_relative)
    if is_head_relative:
        with pytest.raises(AuthorityError):
            acquire_snapshot(moving, "authority-witness", "index.toml")
    else:
        assert (
            acquire_snapshot(moving, "authority-witness", "index.toml").commit == commit
        ), "mixed revision"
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
    bytes
    """
    content = (Path(__file__).parent / "fixtures/authority-grant.toml").read_bytes()
    return content.replace(b"FIXTURE", identifier.encode()).replace(
        b'groups = ["products"]', f'groups = ["{group}"]'.encode()
    )


def test_qualified_ids_unique_across_documents(authority: MemoryAuthority) -> None:
    """A second valid grant proves that global duplicate detection is active."""
    authority.files["first.toml"] = grant("FIRST")
    authority.files["second.toml"] = grant("SECOND")
    assert len(acquire_snapshot(authority, "main", "index.toml").documents) == 3, (
        "ledger missing"
    )
    authority.files["second.toml"] = grant("FIRST")
    with pytest.raises(AuthorityError, match="duplicate-qualified-id") as rejected:
        acquire_snapshot(authority, "main", "index.toml")
    assert rejected.value.document == 2, "duplicate lost document ordinal"


def test_unknown_group_cannot_publish(authority: MemoryAuthority) -> None:
    """A valid ledger referring to an undeclared group is rejected."""
    authority.files["second.toml"] = grant("FIRST", group="unknown")
    with pytest.raises(AuthorityError, match="unknown-group") as rejected:
        acquire_snapshot(authority, "main", "index.toml")
    assert rejected.value.document == 2, "unknown group lost document ordinal"


@pytest.mark.parametrize("is_gitlink", [False, True])
def test_symlink_blob_is_rejected(git_repository: Path, *, is_gitlink: bool) -> None:
    """Git symlink entries cannot become central policy documents."""
    (git_repository / "ledger.toml").symlink_to("/etc/passwd")
    commit_changes(git_repository, "Symlink")
    if is_gitlink:
        git(
            git_repository,
            "update-index",
            "--cacheinfo",
            "160000",
            git(git_repository, "rev-parse", "HEAD"),
            "ledger.toml",
        )
        git(git_repository, "commit", "-qm", "Gitlink")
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


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (b"schema_version = 1", b"schema_version = 2"),
        (b"schema_version = 1", b"x = " + b"[" * 2000 + b"0" + b"]" * 2000),
        (b"schema_version = 1", b"x = " + b"1" * 5000),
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


@pytest.mark.parametrize("permit_transport", [False, True])
def test_promisor_missing_object_cannot_run_transport(
    git_repository: Path, monkeypatch: pytest.MonkeyPatch, *, permit_transport: bool
) -> None:
    """A configured transport marker stays absent during missing-object reads."""
    command = git_repository / "transport"
    command.write_text('#!/bin/sh\n: > "$0.called"\n', encoding="utf-8")
    command.chmod(0o755)
    git(
        git_repository,
        "config",
        "include.path",
        str(FIXTURES / "authority-promisor.config"),
    )
    git(git_repository, "config", "core.sshCommand", f'"{command}"')
    environment = dict(git_commands.GIT_ENVIRONMENT)
    environment.pop("GIT_NO_LAZY_FETCH")
    if permit_transport:
        environment.pop("GIT_ALLOW_PROTOCOL")
    monkeypatch.setattr(git_commands, "GIT_ENVIRONMENT", environment)
    with pytest.raises(AuthorityError, match="git-object-unavailable"):
        LocalGitAuthority(git_repository / ".git").read_object("1" * 40, 1024)
    assert command.with_suffix(".called").exists() == permit_transport, (
        "transport guard was vacuous"
    )


@pytest.mark.parametrize("commit", ["", "x" * 40])
def test_invalid_resolved_commit_never_reads(
    authority: MemoryAuthority, commit: str
) -> None:
    """An invalid object-port resolution cannot initiate document reads."""
    authority.commit = commit
    with pytest.raises(AuthorityError, match="invalid-commit"):
        acquire_snapshot(authority, "main", "index.toml")
    assert not authority.commits, "invalid resolution read policy bytes"


def test_duplicate_tree_entries_are_bounded(git_repository: Path) -> None:
    """Malformed repeated paths cannot expand retained metadata past its cap."""
    path = git_repository / "object"
    path.write_bytes(b"x")
    blob = git(git_repository, "hash-object", "-w", str(path))
    path.write_bytes((b"100644 index.toml\0" + bytes.fromhex(blob)) * 32768)
    tree = git(
        git_repository, "hash-object", "--literally", "-t", "tree", "-w", str(path)
    )
    commit = git(git_repository, "commit-tree", tree, "-m", "Repeated paths")
    with pytest.raises(AuthorityError, match="metadata-limit"):
        LocalGitAuthority(git_repository / ".git").read_blob(commit, "index.toml", 1024)
