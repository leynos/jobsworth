"""Collect native vulnerability evidence for one Cargo lock with pinned Trivy.

collect_lock verifies the scanner and its database, scans a private copy of
the lock alone and compares the reported packages with the lock. It returns
every problem by name and the unchanged report, because Trivy exits zero even
when it examined nothing.
"""

import collections
import dataclasses as dc
import datetime as dt
import tempfile
import typing as typ
from pathlib import Path

from jobsworth.cargo_lock import inventory
from jobsworth.explanation_json import decode_json, digest, members
from jobsworth.report_store import REPORT_LIMIT
from jobsworth.source_files import HeldFile, hold, read_member
from jobsworth.tool_runs import ERROR_LIMIT, ToolCall, is_staging_in, run_tool
from jobsworth.trivy_report import Finding, ReportError, decode_report

if typ.TYPE_CHECKING:
    from jobsworth.cargo_lock import Inventory

_FEED_LIMIT = 4096
_PROGRAM_LIMIT = 1024**3
_DATABASE_LIMIT = 16 * 1024**3
_FEED_VERSION = 2
_TIMEOUT = 300.0
_ARGUMENTS = (
    "fs",
    "--config=",
    "--ignorefile=",
    "--cache-backend=memory",
    "--skip-db-update",
    "--skip-java-db-update",
    "--offline-scan",
    "--skip-version-check",
    "--disable-telemetry",
    "--no-progress",
    "--scanners=vuln",
    "--pkg-types=library",
    "--format=json",
    "--cache-dir=../cache",
    "--output=../report.json",
    "../lock",
)


@dc.dataclass(frozen=True, slots=True)
class ScannerPin:
    """The only scanner build whose reports are understood.

    Attributes
    ----------
    version : str
        Version that the report must name.
    digest : str
        SHA-256 identifier of the executable.
    """

    version: str
    digest: str


# The Linux x86-64 executable from the signed v0.77.0 release archive.
TRIVY = ScannerPin(
    "0.77.0",
    "sha256:ced1c210b96d6c27142c6d08b2abcd5a818cc3248c9d98deb23e8f93ed39ac37",
)


@dc.dataclass(frozen=True, slots=True)
class Scanner:
    """Operator-supplied scanner files.

    Attributes
    ----------
    program : Path
        Trivy executable.
    cache : Path
        Trivy cache directory, containing ``db/trivy.db`` and its metadata.
    timeout : float
        Seconds allowed for one scan.
    """

    program: Path
    cache: Path
    timeout: float = _TIMEOUT


@dc.dataclass(frozen=True, slots=True)
class Feed:
    """Identify the vulnerability database used for a scan.

    Attributes
    ----------
    identity : str
        Schema version and publication time, for example
        ``trivy-db:2:2026-12-31T07:08:14Z``.
    database, metadata : str
        SHA-256 identifiers of the two database files.
    next_update : str
        When the publisher expected to replace this database.
    """

    identity: str
    database: str
    metadata: str
    next_update: str


@dc.dataclass(frozen=True, slots=True)
class Collection:
    """Everything one attempt produced. Only an empty problem list is complete.

    Attributes
    ----------
    problems : tuple[str, ...]
        Static names, for example ``incomplete-inventory``.
    report : bytes or None
        Original report bytes, even when they could not be decoded.
    findings : tuple[Finding, ...]
        Decoded findings, which are partial if there are problems.
    feed : Feed or None
        The database, once identified.
    """

    problems: tuple[str, ...]
    report: bytes | None = None
    findings: tuple[Finding, ...] = ()
    feed: Feed | None = None


def _stamp(record: dict[str, object], name: str) -> str:
    """Read a publication time without changing its precision.

    Returns
    -------
    str
        The original text, for example "2026-12-31T07:08:14Z".

    Raises
    ------
    ValueError
        If the member is not text for a time with a zone.
    """
    value = record[name]
    if not isinstance(value, str) or dt.datetime.fromisoformat(value).tzinfo is None:
        raise ValueError
    return value


def _describe_feed(raw: bytes, database: str) -> Feed | None:
    """Read the database's published version and times.

    Returns
    -------
    Feed | None
        None for malformed metadata or an unsupported database.
    """
    try:
        record = members(decode_json(raw))
        if type(record["Version"]) is not int or record["Version"] != _FEED_VERSION:
            return None
        return Feed(
            identity=f"trivy-db:{_FEED_VERSION}:{_stamp(record, 'UpdatedAt')}",
            database=database,
            metadata=digest(raw),
            next_update=_stamp(record, "NextUpdate"),
        )
    except ValueError, KeyError, RecursionError:
        return None


@dc.dataclass(frozen=True, slots=True)
class _Scan:
    """Verified files and original inputs for one scan."""

    program: HeldFile
    database: HeldFile
    metadata: bytes
    lock: bytes
    timeout: float


def _scan(work: Path, scan: _Scan) -> tuple[bytes | None, tuple[str, ...]]:
    """Scan a private directory that holds only the lock.

    A manifest beside the lock would make Trivy omit development packages.

    Returns
    -------
    tuple[bytes | None, tuple[str, ...]]
        The report, if one was written, and any execution problems.
    """
    for name in ("lock", "run", "cache/db"):
        (work / name).mkdir(parents=True)
    (work / "lock" / "Cargo.lock").write_bytes(scan.lock)
    (work / "cache" / "db" / "metadata.json").write_bytes(scan.metadata)
    (work / "cache" / "db" / "trivy.db").symlink_to(scan.database.path)
    # Relative names keep the private directory out of the report.
    call = ToolCall(
        label="trivy",
        program=scan.program.path,
        arguments=_ARGUMENTS,
        environment=(("PATH", "/usr/bin"), ("HOME", "/nonexistent")),
        directory=work / "run",
        timeout=scan.timeout,
        output_limit=ERROR_LIMIT,
    )
    failure = run_tool(call, work / "stdout", work / "stderr")
    problems = () if failure is None else (failure,)
    try:
        return read_member(work, "report.json", REPORT_LIMIT), problems
    except OSError:
        return None, (*problems, "report-unreadable")


def _scan_privately(scan: _Scan) -> tuple[bytes | None, tuple[str, ...]]:
    """Own the scan's directory, reporting a failure to create or remove it.

    Returns
    -------
    tuple[bytes | None, tuple[str, ...]]
        The scan's result, or no report and "trivy-setup-failed".
    """
    try:
        with tempfile.TemporaryDirectory(prefix="jobsworth-trivy-") as temporary:
            raw, problems = _scan(Path(temporary), scan)
    except OSError:
        return None, ("trivy-setup-failed",)
    if not (scan.program.is_unchanged and scan.database.is_unchanged):
        problems = (*problems, "scanner-changed")
    return raw, problems


def _check_report(
    raw: bytes, lock: Inventory, pin: ScannerPin
) -> tuple[tuple[Finding, ...], tuple[str, ...]]:
    """Compare the report with the pin and with every package in the lock.

    Returns
    -------
    tuple[tuple[Finding, ...], tuple[str, ...]]
        Decoded findings and any problems, for example a missing package.
    """
    try:
        report = decode_report(raw)
    except ReportError as error:
        return (), (str(error),)
    problems = []
    if report.version != pin.version:
        problems.append("trivy-version")
    # Two sources of one version are two rows, so sets would hide a loss.
    expected = collections.Counter((row.name, row.version) for row in lock.rows)
    if collections.Counter(report.packages) != expected:
        problems.append("incomplete-inventory")
    return report.findings, tuple(problems)


def _collect(
    lock: bytes, scanner: Scanner, program: HeldFile
) -> tuple[bytes | None, tuple[str, ...], Feed | None]:
    """Identify the database and scan with exactly that database.

    Returns
    -------
    tuple[bytes | None, tuple[str, ...], Feed | None]
        The report, any problems and the database if it was identified.
    """
    directory = scanner.cache / "db"
    try:
        metadata = read_member(directory, "metadata.json", _FEED_LIMIT)
        with hold(directory / "trivy.db", _DATABASE_LIMIT) as database:
            feed = _describe_feed(metadata, database.digest)
            if feed is None:
                return None, ("feed-invalid",), None
            scan = _Scan(program, database, metadata, lock, scanner.timeout)
            return *_scan_privately(scan), feed
    except OSError:
        return None, ("feed-invalid",), None


def _staging_problem(source: Path) -> str | None:
    """Refuse to place temporary files in the audited tree.

    Returns
    -------
    str | None
        A problem name, for example "temporary-in-source", or None.
    """
    try:
        return "temporary-in-source" if is_staging_in(source) else None
    except OSError:
        return "trivy-setup-failed"


def collect_lock(
    lock: bytes, source: Path, scanner: Scanner, pin: ScannerPin = TRIVY
) -> Collection:
    """Scan one lock, for example reporting a silent partial scan by name.

    Parameters
    ----------
    lock : bytes
        Original ``Cargo.lock`` contents.
    source : Path
        Audited tree. It is not read, and nothing is written below it.
    scanner : Scanner
        Local scanner and database. Neither is downloaded or updated.
    pin : ScannerPin
        Accepted scanner build. Only tests should replace the default.

    Returns
    -------
    Collection
        Complete evidence if ``problems`` is empty. Otherwise the remaining
        members hold whatever was obtained.
    """
    rows = inventory(lock)
    if rows is None:
        return Collection(("lock-invalid",))
    problem = _staging_problem(source)
    if problem is not None:
        return Collection((problem,))
    try:
        with hold(scanner.program, _PROGRAM_LIMIT) as program:
            if program.digest != pin.digest:
                return Collection(("trivy-unpinned",))
            raw, problems, feed = _collect(lock, scanner, program)
    except OSError:
        return Collection(("trivy-unusable",))
    if raw is None:
        return Collection(problems, feed=feed)
    findings, faults = _check_report(raw, rows, pin)
    return Collection((*problems, *faults), raw, findings, feed)
