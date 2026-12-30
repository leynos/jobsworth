"""Supply bounded Linux file observations for discovery.reconcile.

Walk no-follow descriptors to depth 32, at most 20,000 entries and 1 MiB of
relative path bytes. Probe readability without consuming observed content and
pass traversal gaps to the command alongside regular paths.
"""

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


type Opener = cabc.Callable[..., int]
type Probe = cabc.Callable[[int, str, Opener], bool]


@contextlib.contextmanager
def _directory(path: pathlib.Path, opener: Opener) -> cabc.Generator[int]:
    """Open path components without following links, e.g. project/subdir.

    Yields
    ------
    int
        A borrowed directory descriptor.
    """
    parts = path.parts
    descriptor = opener(path.anchor or ".", _DIRECTORY)
    try:
        for name in parts[int(bool(path.anchor)) :]:
            previous = descriptor
            descriptor = opener(name, _DIRECTORY, dir_fd=previous)
            os.close(previous)
        yield descriptor
    finally:
        os.close(descriptor)


def read_configuration(path: pathlib.Path, *, opener: Opener = os.open) -> str:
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
    with _directory(path.parent, opener) as parent:
        descriptor = opener(path.name, _FLAGS, dir_fd=parent)
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > _BYTES:
            raise ValueError
        raw = stream.read(_BYTES + 1)
        if len(raw) != info.st_size:
            raise ValueError
    return raw.decode("utf-8")


def _readable(parent: int, name: str, opener: Opener) -> bool:
    """Probe read access without consuming file contents.

    Returns
    -------
    bool
        False if opening a lock is denied or its kind changed.
    """
    try:
        descriptor = opener(name, _FLAGS, dir_fd=parent)
        try:
            return stat.S_ISREG(os.fstat(descriptor).st_mode)
        finally:
            os.close(descriptor)
    except OSError:
        return False


def _admit(parent: int, name: str, path: str) -> str:
    """Classify a directory entry without following a link.

    Returns
    -------
    str
        For example, only a regular root metadata file or directory yields skip.
    """
    if discovery.unsafe_name(name):
        return "unsafe_name"
    try:
        mode = os.stat(name, dir_fd=parent, follow_symlinks=False).st_mode
    except OSError:
        # Count inaccessible entries against the same traversal limits.
        return "unreadable"
    if stat.S_IFMT(mode) not in {stat.S_IFDIR, stat.S_IFREG}:
        return "unsafe_entry"
    if name == discovery.ROOT_METADATA:
        return "skip" if path == name else "unsafe_entry"
    return "file" if stat.S_ISREG(mode) else "directory"


class _LimitError(Exception):
    """Stop enumeration without publishing an order-dependent prefix."""


@dataclasses.dataclass(slots=True)
class _Walk:
    """Track limits and relative paths across descriptor recursion."""

    opener: Opener
    probe: Probe
    remaining: int = 20_000
    budget: int = _BYTES
    paths: list[str] = dataclasses.field(default_factory=list)
    gaps: list[discovery.Gap] = dataclasses.field(default_factory=list)

    def visit(self, parent: int, prefix: str = "", depth: int = 0) -> None:
        """Visit one directory, for example the root at depth zero."""
        with os.scandir(parent) as entries:
            for entry in entries:
                name = entry.name
                path = prefix + name
                kind = _admit(parent, name, path)
                if kind == "skip":
                    continue
                self.reserve(path)
                if kind == "directory":
                    self.descend(parent, name, path, depth)
                else:
                    self.record(parent, name, path, kind)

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

    def record(self, parent: int, name: str, path: str, kind: str) -> None:
        """Record a regular manifest or a diagnostic for an unsafe entry."""
        if kind == "file":
            self.paths.append(path)
            if not self.probe(parent, name, self.opener):
                self.gaps.append(discovery.Gap("unreadable", path))
        else:
            self.gaps.append(discovery.Gap(kind, "" if kind == "unsafe_name" else path))

    def descend(self, parent: int, name: str, path: str, depth: int) -> None:
        """Enter a subdirectory, e.g. src, within the recursion limit."""
        if depth >= _DEPTH:
            self.gaps.append(discovery.Gap("depth_limit", path))
            return
        try:
            child = self.opener(name, _DIRECTORY, dir_fd=parent)
            try:
                self.visit(child, path + "/", depth + 1)
            finally:
                os.close(child)
        except OSError:
            self.gaps.append(discovery.Gap("unreadable", path))


def enumerate_inputs(
    root: pathlib.Path,
    *,
    opener: Opener = os.open,
    probe: Probe = _readable,
) -> tuple[tuple[str, ...], tuple[discovery.Gap, ...]]:
    """Collect regular paths without detecting concurrent modifications.

    Returns
    -------
    tuple[tuple[str, ...], tuple[discovery.Gap, ...]]
        For example, an unreadable root returns no paths and an unreadable gap.
    """
    walk = _Walk(opener=opener, probe=probe)
    try:
        with _directory(root, opener) as directory:
            walk.visit(directory)
    except _LimitError:
        return (), (discovery.Gap("inventory_limit"),)
    except OSError:
        walk.gaps.append(discovery.Gap("unreadable"))
    return tuple(sorted(walk.paths)), tuple(sorted(walk.gaps))
