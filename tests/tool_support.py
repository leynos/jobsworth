"""Build disposable programs that stand in for the external scanners.

Collection tests write short shell scripts through this module and run them as
real processes, so that timeouts, exit statuses and environments are genuine.
"""

import typing as typ

if typ.TYPE_CHECKING:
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
