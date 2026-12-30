"""Reject corrupt or unavailable evidence at the public authority boundary.

These injected command failures complement the real Git interaction scenarios.
They preserve the distinction between incomplete evidence and available grants.
"""

import typing as typ
from unittest import mock

import pytest
import test_policy_interaction_support as support

from jobsworth import git_authority, git_commands
from jobsworth.authority_types import AuthorityError

if typ.TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize(
    ("error", "diagnostic"),
    [
        (UnicodeDecodeError("utf8", b"\xff", 0, 1, "fixture"), "invalid-git-metadata"),
        (OSError("fixture"), "git-execution-failed"),
        (TimeoutError("fixture"), "git-timeout"),
    ],
)
def test_command_failure_rejects_live_authority(
    tmp_path: Path, error: Exception, diagnostic: str
) -> None:
    """Normalize process failures without returning partial policy evidence."""
    invocation = mock.Mock(run_sync=mock.Mock(side_effect=error))
    factory = mock.Mock(return_value=invocation)
    source = git_authority.LocalGitAuthority(tmp_path / "absent")
    with (
        mock.patch.object(git_commands.sh, "make", return_value=factory),
        pytest.raises(AuthorityError, match=diagnostic),
    ):
        source.resolve("main")
    invocation.run_sync.assert_called_once()


def test_resolved_object_must_be_a_commit(tmp_path: Path) -> None:
    """A resolved name cannot substitute a blob for the authority commit."""
    source = git_authority.LocalGitAuthority(tmp_path / "absent")
    with (
        mock.patch.object(
            git_commands.GitCommands, "run", side_effect=["1" * 40, "blob"]
        ),
        pytest.raises(AuthorityError, match="commit-required"),
    ):
        source.resolve("main")


@pytest.mark.parametrize(
    ("path", "limit"), [("../grants.toml", 1024), ("grants.toml", -1)]
)
def test_invalid_blob_request_cannot_read_policy(
    tmp_path: Path, path: str, limit: int
) -> None:
    """Reject noncanonical or unbounded blob requests before Git access."""
    source = git_authority.LocalGitAuthority(tmp_path / "absent")
    with (
        mock.patch.object(git_commands.GitCommands, "run") as command,
        pytest.raises(AuthorityError, match="invalid-object-request"),
    ):
        source.read_blob("1" * 40, path, limit)
    command.assert_not_called()


def test_policy_tree_entry_cannot_hide_a_non_blob(tmp_path: Path) -> None:
    """Require the actual object type to agree with its regular-file entry."""
    source = git_authority.LocalGitAuthority(tmp_path / "absent")
    entry = "100644 blob " + "1" * 40 + "\tgrants.toml\x00"
    with (
        mock.patch.object(git_commands.GitCommands, "run", return_value=entry),
        mock.patch.object(
            git_authority.LocalGitAuthority,
            "read_object",
            return_value=("tree", b"fixture"),
        ),
        pytest.raises(AuthorityError, match="blob-required"),
    ):
        source.read_blob("1" * 40, "grants.toml", 1024)


@pytest.mark.parametrize(
    ("kind", "diagnostic"),
    [("tag", "unsupported-object-kind"), ("blob", "object-size-mismatch")],
    ids=["unsupported-kind", "captured-size"],
)
def test_object_capture_requires_consistent_metadata(
    tmp_path: Path, kind: str, diagnostic: str
) -> None:
    """Reject unsupported kinds and excess bytes through the real capture path."""
    captured: list[bytes] = []

    def execute(invocation: git_commands.GitInvocation) -> bool:
        """Supply metadata or write two bytes for an admitted one-byte object.

        Returns
        -------
        bool
            True to isolate validation from command failure.
        """
        if invocation.output is None:
            invocation.sink.write(kind if "-t" in invocation.arguments else "1")
        else:
            captured.append(b"xx")
            invocation.output.write_bytes(captured[-1])
        return True

    runner = git_commands.GitCommands(tmp_path, execute=execute)
    source = git_authority.LocalGitAuthority(tmp_path, runner=runner)
    with pytest.raises(AuthorityError, match=diagnostic):
        source.read_object("1" * 40, 1024)
    assert captured == ([b"xx"] if kind == "blob" else []), "Unexpected capture"


def test_malformed_new_ledger_cannot_reuse_old_live_grants(tmp_path: Path) -> None:
    """Fail a new malformed authority revision despite a complete warm cache."""
    fixture = support.active_fixture(tmp_path)
    previous = support.acquire(fixture, "live", "main")
    (fixture.repository / "grants.toml").write_text(
        support.HEADER + 'exceptions = "private_value"\n', encoding="utf-8"
    )
    commit = fixture.publish()
    failure = support.acquire(fixture, "live", "main")
    assert failure.status == "incomplete", "Malformed policy must stay incomplete"
    assert failure.mode == "live", "Invalid policy must not select local-only"
    assert failure.snapshot is None, "Malformed new policy cannot reuse old grants"
    assert failure.commit == commit, "Retain the new invalid policy commit"
    assert failure.diagnostic == "invalid-ledger", "Retain policy rejection"
    assert failure.document == 1, "Identify the rejected ledger ordinal"
    assert previous.snapshot is not None, "A genuine prior snapshot must exist"
