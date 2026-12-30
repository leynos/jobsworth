"""Read trusted local evidence for the explain command registered by cli.

Use one non-following descriptor per regular file and explanation_json.require
to enforce a 1 MiB sidecar and 32 MiB report limit. Pass the original bytes to
explanation.explain_record and render only verified results or fixed errors.
"""

import collections.abc as cabc
import os
import pathlib
import stat
import sys
import typing as typ

import cyclopts

from jobsworth.explanation import explain_record
from jobsworth.explanation_json import require

_MIB = 1024 * 1024
type _Reader = cabc.Callable[[str, int], bytes]


def _read(path: str, limit: int) -> bytes:
    """Read from one descriptor, including a sentinel byte for overflow.

    Returns
    -------
    bytes
        The entire regular file, for example a private sidecar.
    """
    descriptor = os.open(
        pathlib.Path(path), os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    )
    try:
        info = os.fstat(descriptor)
        require(condition=stat.S_ISREG(info.st_mode) and info.st_size <= limit)
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(limit + 1)
        require(condition=len(raw) == info.st_size)
        return raw
    finally:
        os.close(descriptor)


def explain(
    occurrence: str = "",
    *,
    sidecar: str = "",
    report: str = "",
    reader: typ.Annotated[_Reader, cyclopts.Parameter(parse=False)] = _read,
) -> None:
    """Explain one private historical decision using trusted records.

    Supply OCCURRENCE, --sidecar FILE and --report FILE. Exit zero means
    that the recorded location was verified, even for a rejected grant.
    The digest checks consistency and cannot authenticate the writer.

    Raises
    ------
    SystemExit
        Missing arguments return three and incomplete evidence returns two.
    """
    if not all((occurrence, sidecar, report)):
        print("invalid_request", file=sys.stderr)
        raise SystemExit(3)
    try:
        result = explain_record(
            occurrence, reader(sidecar, _MIB), reader(report, 32 * _MIB)
        )
    except OSError, ValueError, RecursionError, OverflowError:
        print("incomplete_evidence", file=sys.stderr)
        raise SystemExit(2) from None
    print(result.decode("ascii"))
