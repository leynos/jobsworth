"""Build disposable programs and inputs for the collection and audit tests.

Tests write short shell scripts through this module and run them as real
processes, so that timeouts, exit statuses and environments are genuine. They
also use it to act between the verification of a file and its use, and to change
one passage of a valid document for each negative case.
"""

import contextlib
import signal
import typing as typ

import pytest

from jobsworth import source_files
from jobsworth.source_files import file_digest

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path


def stand_in(path: Path, body: str) -> Path:
    """Write an executable script, for example one that only exits nonzero.

    Returns
    -------
    Path
        The script's own path, ready to run.
    """
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o700)
    return path


def after_check(
    monkeypatch: pytest.MonkeyPatch, path: Path, act: cabc.Callable[[], object]
) -> None:
    """Act in the moment between a file's verification and its use."""
    expected = file_digest(path, 4096)

    def verify(path: Path, limit: int) -> str:
        """Verify any file, then act if it was the chosen one.

        Returns
        -------
        str
            The digest from before the action.
        """
        verified = file_digest(path, limit)
        if verified == expected:
            act()
        return verified

    monkeypatch.setattr(source_files, "file_digest", verify)


def edit(path: Path, old: str, new: str) -> None:
    """Change a passage that must be present, so that no edit is vacuous."""
    text = path.read_text(encoding="utf-8")
    if old not in text:
        pytest.fail("The edit does not change the witness")
    path.write_text(text.replace(old, new), encoding="utf-8")


@contextlib.contextmanager
def interruptible() -> cabc.Generator[None]:
    """Restore interrupts, which a shell disables for its background jobs."""
    inherited = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, inherited)
