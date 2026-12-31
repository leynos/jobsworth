"""Publish original reports and separate receipts to a private Linux directory.

ReportFiles implements the report_store storage operations. The caller supplies
an existing fixed source and storage directory. Only validated digest names
cross the filesystem boundary. The explanation digest binds the exact bytes.
"""

import contextlib
import dataclasses
import os
import stat
import typing as typ

from .report_store import (
    RECEIPT_LIMIT,
    RECORD_LIMIT,
    REPORT_LIMIT,
    RetentionError,
    validate_key,
    verify_object,
)

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path

    from .report_store import ObjectKind

_DIRECTORY_MODE = 0o700
_FILE_MODE = 0o600
_STALLED = "stalled write"
_READ = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW


def _object(kind: ObjectKind, key: str) -> tuple[str, int]:
    """Bind the namespace and maximum length before any file access.

    Returns
    -------
    tuple[str, int]
        A single filename and the applicable byte limit.

    Raises
    ------
    RetentionError
        For unknown namespaces or malformed keys.
    """
    validate_key(key)
    match kind:
        case "report":
            limit = REPORT_LIMIT
        case "record":
            limit = RECORD_LIMIT
        case "receipt" | "sidecar" | "coverage" | "diagnostics":
            limit = RECEIPT_LIMIT
        case _:
            raise RetentionError("object-kind")
    return f"{kind}-{key.removeprefix('sha256:')}", limit


def _private(fd: int, mode: int) -> os.stat_result:
    """Require the current user and exact private mode on a pinned inode.

    Returns
    -------
    os.stat_result
        Metadata suitable for further type and size checks.

    Raises
    ------
    RetentionError
        If ownership or permissions are unsafe.
    """
    info = os.fstat(fd)
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode:
        raise RetentionError("object-permissions")
    return info


def _read(directory: int, name: str, limit: int) -> bytes:
    """Read one bounded regular file without following links.

    Returns
    -------
    bytes
        Original bytes for comparison with the expected content or digest.

    Raises
    ------
    RetentionError
        For special files, hard links and oversized objects.
    """
    fd = os.open(name, _READ, dir_fd=directory)
    try:
        info = _private(fd, _FILE_MODE)
        if info.st_size > limit:
            raise RetentionError("object-size")
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise RetentionError("unsafe-object")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            return stream.read(limit + 1)
    finally:
        os.close(fd)


def _write(fd: int, data: bytes) -> None:
    """Complete short writes and sync the private inode before linking.

    Raises
    ------
    OSError
        When a write fails or cannot make progress.
    """
    pending = memoryview(data)
    while pending:
        written = os.write(fd, pending)
        if not written:
            raise OSError(_STALLED)
        pending = pending[written:]
    os.fsync(fd)


@dataclasses.dataclass(frozen=True, slots=True)
class ReportFiles:
    """Access private immutable objects outside the trusted source directory."""

    root: Path
    source: Path

    @contextlib.contextmanager
    def _directory(self) -> cabc.Generator[int]:
        """Pin the private directory for one operation, including retries.

        Yields
        ------
        int
            An owned directory descriptor.

        Raises
        ------
        RetentionError
            For a missing source directory or an overlapping store.
        """
        source = self.source.resolve(strict=True)
        if not source.is_dir() or self.root.resolve(strict=True).is_relative_to(source):
            raise RetentionError("unsafe-root")
        directory = os.open(self.root, _READ | os.O_DIRECTORY)
        try:
            _private(directory, _DIRECTORY_MODE)
            yield directory
        finally:
            os.close(directory)

    def put(self, kind: ObjectKind, key: str, data: bytes) -> None:
        """Publish once, e.g. retry a report without replacing its inode.

        Raises
        ------
        RetentionError
            If an existing object does not contain identical bytes.
        """
        name, limit = _object(kind, key)
        verify_object(data, key, limit)
        with self._directory() as directory:
            # An unnamed inode avoids temporary aliases during concurrent reads.
            fd = os.open(".", os.O_TMPFILE | os.O_WRONLY, _FILE_MODE, dir_fd=directory)
            try:
                os.fchmod(fd, _FILE_MODE)
                _write(fd, data)
                try:
                    os.link(f"/proc/self/fd/{fd}", name, dst_dir_fd=directory)
                except FileExistsError:
                    if _read(directory, name, limit) != data:
                        raise RetentionError("object-conflict") from None
            finally:
                os.close(fd)
            # A previous link may have succeeded immediately before a sync failure.
            os.fsync(directory)

    def get(self, kind: ObjectKind, key: str) -> bytes:
        """Retrieve an object by independently supplied digest.

        Returns
        -------
        bytes
            Exact verified content, including non-UTF-8 reports.
        """
        name, limit = _object(kind, key)
        with self._directory() as directory:
            data = _read(directory, name, limit)
        verify_object(data, key, limit)
        return data
