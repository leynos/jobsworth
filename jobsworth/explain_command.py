"""Read trusted local evidence for the explain command registered by cli.

Use one non-following descriptor per regular file and explanation_json.require
to enforce a 1 MiB sidecar and 32 MiB report limit. Pass the original bytes to
explanation.explain_record. For retained records use the verified object
reader and retained_decision.replay_record. Render only verified results or
fixed errors.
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
from jobsworth.report_files import ReportFiles
from jobsworth.report_store import ReportStore, RetentionError, validate_key
from jobsworth.retained_decision import replay_record

_MIB = 1024 * 1024
_REPLAY_REASONS = {
    "missing": "missing",
    "unreadable": "unreadable",
    "object-size": "damaged",
    "object-content": "damaged",
    "object-permissions": "unsafe",
    "unsafe-object": "unsafe",
    "unsafe-root": "unsafe",
    "decision-binding": "binding",
    "evaluation-time": "binding",
}
type StoreFactory = cabc.Callable[[pathlib.Path, pathlib.Path], ReportStore]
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


class ExplainOptions(typ.TypedDict, total=False):
    """Preserve each supplied option, including explicitly empty values."""

    sidecar: str
    report: str
    record: str
    store: str
    source_root: str


def _invalid() -> typ.Never:
    """Refuse an invalid invocation without echoing private arguments.

    Raises
    ------
    SystemExit
        Status three, for example when both modes are requested.
    """
    print("invalid_request", file=sys.stderr)
    raise SystemExit(3)


def _path(value: str | None) -> str:
    """Admit a single path argument without touching the filesystem.

    Returns
    -------
    str
        The unchanged non-empty path, including any spaces.
    """
    if not isinstance(value, str) or not value:
        _invalid()
    if "\0" in value:
        _invalid()
    return value


def _retained(
    occurrence: str, options: ExplainOptions, store_factory: StoreFactory
) -> bytes:
    """Verify the complete retained request before looking up its index.

    Returns
    -------
    bytes
        The same canonical bytes as the historical file invocation.
    """
    key = options.get("record", "")
    root = _path(options.get("store"))
    source = _path(options.get("source_root"))
    try:
        validate_key(occurrence)
        validate_key(key)
    except RetentionError:
        _invalid()
    store = store_factory(pathlib.Path(root), pathlib.Path(source))
    return replay_record(store, occurrence, key)


def _resolve(
    occurrence: str,
    options: ExplainOptions,
    reader: _Reader,
    store_factory: StoreFactory,
) -> bytes:
    """Select one complete mode, rejecting mixed requests before any reads.

    Returns
    -------
    bytes
        A verified explanation for either form of the command.
    """
    if not occurrence:
        _invalid()
    if options.keys() == {"record", "store", "source_root"}:
        return _retained(occurrence, options, store_factory)
    if options.keys() != {"sidecar", "report"}:
        _invalid()
    sidecar = _path(options.get("sidecar"))
    report = _path(options.get("report"))
    return explain_record(occurrence, reader(sidecar, _MIB), reader(report, 32 * _MIB))


def _replay_reason(error: Exception) -> str:
    """Map private failure details to a closed set of operator actions.

    Returns
    -------
    str
        A fixed category, for example damaged for a digest mismatch.
        Schema, encoding and unclassified errors share the record category.
    """
    match error:
        case RetentionError(args=(reason,)) if type(reason) is str:
            return _REPLAY_REASONS.get(reason, "invalid-record")
        case _:
            return "invalid-record"


def _incomplete(options: ExplainOptions, error: Exception) -> typ.Never:
    """Emit the fixed private diagnostic for the selected replay mode.

    Raises
    ------
    SystemExit
        Status two, for example when a receipt is missing.
    """
    diagnostic = "incomplete_evidence"
    if "record" in options:
        diagnostic += " " + _replay_reason(error)
    print(diagnostic, file=sys.stderr)
    raise SystemExit(2) from None


def explain(
    occurrence: str = "",
    *,
    reader: typ.Annotated[_Reader, cyclopts.Parameter(parse=False)] = _read,
    store_factory: typ.Annotated[
        StoreFactory, cyclopts.Parameter(parse=False)
    ] = ReportFiles,
    **options: typ.Unpack[ExplainOptions],
) -> None:
    """Explain one private historical decision using trusted records.

    Supply OCCURRENCE with either --sidecar FILE and --report FILE or
    --record DIGEST, --store DIR and --source-root DIR. Provide a trusted
    record digest independently of the store. Exit zero verifies the recorded
    location, even for a rejected grant. Digests cannot authenticate writers.

    File mode uses the supplied reader. Retained mode calls the store factory
    with the object directory and source root only after argument validation.
    Missing, unreadable and inconsistent evidence produce private diagnostics.

    Invalid arguments return three and incomplete evidence returns two.
    """
    try:
        result = _resolve(occurrence, options, reader, store_factory)
    except (OSError, ValueError, RecursionError, OverflowError) as error:
        _incomplete(options, error)
    print(result.decode("ascii"))
