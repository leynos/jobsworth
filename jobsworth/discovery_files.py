"""Supply bounded Linux file observations for discovery.reconcile.

Walk no-follow descriptors to depth 32, at most 20,000 entries and 1 MiB of
relative path bytes. Probe readability without consuming observed content and
pass traversal gaps to the command alongside regular paths. Retain the
Opener and read_configuration aliases for existing adapter callers only.
"""

import dataclasses
import os
import stat
import typing as typ

from jobsworth import discovery
from jobsworth.discovery_io import (
    BYTE_LIMIT,
    DEFAULT_ACCESS,
    DIRECTORY_FLAGS,
    FILE_FLAGS,
    FileAccess,
    open_directory,
)
from jobsworth.discovery_io import Opener as Opener
from jobsworth.discovery_io import read_configuration as read_configuration

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    import pathlib

_DEPTH = 32

type Probe = cabc.Callable[[int, str, Opener], bool]


def _readable(parent: int, name: str, access: FileAccess) -> bool:
    """Probe read access without consuming file contents.

    Returns
    -------
    bool
        False if opening a lock is denied or its kind changed.
    """
    try:
        descriptor = access.opener(name, FILE_FLAGS, dir_fd=parent)
        try:
            return stat.S_ISREG(access.fstat(descriptor).st_mode)
        finally:
            os.close(descriptor)
    except OSError:
        return False


type _RecordKind = typ.Literal["file", "unsafe_entry", "unreadable", "unsafe_name"]
type _EntryKind = _RecordKind | typ.Literal["skip", "directory"]


def _admit(parent: int, name: str, path: str, access: FileAccess) -> _EntryKind:
    """Classify a directory entry without following a link.

    Returns
    -------
    _EntryKind
        For example, only a regular root metadata file or directory yields skip.
    """
    if discovery.unsafe_name(name):
        return "unsafe_name"
    try:
        mode = access.stat(name, dir_fd=parent, follow_symlinks=False).st_mode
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

    access: FileAccess
    probe: Probe | None
    remaining: int = 20_000
    budget: int = BYTE_LIMIT
    paths: list[str] = dataclasses.field(default_factory=list)
    gaps: list[discovery.Gap] = dataclasses.field(default_factory=list)

    def visit(self, parent: int, prefix: str = "", depth: int = 0) -> None:
        """Visit one directory, for example the root at depth zero."""
        with self.access.scandir(parent) as entries:
            for entry in entries:
                name = entry.name
                path = prefix + name
                kind = _admit(parent, name, path, self.access)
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

    def record(self, parent: int, name: str, path: str, kind: _RecordKind) -> None:
        """Record a regular manifest or a diagnostic for an unsafe entry."""
        if kind == "file":
            self.paths.append(path)
            readable = (
                _readable(parent, name, self.access)
                if self.probe is None
                else self.probe(parent, name, self.access.opener)
            )
            if not readable:
                self.gaps.append(discovery.Gap("unreadable", path))
        else:
            self.gaps.append(discovery.Gap(kind, "" if kind == "unsafe_name" else path))

    def descend(self, parent: int, name: str, path: str, depth: int) -> None:
        """Enter a subdirectory, e.g. src, within the recursion limit."""
        if depth >= _DEPTH:
            self.gaps.append(discovery.Gap("depth_limit", path))
            return
        try:
            child = self.access.opener(name, DIRECTORY_FLAGS, dir_fd=parent)
            try:
                self.visit(child, path + "/", depth + 1)
            finally:
                os.close(child)
        except OSError:
            self.gaps.append(discovery.Gap("unreadable", path))


def enumerate_inputs(
    root: pathlib.Path,
    *,
    opener: Opener | None = None,
    probe: Probe | None = None,
    access: FileAccess = DEFAULT_ACCESS,
) -> tuple[tuple[str, ...], tuple[discovery.Gap, ...]]:
    """Collect regular paths without detecting concurrent modifications.

    An explicit opener overrides access.opener, including for a supplied
    probe. Other descriptor operations remain those of the selected access.

    Returns
    -------
    tuple[tuple[str, ...], tuple[discovery.Gap, ...]]
        For example, an unreadable root returns no paths and an unreadable gap.
    """
    if opener is not None:
        access = dataclasses.replace(access, opener=opener)
    walk = _Walk(access=access, probe=probe)
    try:
        with open_directory(root, access.opener) as directory:
            walk.visit(directory)
    except _LimitError:
        return (), (discovery.Gap("inventory_limit"),)
    except OSError:
        walk.gaps.append(discovery.Gap("unreadable"))
    return tuple(sorted(walk.paths)), tuple(sorted(walk.gaps))
