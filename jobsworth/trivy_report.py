"""Decode one native Trivy report of a Cargo lock without interpreting policy.

decode_report accepts only the members that Trivy 0.77.0 writes for a scan of
a directory holding one lock. An additional member means that something other
than the expected scan ran, for example one that suppressed findings. Native
bytes stay with the caller, who retains them unchanged.
"""

import dataclasses as dc
import itertools
import typing as typ

from jobsworth.explanation_json import decode_json

if typ.TYPE_CHECKING:
    import collections.abc as cabc

_ENVELOPE = {
    "ArtifactName",
    "ArtifactType",
    "CreatedAt",
    "ReportID",
    "SchemaVersion",
    "Trivy",
}
_RESULT = {"Class", "Packages", "Target", "Type"}
_SCHEMA = 2


class ReportError(ValueError):
    """The report does not show a complete scan of one Cargo lock.

    The message is a static reason, for example "missing-result".
    """


@dc.dataclass(frozen=True, slots=True)
class Finding:
    """Identify one native finding, which carries no package source.

    Attributes
    ----------
    pointer : str
        JSON Pointer to the finding within the original report.
    advisory : str
        Advisory identifier exactly as reported.
    name, version : str
        Package identity as reported.
    """

    pointer: str
    advisory: str
    name: str
    version: str


@dc.dataclass(frozen=True, slots=True)
class TrivyReport:
    """The scanner version, every listed package and every finding.

    Attributes
    ----------
    version : str
        Version that the scanner reports for itself.
    packages : tuple[tuple[str, str], ...]
        Names and versions in native order, including repeated entries.
    findings : tuple[Finding, ...]
        Findings in native order.
    """

    version: str
    packages: tuple[tuple[str, str], ...]
    findings: tuple[Finding, ...]


def _require(*, condition: bool, reason: str) -> None:
    """Stop decoding with a static reason, for example "missing-result".

    Raises
    ------
    ReportError
        If the condition does not hold.
    """
    if not condition:
        raise ReportError(reason)


def _object(value: object, reason: str) -> dict[str, object]:
    """Require a JSON object, for example the scanner description.

    Returns
    -------
    dict[str, object]
        Its members.

    Raises
    ------
    ReportError
        If the value has another shape.
    """
    if not isinstance(value, dict):
        raise ReportError(reason)
    return {str(name): member for name, member in value.items()}


def _list(value: object, reason: str) -> list[object]:
    """Require a JSON array, for example the package inventory.

    Returns
    -------
    list[object]
        Its elements in native order.

    Raises
    ------
    ReportError
        If the value has another shape.
    """
    if not isinstance(value, list):
        raise ReportError(reason)
    return list(value)


def _texts(
    record: cabc.Mapping[str, object], names: tuple[str, ...], reason: str
) -> tuple[str, ...]:
    """Read required text members, rejecting blanks and other types.

    Returns
    -------
    tuple[str, ...]
        The original values in the order requested.

    Raises
    ------
    ReportError
        If any member is absent, blank or not text.
    """
    values = [record.get(name) for name in names]
    texts = tuple(item for item in values if isinstance(item, str) and item.strip())
    if len(texts) != len(names):
        raise ReportError(reason)
    return texts


def _envelope(raw: bytes) -> dict[str, object]:
    """Check the report members that surround the results.

    Returns
    -------
    dict[str, object]
        The verified top-level object.

    Raises
    ------
    ReportError
        If the document is not a Trivy file system report.
    """
    reason = "malformed-report"
    try:
        report = _object(decode_json(raw), reason)
    except ValueError, RecursionError:
        raise ReportError(reason) from None
    _require(condition=report.keys() >= _ENVELOPE, reason=reason)
    _require(
        condition=report.keys() <= _ENVELOPE | {"Results"}, reason="unexpected-field"
    )
    schema = report["SchemaVersion"]
    _require(condition=type(schema) is int and schema == _SCHEMA, reason=reason)
    _require(condition=report["ArtifactType"] == "filesystem", reason=reason)
    return report


def _result(report: cabc.Mapping[str, object]) -> dict[str, object]:
    """Select the only result, which must describe the staged lock.

    Returns
    -------
    dict[str, object]
        The Cargo result, with or without findings.
    """
    results = _list(report.get("Results", []), "malformed-report")
    _require(condition=bool(results), reason="missing-result")
    _require(condition=len(results) == 1, reason="unexpected-result")
    result = _object(results[0], "unexpected-result")
    described = (result.get("Target"), result.get("Class"), result.get("Type"))
    _require(
        condition=described == ("Cargo.lock", "lang-pkgs", "cargo"),
        reason="unexpected-result",
    )
    _require(
        condition=result.keys() <= _RESULT | {"Vulnerabilities"},
        reason="unexpected-field",
    )
    return result


def _packages(result: cabc.Mapping[str, object]) -> tuple[tuple[str, str], ...]:
    """List the scanned packages, keeping repeated names and versions.

    Returns
    -------
    tuple[tuple[str, str], ...]
        For example, two sources of one version give two equal pairs.
    """
    reason = "malformed-package"
    packages = []
    for item in _list(result.get("Packages"), reason):
        name, version = _texts(_object(item, reason), ("Name", "Version"), reason)
        packages.append((name, version))
    _require(condition=bool(packages), reason=reason)
    return tuple(packages)


def _finding(index: int, value: object) -> Finding:
    """Read one finding and check its two package identities agree.

    Returns
    -------
    Finding
        The finding with a pointer to its native position.
    """
    reason = "malformed-finding"
    advisory, identifier, name, version = _texts(
        _object(value, reason),
        ("VulnerabilityID", "PkgID", "PkgName", "InstalledVersion"),
        reason,
    )
    _require(condition=identifier == f"{name}@{version}", reason=reason)
    return Finding(f"/Results/0/Vulnerabilities/{index}", advisory, name, version)


def decode_report(raw: bytes) -> TrivyReport:
    """Decode a report, for example rejecting one without any results.

    Parameters
    ----------
    raw : bytes
        Native report bytes. The caller limits their size.

    Returns
    -------
    TrivyReport
        The whole inventory and every finding, even when there are none.

    Notes
    -----
    Any departure from the expected report raises ReportError with a static
    reason. No partial result is available.
    """
    report = _envelope(raw)
    scanner = _object(report["Trivy"], "malformed-report")
    (version,) = _texts(scanner, ("Version",), "malformed-report")
    result = _result(report)
    packages = _packages(result)
    native = _list(result.get("Vulnerabilities", []), "malformed-finding")
    findings = tuple(itertools.starmap(_finding, enumerate(native)))
    listed = frozenset(packages)
    _require(
        condition=all((item.name, item.version) in listed for item in findings),
        reason="unlisted-finding",
    )
    return TrivyReport(version, packages, findings)
