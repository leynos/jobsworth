"""Bounded local policy reads anchored to a trusted directory."""

import contextlib
import os
import pathlib
import stat

_LIMIT = 1024 * 1024
_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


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
    path = pathlib.Path(relative)
    if not path.name:
        raise OSError
    if path.is_absolute() or ".." in path.parts:
        raise OSError
    with contextlib.ExitStack() as stack:
        directory = os.open(parent, _FLAGS | os.O_DIRECTORY)
        stack.callback(os.close, directory)
        for part in path.parts[:-1]:
            directory = os.open(part, _FLAGS | os.O_DIRECTORY, dir_fd=directory)
            stack.callback(os.close, directory)
        descriptor = os.open(path.name, _FLAGS, dir_fd=directory)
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
