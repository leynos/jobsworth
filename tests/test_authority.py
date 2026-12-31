"""Exercise jobsworth.authority with memory and disposable Git sources.

These tests check atomic acquisition, exact diagnostics, byte preservation, and
rejection before publication.
"""

import dataclasses
import hashlib
from pathlib import Path

import pytest

from jobsworth import git_commands
from jobsworth.authority import AuthorityError, acquire_snapshot
from jobsworth.git_authority import LocalGitAuthority
from tests.authority_support import (
    FIXTURES,
    INDEX,
    LEDGER,
    MemoryAuthority,
    commit_changes,
    git,
)


def test_resolves_once_and_preserves_every_original_byte(
    authority: MemoryAuthority,
) -> None:
    """Moving refs cannot affect object reads after resolution."""
    second = LEDGER + b"\n# retained comment\r\n"
    authority.files["second.toml"] = second
    snapshot = acquire_snapshot(authority, "main", "index.toml")
    assert authority.resolutions == 1, "ref resolved twice"
    assert set(authority.commits) == {"a" * 40}, "mixed commits"
    originals = (INDEX, LEDGER, second)
    for document, original in zip(snapshot.documents, originals, strict=True):
        assert document.content == original, "raw bytes changed"
        expected = "sha256:" + hashlib.sha256(original).hexdigest()
        assert document.digest == expected, "digest does not identify original bytes"
    assert snapshot.commit == "a" * 40, "commit changed"


@pytest.mark.parametrize("index_path", ["../index.toml", "/index.toml", "a//b"])
def test_invalid_index_path_precedes_resolution(
    authority: MemoryAuthority, index_path: str
) -> None:
    """Reject malformed acquisition coordinates before touching the source."""
    with pytest.raises(AuthorityError, match=r"^invalid-acquisition$"):
        acquire_snapshot(authority, "main", index_path)
    assert authority.resolutions == 0, "invalid index path reached ref resolution"
    assert not authority.commits, "invalid index path caused an object read"


@pytest.mark.parametrize(
    ("replacement", "code"),
    [
        (b"invalid = true", "invalid-ledger"),
        (b"schema_version = 'bad'", "invalid-ledger"),
        (b"x = [", "invalid-toml"),
        (b"\xff", "invalid-toml"),
        (None, "missing-blob"),
        ((FIXTURES / "policy-config.toml").read_bytes(), "ledger-namespace"),
        (
            LEDGER.replace(b"central-exceptions", b"local-exceptions"),
            "ledger-namespace",
        ),
    ],
)
@pytest.mark.parametrize("location", [("first.toml", 1), ("second.toml", 2)])
def test_invalid_document_never_publishes(
    authority: MemoryAuthority,
    replacement: bytes | None,
    code: str,
    location: tuple[str, int],
) -> None:
    """Every rejected first or final ledger reports its exact rule and ordinal."""
    path, ordinal = location
    if replacement is None:
        authority.files.pop(path)
    else:
        authority.files[path] = replacement
    with pytest.raises(AuthorityError, match=code) as rejected:
        acquire_snapshot(authority, "main", "index.toml")
    assert rejected.value.document == ordinal, "failed document not identified"


@pytest.mark.parametrize(
    "path", ["../bad", "/bad", "a//b", "./a", "a/../b", "a\\b", "", "index.toml"]
)
def test_unsafe_ledger_paths_fail_before_read(
    authority: MemoryAuthority, path: str
) -> None:
    """Ledger paths never escape the authority or alias its index."""
    authority.files["index.toml"] = INDEX.replace(b"first.toml", path.encode())
    code = "invalid-index" if path in {"", r"a\b"} else "index-path"
    if path == "index.toml":
        code = "snapshot-limit-or-cycle"
    with pytest.raises(AuthorityError, match=code):
        acquire_snapshot(authority, "main", "index.toml")
    assert len(authority.commits) == 1, "unsafe path fetched"


def test_aggregate_bound_includes_index(authority: MemoryAuthority) -> None:
    """A collection of individually small documents can exceed the total."""
    with pytest.raises(AuthorityError, match=r"^snapshot-limit-or-cycle$") as caught:
        acquire_snapshot(
            authority, "main", "index.toml", total_limit=len(INDEX) + len(LEDGER)
        )
    assert caught.value.document == 2, "wrong ledger exhausted the aggregate budget"
    assert len(authority.commits) == 2, "read past the exhausted aggregate budget"


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        (b'"second.toml"', b'"first.toml"', "duplicate-path"),
        (
            b'"github.com/example/product"',
            b'"github.com/example/product", "github.com/example/product"',
            "group-members",
        ),
        (b'namespace = "central"', b'namespace = "other"', "ledger-namespace"),
    ],
)
def test_duplicate_paths_members_and_namespace_rejected(
    authority: MemoryAuthority, old: bytes, new: bytes, code: str
) -> None:
    """Index and ledger relationships are validated as one transaction."""
    authority.files["index.toml"] = INDEX.replace(old, new)
    with pytest.raises(AuthorityError, match=code):
        acquire_snapshot(authority, "main", "index.toml")


def test_fixture_ignores_signing_config(
    git_repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A developer's global signing preference must not reach fixture commits."""
    home = git_repository / ".git" / "fixture-home"
    home.mkdir()
    (home / ".gitconfig").write_text(
        "[commit]\n    gpgSign = true\n[gpg]\n    program = /usr/bin/false\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home))
    (git_repository / "index.toml").write_bytes(INDEX)
    commit_changes(git_repository, "Isolated fixture")
    assert git(git_repository, "show", "HEAD:index.toml") == INDEX.decode().strip(), (
        "fixture commit lost the original policy index"
    )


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
    committed_policy: Path, git_source: LocalGitAuthority, *, is_head_relative: bool
) -> None:
    """A real local repository supplies immutable commit and blob witnesses."""
    git(committed_policy, "checkout", "-qb", "authority-witness")
    commit = git_source.resolve("authority-witness")
    for object_id, kind in (
        (commit, "commit"),
        (git(committed_policy, "rev-parse", "HEAD^{tree}"), "tree"),
    ):
        assert git_source.read_object(object_id, 1048576)[0] == kind, (
            "object kind changed"
        )
    assert git_source.read_blob(commit, "nested/ledger.toml", len(LEDGER)) == LEDGER, (
        "nested blob changed"
    )
    with pytest.raises(AuthorityError, match="invalid-object-limit"):
        git_source.read_object(commit, 1048577)
    moving = MovingAuthority(git_source.git_dir, is_head_relative=is_head_relative)
    if is_head_relative:
        with pytest.raises(AuthorityError, match=r"^invalid-toml$") as caught:
            acquire_snapshot(moving, "authority-witness", "index.toml")
        assert caught.value.document == 2, "wrong ledger rejected after branch move"
    else:
        assert (
            acquire_snapshot(moving, "authority-witness", "index.toml").commit == commit
        ), "mixed revision"
    assert git_source.read_blob(commit, "second.toml", 1024) == LEDGER, (
        "old blob changed"
    )
    assert (
        git_source.read_blob(git_source.resolve("HEAD"), "second.toml", 1024)
        == b"invalid"
    ), "new blob missing"
    with pytest.raises(AuthorityError, match=r"^object-limit$"):
        git_source.read_blob(commit, "second.toml", 1)
    with pytest.raises(AuthorityError, match=r"^invalid-git-name$"):
        git_source.resolve("HEAD:second.toml")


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
def test_symlink_blob_is_rejected(
    git_repository: Path, git_source: LocalGitAuthority, *, is_gitlink: bool
) -> None:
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
    with pytest.raises(AuthorityError, match="regular-blob-required"):
        git_source.read_blob(git_source.resolve("HEAD"), "ledger.toml", 1024)


@pytest.mark.parametrize("limit", [True, 8388609, 0, -1])
def test_aggregate_limit_cannot_be_raised(
    authority: MemoryAuthority, limit: int
) -> None:
    """The configurable limit can tighten the immutable resource ceiling."""
    with pytest.raises(AuthorityError, match="invalid-acquisition"):
        acquire_snapshot(authority, "main", "index.toml", total_limit=limit)
    assert authority.resolutions == 0, "invalid request resolved"


@pytest.mark.parametrize("permit_transport", [False, True])
def test_promisor_missing_object_cannot_run_transport(
    git_repository: Path, *, permit_transport: bool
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
    environment = dict(git_commands.GitSettings().environment)
    environment.pop("GIT_NO_LAZY_FETCH")
    if permit_transport:
        environment.pop("GIT_ALLOW_PROTOCOL")
    settings = git_commands.GitSettings(environment=tuple(environment.items()))
    runner = git_commands.GitCommands(git_repository / ".git", settings)
    with pytest.raises(AuthorityError, match="git-object-unavailable"):
        LocalGitAuthority(git_repository / ".git", runner=runner).read_object(
            "1" * 40, 1024
        )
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
    outcomes: list[bool] = []

    def observe(invocation: git_commands.GitInvocation) -> bool:
        """Observe actual process completion before validating metadata.

        Returns
        -------
        bool
        """
        successful = git_commands.execute_git(invocation)
        outcomes.append(successful)
        return successful

    runner = git_commands.GitCommands(git_repository / ".git", execute=observe)
    with pytest.raises(AuthorityError, match="metadata-limit"):
        LocalGitAuthority(git_repository / ".git", runner=runner).read_blob(
            commit, "index.toml", 1024
        )
    assert outcomes == [True], "Git completed once before metadata refusal"


@pytest.mark.parametrize(
    ("document", "code"),
    [
        (b"unrecognized = true\n" + INDEX, "invalid-index"),
        (INDEX + b"\nunrecognized = true\n", "invalid-index"),
        (
            INDEX.replace(b"schema_version = 1", b"schema_version = true"),
            "index-version",
        ),
        (
            INDEX.replace(b"schema_version = 1", b'schema_version = "1"'),
            "index-version",
        ),
        (INDEX.replace(b'"second.toml"', b"1"), "invalid-index"),
        (INDEX.replace(b'"github.com/example/product"', b"1"), "invalid-index"),
        (INDEX.replace(b'"github.com/example/product"', b"false"), "invalid-index"),
        (INDEX.replace(b'"central"', b"1"), "invalid-index"),
    ],
    ids=[
        "extra-index",
        "extra-guardrail",
        "boolean-version",
        "string-version",
        "file",
        "integer-member",
        "boolean-member",
        "namespace",
    ],
)
def test_invalid_index_wire(
    authority: MemoryAuthority, document: bytes, code: str
) -> None:
    """Reject extra keys and wrong TOML types before any ledger access."""
    authority.files["index.toml"] = document
    with pytest.raises(AuthorityError) as failure:
        acquire_snapshot(authority, "main", "index.toml")
    assert str(failure.value) == code, "Identify the wire violation"
    assert failure.value.document == 0, "Identify the invalid index"
    assert len(authority.commits) == 1, "Do not fetch a ledger after rejection"
