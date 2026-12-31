"""Define the ``jobsworth audit`` command registered by cli.

The command admits policy before it runs any tool. It prints one private JSON
summary and exits with the summary's status.
"""

import dataclasses as dc
import pathlib
import sys
import typing as typ

import cyclopts

from jobsworth.audit import AuditTools, run_audit, utc_now
from jobsworth.audit_policy import InvalidPolicyError, load_policy
from jobsworth.audit_records import encode_refusal, encode_result
from jobsworth.cargo_capture import CargoTool
from jobsworth.report_files import ReportFiles
from jobsworth.trivy_collection import TRIVY, Scanner


@dc.dataclass(frozen=True, slots=True, kw_only=True)
class AuditPaths:
    """Files and directories that the operator must name.

    Attributes
    ----------
    source : str
        Source tree to audit. It is only read.
    evidence : str
        Existing private directory (mode 0700) outside the source tree.
    trivy : str
        Trivy 0.77.0 executable for Linux x86-64.
    trivy_db : str
        Trivy cache directory that contains db/trivy.db.
    cargo : str
        Cargo executable in a real toolchain directory, not a rustup proxy.
    cargo_home : str
        Cargo home that holds every locked package.
    """

    source: str
    evidence: str
    trivy: str
    trivy_db: str
    cargo: str
    cargo_home: str


def _path(value: str) -> pathlib.Path:
    """Refuse an empty path, which would silently mean the working directory.

    Returns
    -------
    pathlib.Path
        The path as supplied.

    Raises
    ------
    SystemExit
        With status three for an empty value or one containing NUL.
    """
    if not value or "\0" in value:
        print("invalid_request", file=sys.stderr)
        raise SystemExit(3)
    return pathlib.Path(value)


def _finish(summary: bytes, status: int) -> typ.Never:
    """Print the summary, then stop with its status.

    Raises
    ------
    SystemExit
        Always, for example with status one for an unaccepted finding.
    """
    print(summary.decode("ascii"))
    raise SystemExit(status)


def audit(
    config: str, *, paths: typ.Annotated[AuditPaths, cyclopts.Parameter(name="*")]
) -> None:
    """Audit Cargo dependencies against local policy.

    CONFIG names a version-one configuration with local-only authority. Its
    exception ledger is read from the same directory. Evidence is retained in
    the evidence directory, and a private JSON summary is printed.

    Exit zero means complete evidence without an unaccepted finding. One means
    an unaccepted finding, two means incomplete evidence, and three means an
    invalid request or policy.

    Parameters
    ----------
    config : str
        Configuration file, for example jobsworth.toml.
    paths : AuditPaths
        Source, evidence and tool locations. Every one is required.
    """
    configuration = _path(config)
    named = {name: _path(value) for name, value in dc.asdict(paths).items()}
    try:
        policy = load_policy(configuration)
    except InvalidPolicyError as error:
        _finish(encode_refusal(error.diagnostics), 3)
    tools = AuditTools(
        Scanner(named["trivy"], named["trivy_db"]),
        CargoTool(named["cargo"], named["cargo_home"]),
        pin=TRIVY,
        clock=utc_now,
    )
    store = ReportFiles(named["evidence"], named["source"])
    result = run_audit(policy, named["source"], store, tools)
    _finish(encode_result(result), int(result.outcome.status))
