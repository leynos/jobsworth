"""Persist opaque cache envelopes under a private Linux directory.

FileOperations owns Linux calls and staging paths. The verified cache receives
only EnvelopeStorage callbacks and applies its own policy admission.
"""

import dataclasses
import os
import stat
import tempfile
import typing as typ
from contextlib import contextmanager, suppress
from pathlib import Path

from jobsworth.cache_codec import ENCODED_LIMIT
from jobsworth.policy_cache import ProofError
from jobsworth.verified_cache import EnvelopeStorage

if typ.TYPE_CHECKING:
    import collections.abc as cabc

PRIVATE_DIRECTORY_MODE = 0o700
PRIVATE_FILE_MODE = 0o600


@contextmanager
def translate_filesystem_errors(code: str) -> cabc.Generator[None]:
    """Convert file errors to a static label, e.g. cache-load-failed.

    Yields
    ------
    None
        A single bounded adapter interaction.

    Raises
    ------
    ProofError
        Filesystem access failed.
    """
    try:
        yield
    except OSError:
        raise ProofError(code) from None


def _is_safe_cache_file(info: os.stat_result) -> bool:
    """Return whether entry type, permissions and size are safe.

    Returns
    -------
    bool
    """
    is_regular = stat.S_ISREG(info.st_mode)
    has_private_mode = stat.S_IMODE(info.st_mode) == PRIVATE_FILE_MODE
    is_size_bounded = info.st_size <= ENCODED_LIMIT
    return is_regular and has_private_mode and is_size_bounded


def _open_directory(root: Path, operations: FileOperations) -> int:
    """Open the final component without following links, e.g. a cache root.

    Returns
    -------
    int
        A descriptor requiring ownership and validation before use.
    """
    return operations.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)


@dataclasses.dataclass(frozen=True, slots=True)
class FileOperations:
    """Keep one Linux descriptor table per cache for fault injection.

    Reading and staging share directory descriptors. The same operations
    must inspect and close descriptors opened by either path, including
    cleanup after failed publication. Splitting the table would let tests
    mix real and simulated descriptor ownership within one transaction.
    """

    replace: cabc.Callable[..., None] = os.replace
    mkstemp: cabc.Callable[..., tuple[int, str]] = tempfile.mkstemp
    fsync: cabc.Callable[[int], None] = os.fsync
    inspect_entry: cabc.Callable[[os.stat_result], bool] = _is_safe_cache_file
    fdopen: cabc.Callable[..., typ.BinaryIO] = os.fdopen
    fstat: cabc.Callable[[int], os.stat_result] = os.fstat
    unlink: cabc.Callable[..., None] = os.unlink
    open: cabc.Callable[..., int] = os.open
    close: cabc.Callable[[int], None] = os.close
    getuid: cabc.Callable[[], int] = os.getuid
    mkdir: cabc.Callable[..., None] = Path.mkdir

    def stage(self, directory: int) -> tuple[int, str]:
        """Pin staging to the opened directory, e.g. across a rename.

        Returns
        -------
        tuple[int, str]
            Descriptor and path of a fresh private file on the same mount.
        """
        return self.mkstemp(dir=f"/proc/self/fd/{directory}")


@contextmanager
def _owned_descriptor(
    descriptor: int, operations: FileOperations
) -> cabc.Generator[int]:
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
            operations.close(descriptor)
        raise
    operations.close(descriptor)


def _check_directory(descriptor: int, operations: FileOperations) -> None:
    """Check the pinned directory before access, e.g. before a staging write.

    Raises
    ------
    ProofError
        The directory is owned by another user or has unsafe permissions.
    """
    info = operations.fstat(descriptor)
    if (
        info.st_uid != operations.getuid()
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
        directory = _open_directory(root, operations)
    except FileNotFoundError:
        return None
    with _owned_descriptor(directory, operations):
        _check_directory(directory, operations)
        try:
            descriptor = operations.open(
                key,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=directory,
            )
        except FileNotFoundError:
            return None
        with (
            _owned_descriptor(descriptor, operations),
            operations.fdopen(descriptor, "rb", closefd=False) as stream,
        ):
            info = operations.fstat(stream.fileno())
            if info.st_uid != operations.getuid() or not operations.inspect_entry(info):
                raise ProofError("unsafe-cache-entry")
            data = stream.read(ENCODED_LIMIT + 1)
            if len(data) > ENCODED_LIMIT:
                raise ProofError("cache-size")
        return data


def _write_envelope(
    root: Path, key: str, data: bytes, operations: FileOperations
) -> None:
    """Replace one generation atomically, e.g. a verified envelope."""
    operations.mkdir(root, mode=PRIVATE_DIRECTORY_MODE, exist_ok=True)
    with _owned_descriptor(_open_directory(root, operations), operations) as directory:
        _check_directory(directory, operations)
        _publish(directory, key, data, operations)


def _publish(directory: int, key: str, data: bytes, operations: FileOperations) -> None:
    """Stage bytes relative to the verified directory, then replace one entry."""
    temporary = None
    try:
        descriptor, path = operations.stage(directory)
        with _owned_descriptor(descriptor, operations):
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


def file_storage(root: Path, operations: FileOperations) -> EnvelopeStorage:
    """Bind private storage without I/O, e.g. for one cache root.

    Returns
    -------
    EnvelopeStorage
        Byte operations scoped to the supplied directory and dependencies.
    """
    return EnvelopeStorage(
        lambda key: _read_envelope(root, key, operations),
        lambda key, data: _write_envelope(root, key, data, operations),
    )
