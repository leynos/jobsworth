"""Verify the descriptor ownership contract of the private cache adapter.

Inject failures through FileOperations and observe real kernel descriptors
alongside the previous cache generation created by the policy fixtures.
"""

import dataclasses
import errno
import functools
import os
import typing as typ
from unittest import mock

import pytest
from test_policy_cache import make_cache, make_proof, object_id

from jobsworth.cache_files import FileOperations, ProofCache
from jobsworth.git_membership import GitProof

if typ.TYPE_CHECKING:
    from pathlib import Path


def _previous_generation(tmp_path: Path) -> tuple[GitProof, Path, bytes]:
    """Capture a single entry for comparison after an injected failure.

    Returns
    -------
    tuple[GitProof, Path, bytes]
        The proof, published path and original entry bytes.
    """
    proof = make_proof()
    cache = make_cache(tmp_path, proof)
    (entry,) = cache.root.iterdir()
    return proof, entry, entry.read_bytes()


@pytest.mark.parametrize(
    ("stage", "operation"),
    [
        ("fstat", "read"),
        ("fstat", "write"),
        ("mkstemp", "write"),
        ("fsync", "write"),
        ("replace", "write"),
        ("fdopen", "read"),
        ("fdopen", "write"),
    ],
)
def test_cache_failure_retains_previous_generation(
    tmp_path: Path, stage: str, operation: str
) -> None:
    """Preserve the previous generation on read and publication failures."""
    proof, entry, before = _previous_generation(tmp_path)
    updated = GitProof(
        proof.commit, proof.objects | {object_id("blob", b"extra"): ("blob", b"extra")}
    )

    failure = mock.Mock(side_effect=OSError("injected cache failure"))
    inspect = mock.Mock(wraps=os.fstat)
    broken = ProofCache(
        entry.parent,
        operations=dataclasses.replace(
            FileOperations(fstat=inspect), **{stage: failure}
        ),
    )
    attempt = (
        functools.partial(broken.load, "authority", proof.commit, "policy.toml")
        if operation == "read"
        else functools.partial(broken.store, "authority", "policy.toml", updated)
    )
    with pytest.raises(OSError, match="injected cache failure"):
        attempt()
    _assert_descriptor_closed(
        (failure if stage == "fstat" else inspect).call_args.args[0]
    )
    if stage == "fdopen":
        _assert_descriptor_closed(failure.call_args.args[0])
        assert failure.call_args.kwargs["closefd"] is False, "double ownership"
    assert entry.read_bytes() == before, "Keep the previous complete generation"
    assert list(entry.parent.iterdir()) == [entry], "Remove unpublished staging files"


def _assert_descriptor_closed(descriptor: int) -> None:
    """For example, stream construction failure leaves no usable descriptor."""
    with pytest.raises(OSError, match=os.strerror(errno.EBADF)) as caught:
        os.fstat(descriptor)
    assert caught.value.errno == errno.EBADF, "descriptor still open"


@pytest.mark.parametrize("error", [OSError, KeyboardInterrupt])
def test_unlink_failure_preserves_cause(
    tmp_path: Path, error: type[BaseException]
) -> None:
    """Failed cleanup must not hide a write failure or interruption."""
    proof, entry, before = _previous_generation(tmp_path)
    cause = error("staging failure")
    sync = mock.Mock(side_effect=cause)
    unlink = mock.Mock(side_effect=PermissionError("cleanup failure"))
    broken = ProofCache(
        entry.parent, operations=FileOperations(fsync=sync, unlink=unlink)
    )
    with pytest.raises(error, match="staging failure") as caught:
        broken.store("authority", "policy.toml", proof)
    assert caught.value is cause, "original failure replaced"
    unlink.assert_called_once()
    _assert_descriptor_closed(unlink.call_args.kwargs["dir_fd"])
    _assert_descriptor_closed(sync.call_args.args[0])
    assert entry.read_bytes() == before, "Keep the previous complete generation"


def test_entry_metadata_failure_closes_both_descriptors(tmp_path: Path) -> None:
    """An entry stat failure propagates after closing both descriptors."""
    proof, entry, _ = _previous_generation(tmp_path)
    inspect = mock.Mock(side_effect=[entry.parent.stat(), OSError("entry metadata")])
    cache = ProofCache(entry.parent, operations=FileOperations(fstat=inspect))
    with pytest.raises(OSError, match="entry metadata"):
        cache.load("authority", proof.commit, "policy.toml")
    directory, opened = inspect.call_args_list
    _assert_descriptor_closed(directory.args[0])
    _assert_descriptor_closed(opened.args[0])


@pytest.mark.parametrize("directory", [True, False])
def test_owner_is_checked_at_both_levels(tmp_path: Path, *, directory: bool) -> None:
    """The directory and entry independently obey the injected owner."""
    from jobsworth.policy_cache import ProofError

    proof, entry, _ = _previous_generation(tmp_path)
    owner = entry.stat().st_uid
    expected = [owner + 1] if directory else [owner, owner + 1]
    getuid = mock.Mock(side_effect=expected)
    cache = ProofCache(entry.parent, operations=FileOperations(getuid=getuid))
    reason = "unsafe-cache-directory" if directory else "unsafe-cache-entry"
    with pytest.raises(ProofError, match=reason):
        cache.load("authority", proof.commit, "policy.toml")
    assert getuid.call_count == len(expected), "Check each reached owner exactly once"


def test_staging_uses_open_directory_after_rename(tmp_path: Path) -> None:
    """A moved cache directory keeps the complete generation under its inode."""
    import tempfile

    root = tmp_path / "cache"
    moved = tmp_path / "moved"
    opened = mock.Mock(wraps=os.open)
    mkdir = mock.Mock(wraps=type(root).mkdir)

    def move_and_stage(**options: str) -> tuple[int, str]:
        """Rename the directory before the Linux temporary file is created.

        Returns
        -------
        tuple[int, str]
            Descriptor and path within the original directory.
        """
        root.rename(moved)
        root.mkdir(mode=0o700)
        return tempfile.mkstemp(dir=options["dir"])

    operations = FileOperations(open=opened, mkdir=mkdir, mkstemp=move_and_stage)
    cache = ProofCache(root, operations=operations)
    proof = make_proof()
    cache.store("authority", "policy.toml", proof)
    mkdir.assert_called_once_with(root, mode=0o700, exist_ok=True)
    opened.assert_called_once_with(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    assert not list(root.iterdir()), "No bytes enter the replacement directory"
    restored = ProofCache(moved).load("authority", proof.commit, "policy.toml")
    assert restored == proof, "The original directory retains the verified generation"
