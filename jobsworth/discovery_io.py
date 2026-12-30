"""Share no-follow descriptor access between discovery and configuration reads.

The configuration reader checks file bounds and encoding. The command owns
document admission, while traversal independently consumes directory listings.
"""

import contextlib
import dataclasses
import os
import stat
import typing as typ

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    import pathlib

BYTE_LIMIT = 1 << 20
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
DIRECTORY_FLAGS = FILE_FLAGS | os.O_DIRECTORY
type Opener = cabc.Callable[..., int]
type Listing = contextlib.AbstractContextManager[cabc.Iterable[os.DirEntry[str]]]


@dataclasses.dataclass(frozen=True, slots=True)
class FileAccess:
    """Select the descriptor operations for a single discovery query.

    For example, supply an alternate scandir to replay an interrupted listing
    without affecting another query in the same process.
    """

    opener: Opener = os.open
    scandir: cabc.Callable[[int], Listing] = os.scandir
    stat: cabc.Callable[..., os.stat_result] = os.stat
    fstat: cabc.Callable[[int], os.stat_result] = os.fstat


DEFAULT_ACCESS = FileAccess()


@contextlib.contextmanager
def open_directory(path: pathlib.Path, opener: Opener) -> cabc.Generator[int]:
    """Open path components without following links, e.g. project/subdir.

    Yields
    ------
    int
        A borrowed directory descriptor.
    """
    parts = path.parts
    descriptor = opener(path.anchor or ".", DIRECTORY_FLAGS)
    try:
        for name in parts[int(bool(path.anchor)) :]:
            previous = descriptor
            descriptor = opener(name, DIRECTORY_FLAGS, dir_fd=previous)
            os.close(previous)
        yield descriptor
    finally:
        os.close(descriptor)


def read_configuration(
    path: pathlib.Path,
    *,
    opener: Opener | None = None,
    access: FileAccess = DEFAULT_ACCESS,
) -> str:
    """Read one bounded regular file from the supplied configuration path.

    Returns
    -------
    str
        UTF-8 text, e.g. the contents of jobsworth.toml.

    Raises
    ------
    ValueError
        If the input is special, oversized or changes size.
    """
    opener = access.opener if opener is None else opener
    with open_directory(path.parent, opener) as parent:
        descriptor = opener(path.name, FILE_FLAGS, dir_fd=parent)
    with os.fdopen(descriptor, "rb") as stream:
        info = access.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > BYTE_LIMIT:
            raise ValueError
        raw = stream.read(BYTE_LIMIT + 1)
        if len(raw) != info.st_size:
            raise ValueError
    return raw.decode("utf-8")
