"""Read bounded regular files below a trusted directory without following links.

read_member serves collectors that need one member of a source tree or private
working directory. file_digest streams an operator-supplied file, such as a
scanner or its database, that is too large to hold in memory.
"""

import contextlib
import hashlib
import os
import stat
import typing as typ
from pathlib import PurePosixPath

if typ.TYPE_CHECKING:
    from pathlib import Path

_READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_EXCESS = "file exceeds limit"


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


def _regular_size(descriptor: int) -> int:
    """Measure an open file, refusing directories, pipes and devices.

    Returns
    -------
    int
        Its current size in bytes, for example zero for an empty file.

    Raises
    ------
    OSError
        If the descriptor is not a regular file.
    """
    info = os.fstat(descriptor)
    if not stat.S_ISREG(info.st_mode):
        msg = "not a regular file"
        raise OSError(msg)
    return info.st_size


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
    _regular_size(descriptor)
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

    Links are followed. A special file is refused rather than opened for a
    blocking read, because no tool deadline applies here.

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
    with os.fdopen(descriptor, "rb") as stream:
        if _regular_size(descriptor) > limit:
            raise OSError(_EXCESS)
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
