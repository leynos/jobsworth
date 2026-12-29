"""Linux filesystem adapter for bounded project inventory reads."""

import contextlib
import dataclasses
import os
import stat
import typing as typ

from jobsworth import discovery

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    import pathlib

_BYTES = 1 << 20
_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_DIRECTORY = _FLAGS | os.O_DIRECTORY
_DEPTH = 32


@contextlib.contextmanager
def _directory(path: pathlib.Path) -> cabc.Generator[int]:
    """Open path components without following links, e.g. project/subdir.

    Yields
    ------
    int
        A borrowed directory descriptor.
    """
    parts = path.parts
    descriptor = os.open(path.anchor or ".", _DIRECTORY)
    try:
        for name in parts[int(bool(path.anchor)) :]:
            previous = descriptor
            descriptor = os.open(name, _DIRECTORY, dir_fd=previous)
            os.close(previous)
        yield descriptor
    finally:
        os.close(descriptor)


def read_configuration(path: pathlib.Path) -> str:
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
    with _directory(path.parent) as parent:
        descriptor = os.open(path.name, _FLAGS, dir_fd=parent)
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > _BYTES:
            raise ValueError
        raw = stream.read(_BYTES + 1)
        if len(raw) != info.st_size:
            raise ValueError
    return raw.decode("utf-8")


def _readable(parent: int, name: str) -> bool:
    """Probe read access without consuming file contents.

    Returns
    -------
    bool
        False if opening a lock is denied or its kind changed.
    """
    try:
        descriptor = os.open(name, _FLAGS, dir_fd=parent)
        try:
            return stat.S_ISREG(os.fstat(descriptor).st_mode)
        finally:
            os.close(descriptor)
    except OSError:
        return False


class _LimitError(Exception):
    """Stop enumeration without publishing an order-dependent prefix."""


@dataclasses.dataclass(slots=True)
class _Walk:
    """Track limits and relative paths across descriptor recursion."""

    remaining: int = 20_000
    budget: int = _BYTES
    paths: list[str] = dataclasses.field(default_factory=list)
    gaps: list[discovery.Gap] = dataclasses.field(default_factory=list)

    def visit(self, parent: int, prefix: str = "", depth: int = 0) -> None:
        """Visit one directory, for example the root at depth zero."""
        with os.scandir(parent) as entries:
            for entry in entries:
                name = entry.name
                if not prefix and name == ".git":
                    metadata = os.stat(name, dir_fd=parent, follow_symlinks=False)
                    if stat.S_IFMT(metadata.st_mode) in {stat.S_IFDIR, stat.S_IFREG}:
                        continue
                path = prefix + name
                self.reserve(path)
                self.record(parent, name, path, depth)

    def reserve(self, path: str) -> None:
        """Charge each entry including ignored files, e.g. README.

        Raises
        ------
        _LimitError
            When traversal exceeds its declared bounds.
        """
        self.remaining -= 1
        self.budget -= len(os.fsencode(path))
        if min(self.remaining, self.budget) < 0:
            raise _LimitError

    def record(self, parent: int, name: str, path: str, depth: int) -> None:
        """Admit one entry, for example a regular manifest file."""
        if discovery.unsafe_name(name):
            self.gaps.append(discovery.Gap("unsafe_name"))
            return
        mode = os.stat(name, dir_fd=parent, follow_symlinks=False).st_mode
        if name == ".git" or stat.S_IFMT(mode) not in {stat.S_IFDIR, stat.S_IFREG}:
            self.gaps.append(discovery.Gap("unsafe_entry", path))
        elif stat.S_ISREG(mode):
            self.paths.append(path)
            if not _readable(parent, name):
                self.gaps.append(discovery.Gap("unreadable", path))
        else:
            self.descend(parent, name, path, depth)

    def descend(self, parent: int, name: str, path: str, depth: int) -> None:
        """Enter a subdirectory, e.g. src, within the recursion limit."""
        if depth >= _DEPTH:
            self.gaps.append(discovery.Gap("depth_limit", path))
            return
        child = os.open(name, _DIRECTORY, dir_fd=parent)
        try:
            self.visit(child, path + "/", depth + 1)
        finally:
            os.close(child)


def enumerate_inputs(
    root: pathlib.Path,
) -> tuple[tuple[str, ...], tuple[discovery.Gap, ...]]:
    """Collect regular paths from a stable project tree.

    Returns
    -------
    tuple[tuple[str, ...], tuple[discovery.Gap, ...]]
        For example, an unreadable root returns no paths and an unreadable gap.
    """
    walk = _Walk()
    try:
        with _directory(root) as directory:
            walk.visit(directory)
    except _LimitError:
        return (), (discovery.Gap("inventory_limit"),)
    except OSError:
        return (), (discovery.Gap("unreadable"),)
    return tuple(sorted(walk.paths)), tuple(sorted(walk.gaps))
