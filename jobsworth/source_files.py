"""Read bounded regular files below a trusted directory without following links.

read_member serves collectors that need one member of a source tree or private
working directory, and is_current reads it again after a tool has run.
file_digest streams an operator-supplied file, such as a scanner or its
database, that is too large to hold in memory. hold keeps such a file open, so
that a tool uses exactly the bytes that were digested.
"""

import contextlib
import dataclasses as dc
import hashlib
import os
import stat
import typing as typ
from pathlib import Path, PurePosixPath

if typ.TYPE_CHECKING:
    import collections.abc as cabc

_READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_EXCESS = "file exceeds limit"
_CHUNK = 1024 * 1024
# With an access control list, the group bits also bound every named user.
_SHARED_WRITE = stat.S_IWGRP | stat.S_IWOTH


def _parts(relative: str) -> tuple[str, ...]:
    """Split a member name, refusing any that could leave its root.

    Returns
    -------
    tuple[str, ...]
        Directory names followed by the file name, for example ("a", "b").

    Raises
    ------
    OSError
        If the name is empty, absolute or refers to a parent.
    """
    path = PurePosixPath(relative)
    if any((
        not path.name,
        path.is_absolute(),
        ".." in path.parts,
        "\0" in relative,
    )):
        msg = "unsafe member name"
        raise OSError(msg)
    return path.parts


def _require_regular(descriptor: int) -> None:
    """Refuse an open directory, pipe or device.

    Raises
    ------
    OSError
        If the descriptor is not a regular file.
    """
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        msg = "not a regular file"
        raise OSError(msg)


def _contents(descriptor: int, limit: int) -> bytes:
    """Read a pinned file, rejecting one that is special or too large.

    Returns
    -------
    bytes
        The whole file.

    Raises
    ------
    OSError
        If the file exceeds the limit.
    """
    _require_regular(descriptor)
    with os.fdopen(descriptor, "rb", closefd=False) as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise OSError(_EXCESS)
    return data


def read_member(root: Path, relative: str, limit: int) -> bytes:
    """Read one file, for example ``read_member(tree, "Cargo.lock", 1024)``.

    Parameters
    ----------
    root : Path
        Directory chosen by the operator. Links in this path are followed.
    relative : str
        Member name. Every component below the root is opened without
        following links.
    limit : int
        Largest accepted size in bytes.

    Returns
    -------
    bytes
        The original contents.

    Notes
    -----
    An unsafe, missing or oversized member raises OSError, whose text may
    contain a private path.
    """
    *directories, name = _parts(relative)
    with contextlib.ExitStack() as stack:
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        stack.callback(os.close, directory)
        for part in directories:
            directory = os.open(part, _READ | os.O_DIRECTORY, dir_fd=directory)
            stack.callback(os.close, directory)
        descriptor = os.open(name, _READ, dir_fd=directory)
        stack.callback(os.close, descriptor)
        return _contents(descriptor, limit)


def file_digest(path: Path, limit: int) -> str:
    """Identify an operator's file without loading it whole.

    Links are followed. A special file is refused instead of blocking, because
    no tool deadline applies here. Counting the bytes read also stops a file
    that grows while it is read.

    Returns
    -------
    str
        A lower-case SHA-256 identifier, for example "sha256:04ef…".

    Raises
    ------
    OSError
        If the path is unreadable, special or larger than the limit in bytes.
    """
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    result = hashlib.sha256()
    total = 0
    with os.fdopen(descriptor, "rb", buffering=0) as stream:
        _require_regular(descriptor)
        while chunk := stream.read(_CHUNK):
            total += len(chunk)
            if total > limit:
                raise OSError(_EXCESS)
            result.update(chunk)
    return f"sha256:{result.hexdigest()}"


def is_protected(info: os.stat_result) -> bool:
    """Check that only root or the current user can replace or rewrite an entry.

    Returns
    -------
    bool
        True, for example, for a file with mode 0644 that the user owns, or for
        a directory whose sticky bit protects each user's own entries.
    """
    is_sticky = stat.S_ISDIR(info.st_mode) and bool(info.st_mode & stat.S_ISVTX)
    is_shared = bool(info.st_mode & _SHARED_WRITE) and not is_sticky
    return info.st_uid in {0, os.geteuid()} and not is_shared


def _state(path: Path) -> tuple[int, ...]:
    """Fingerprint a file cheaply, because hashing the database takes seconds.

    Returns
    -------
    tuple[int, ...]
        Its inode, size and change times.
    """
    info = path.stat()
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def member_state(root: Path, relative: str) -> tuple[int, ...]:
    """Fingerprint a source member before a tool uses it.

    Returns
    -------
    tuple[int, ...]
        A value for ``is_current``, empty if the member cannot be read.
    """
    try:
        return _state(root / relative)
    except OSError:
        return ()


def is_current(
    root: Path, relative: str, expected: bytes, since: tuple[int, ...]
) -> bool:
    """Tell whether a member held the same contents throughout a tool's run.

    Comparing the bytes alone would miss a change that was undone, but undoing
    it also alters the change time. The state is therefore read last.

    Returns
    -------
    bool
        False, for example, if the file changed or can no longer be read.
    """
    try:
        is_same = read_member(root, relative, len(expected)) == expected
    except OSError:
        return False
    return is_same and member_state(root, relative) == since


@dc.dataclass(frozen=True, slots=True)
class HeldFile:
    """An open file, whose path keeps naming the bytes that were verified."""

    path: Path
    state: tuple[int, ...]
    digest: str

    def is_unchanged(self) -> bool:
        """Check again after use, treating an unreadable state as a change.

        Returns
        -------
        bool
            False if the file itself was written, moved or unlinked.
        """
        try:
            return _state(self.path) == self.state
        except OSError:
            return False


@contextlib.contextmanager
def hold(path: Path, limit: int) -> cabc.Generator[HeldFile]:
    """Open and verify a file so that no later swap can substitute another.

    Only root or the current user may be able to write the file. Such a write
    during use is not prevented, so check ``is_unchanged`` afterwards.

    Yields
    ------
    HeldFile
        A path through this process's descriptor. A child process can open or
        execute it, for example "/proc/42/fd/7".

    Raises
    ------
    OSError
        If the file is unreadable, special, too large or writable by others.
    """
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        # The descriptor fixes which file is used, but not its contents.
        if not is_protected(os.fstat(descriptor)):
            msg = "file is writable by others"
            raise OSError(msg)
        held = Path(f"/proc/{os.getpid()}/fd/{descriptor}")
        state = _state(held)
        yield HeldFile(held, state, file_digest(held, limit))
    finally:
        os.close(descriptor)
