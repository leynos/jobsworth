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
