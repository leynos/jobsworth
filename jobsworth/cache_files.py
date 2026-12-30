"""Publish bounded policy proofs in a private local cache directory.

For example, ``ProofCache(Path('/private/cache')).load(authority, pin, path)``
verifies the envelope before returning membership evidence.
"""

import dataclasses
import os
import stat
import tempfile
import typing as typ
from contextlib import contextmanager, suppress
from pathlib import Path

from jobsworth.authority_wiring import default_admission
from jobsworth.cache_codec import ENCODED_LIMIT
from jobsworth.policy_cache import (
    ProofError,
)
from jobsworth.verified_cache import EnvelopeStorage as EnvelopeStorage
from jobsworth.verified_cache import VerifiedCache as VerifiedCache

if typ.TYPE_CHECKING:
    import collections.abc as cabc

    from jobsworth.authority_modes import Admission
PRIVATE_DIRECTORY_MODE = 0o700
PRIVATE_FILE_MODE = 0o600


def _is_safe_cache_file(info: os.stat_result) -> bool:
    """Return whether entry type, ownership, permissions and size are safe.

    Returns
    -------
    bool
    """
    is_regular_owned = stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
    has_private_mode = stat.S_IMODE(info.st_mode) == PRIVATE_FILE_MODE
    is_size_bounded = info.st_size <= ENCODED_LIMIT
    return is_regular_owned and has_private_mode and is_size_bounded


def _open_directory(root: Path) -> int:
    """Open the final component without following links, e.g. a cache root.

    Returns
    -------
    int
        A descriptor requiring ownership and validation before use.
    """
    return os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)


@dataclasses.dataclass(frozen=True, slots=True)
class FileOperations:
    """Bind Linux file operations per cache for deterministic fault injection."""

    replace: cabc.Callable[..., None] = os.replace
    mkstemp: cabc.Callable[..., tuple[int, str]] = tempfile.mkstemp
    fsync: cabc.Callable[[int], None] = os.fsync
    inspect_entry: cabc.Callable[[os.stat_result], bool] = _is_safe_cache_file
    fdopen: cabc.Callable[..., typ.BinaryIO] = os.fdopen
    fstat: cabc.Callable[[int], os.stat_result] = os.fstat
    unlink: cabc.Callable[..., None] = os.unlink


@contextmanager
def _owned_descriptor(descriptor: int) -> cabc.Generator[int]:
    """Close exactly once, including after a failed stream or metadata check.

    Yields
    ------
    int
        The owned descriptor. Any stream must borrow it with closefd=False.
    """
    try:
        yield descriptor
    except BaseException:
        # A secondary close failure must not mask a failure or interruption.
        with suppress(OSError):
            os.close(descriptor)
        raise
    os.close(descriptor)


def _check_directory(descriptor: int, operations: FileOperations) -> None:
    """Check the pinned directory before access, e.g. before a staging write.

    Raises
    ------
    ProofError
        The directory is owned by another user or has unsafe permissions.
    """
    info = operations.fstat(descriptor)
    if (
        info.st_uid != os.getuid()
        or stat.S_IMODE(info.st_mode) != PRIVATE_DIRECTORY_MODE
    ):
        raise ProofError("unsafe-cache-directory")


def _read_envelope(root: Path, key: str, operations: FileOperations) -> bytes | None:
    """Read bounded bytes for a hashed key, e.g. a warm generation.

    Returns
    -------
    bytes | None
        The raw envelope or absence.

    Raises
    ------
    ProofError
        Unsafe entry or size.
    """
    try:
        directory = _open_directory(root)
    except FileNotFoundError:
        return None
    with _owned_descriptor(directory):
        _check_directory(directory, operations)
        try:
            descriptor = os.open(
                key,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=directory,
            )
        except FileNotFoundError:
            return None
        with (
            _owned_descriptor(descriptor),
            operations.fdopen(descriptor, "rb", closefd=False) as stream,
        ):
            info = os.fstat(stream.fileno())
            if not operations.inspect_entry(info):
                raise ProofError("unsafe-cache-entry")
            data = stream.read(ENCODED_LIMIT + 1)
            if len(data) > ENCODED_LIMIT:
                raise ProofError("cache-size")
        return data


def _write_envelope(
    root: Path, key: str, data: bytes, operations: FileOperations
) -> None:
    """Replace one generation atomically, e.g. a verified envelope."""
    root.mkdir(mode=PRIVATE_DIRECTORY_MODE, exist_ok=True)
    with _owned_descriptor(_open_directory(root)) as directory:
        _check_directory(directory, operations)
        _publish(directory, key, data, operations)


def _publish(directory: int, key: str, data: bytes, operations: FileOperations) -> None:
    """Stage bytes relative to the verified directory, then replace one entry."""
    temporary = None
    try:
        descriptor, path = operations.mkstemp(dir=f"/proc/self/fd/{directory}")
        with _owned_descriptor(descriptor):
            temporary = Path(path).name
            with operations.fdopen(descriptor, "wb", closefd=False) as stream:
                stream.write(data)
                stream.flush()
                operations.fsync(stream.fileno())
        operations.replace(temporary, key, src_dir_fd=directory, dst_dir_fd=directory)
        temporary = None
        operations.fsync(directory)
    finally:
        if temporary is not None:
            # Publication already failed. Preserve the original failure even
            # when the filesystem refuses to remove the private staging file.
            with suppress(OSError):
                operations.unlink(temporary, dir_fd=directory)


class ProofCache(VerifiedCache):
    """Wire a verified policy cache to private local storage."""

    def __init__(
        self,
        root: Path,
        *,
        admit: Admission = default_admission,
        operations: FileOperations = FileOperations(),
    ) -> None:
        """Configure without I/O, e.g. ProofCache(private_directory)."""
        self.root = root
        storage = EnvelopeStorage(
            lambda key: _read_envelope(root, key, operations),
            lambda key, data: _write_envelope(root, key, data, operations),
        )
        super().__init__(storage, admit)
