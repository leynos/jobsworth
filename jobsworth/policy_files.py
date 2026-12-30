"""Read bounded policy files from a trusted directory.

Reject links, special files and excessive input before decoding the bytes
supplied to the offline policy loader.
"""

import contextlib
import os
import pathlib
import stat

_LIMIT = 1024 * 1024
_UNAVAILABLE = "safe policy reads unavailable"


def read_policy_file(parent: pathlib.Path, relative: str) -> str:
    """Open a bounded regular file relative to an operator-controlled parent.

    Returns
    -------
    str
        Exact decoded document, for example the configured local ledger.

    Raises
    ------
    OSError
        If any component is unsafe or the document is too large.
    """
    flags, directory_flags = _safe_flags()
    path = pathlib.Path(relative)
    if not path.name:
        raise OSError
    if path.is_absolute() or ".." in path.parts:
        raise OSError
    with contextlib.ExitStack() as stack:
        directory = os.open(parent, directory_flags)
        stack.callback(os.close, directory)
        for part in path.parts[:-1]:
            directory = os.open(part, directory_flags, dir_fd=directory)
            stack.callback(os.close, directory)
        descriptor = os.open(path.name, flags, dir_fd=directory)
        stack.callback(os.close, descriptor)
        return _bounded_document(descriptor)


def _bounded_document(descriptor: int) -> str:
    """Read from an already pinned descriptor without taking ownership.

    Returns
    -------
    str
        Exact UTF-8 text, for example a configuration.

    Raises
    ------
    OSError
        For special files or policy exceeding the size limit.
    """
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        raise OSError
    with os.fdopen(descriptor, "rb", closefd=False) as stream:
        data = stream.read(_LIMIT + 1)
    if len(data) > _LIMIT:
        raise OSError
    return data.decode()


def _safe_flags() -> tuple[int, int]:
    """Require the complete platform contract only when reading policy.

    Returns
    -------
    tuple[int, int]
        File and directory flags, both refusing symbolic links.

    Raises
    ------
    OSError
        When descriptor-relative opening or safe flags are absent.
    """
    try:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        directory_flags = flags | os.O_DIRECTORY
    except AttributeError as error:
        raise OSError(_UNAVAILABLE) from error
    if os.open not in os.supports_dir_fd:
        raise OSError(_UNAVAILABLE)
    return flags, directory_flags
