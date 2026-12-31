"""Describe an audit's evidence and result as versioned private records.

The coverage and diagnostics records are retained beside each decision. The
summary is printed for the operator, who needs its digests to replay one. All
of them name dependencies, so none is suitable for publication.
"""

import dataclasses as dc
import typing as typ

from jobsworth.explanation_json import canonical, digest

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.cargo_capture import CargoCapture
    from jobsworth.cargo_findings import BoundFinding
    from jobsworth.outcomes import Diagnostic, Observation, Outcome
    from jobsworth.package_publication import PublishedPackage
    from jobsworth.policy import Target
    from jobsworth.trivy_collection import Collection

# The capture always takes the widest selection, so this is fixed.
_SELECTION = {"features": "all", "kinds": "all", "members": "all", "platforms": "all"}


@dc.dataclass(frozen=True, slots=True)
class NativeEvidence:
    """The scan and capture of one lock, whether or not they succeeded."""

    lock: bytes
    scanner_version: str
    scan: Collection
    graph: CargoCapture


@dc.dataclass(frozen=True, slots=True)
class TargetEvidence:
    """What one attempt to examine a target obtained, before any policy.

    Attributes
    ----------
    target : Target
        The configured target.
    problems : tuple[str, ...]
        Every reason that its evidence is incomplete.
    observations : tuple[Observation, ...]
        One state for each required capability.
    inputs : tuple[tuple[str, str], ...]
        Names and digests of the files and tools that were used.
    native : NativeEvidence or None
        Collected evidence, unless the target could not be examined at all.
    """

    target: Target
    problems: tuple[str, ...]
    observations: tuple[Observation, ...]
    inputs: tuple[tuple[str, str], ...] = ()
    native: NativeEvidence | None = None

    @property
    def source(self) -> str:
        """Identify the selected workspace by its scope and recorded inputs."""
        return digest(canonical([self.target.path, _SELECTION, dict(self.inputs)]))


@dc.dataclass(frozen=True, slots=True)
class AuditedFinding:
    """One finding with its source, decision and replay keys."""

    bound: BoundFinding
    published: PublishedPackage


@dc.dataclass(frozen=True, slots=True)
class TargetResult:
    """Retained evidence for one target.

    Attributes
    ----------
    evidence : TargetEvidence
        What the collectors obtained.
    objects : tuple[tuple[str, str], ...]
        Names and digests of the objects stored for this target.
    findings : tuple[AuditedFinding, ...]
        Decisions in native order.
    failures : tuple[str, ...]
        Problems found while retaining the evidence.
    """

    evidence: TargetEvidence
    objects: tuple[tuple[str, str], ...] = ()
    findings: tuple[AuditedFinding, ...] = ()
    failures: tuple[str, ...] = ()


@dc.dataclass(frozen=True, slots=True)
class AuditResult:
    """The whole audit at one evaluation instant."""

    repository: str
    policy: str
    evaluated_at: dt.datetime
    outcome: Outcome
    targets: tuple[TargetResult, ...]


def encode_coverage(evidence: TargetEvidence, evaluated_at: dt.datetime) -> bytes:
    """Record what was examined, for example 999 packages with no findings.

    Returns
    -------
    bytes
        Canonical JSON to retain as a coverage object.
    """
    target = evidence.target
    record: dict[str, object] = {
        "schema_version": 1,
        "target": {
            "id": target.identifier,
            "path": target.path,
            "profile": target.profile,
            "inputs": list(target.inputs),
        },
        "evaluated_at": evaluated_at.isoformat(),
        "capabilities": {item.key: item.state.value for item in evidence.observations},
        "inputs": dict(evidence.inputs),
        "selection": _SELECTION,
    }
    if evidence.native is not None:
        scan, receipt = evidence.native.scan, evidence.native.graph.receipt
        record |= {
            "findings": len(scan.findings),
            "packages": None if receipt is None else len(receipt.selection.packages),
            "feed": None if scan.feed is None else dc.asdict(scan.feed),
        }
    return canonical(record)


def encode_diagnostics(evidence: TargetEvidence) -> bytes:
    """Record every problem, for example an empty list for complete evidence.

    Returns
    -------
    bytes
        Canonical JSON to retain as a diagnostics object.
    """
    return canonical({
        "schema_version": 1,
        "target": evidence.target.identifier,
        "problems": list(evidence.problems),
    })


def _finding(item: AuditedFinding) -> dict[str, object]:
    """Summarize one decision with the keys that explain it.

    Returns
    -------
    dict[str, object]
        For example, an accepted finding with its occurrence and record.
    """
    native = item.bound.finding
    return {
        "advisory": native.advisory,
        "name": native.name,
        "version": native.version,
        "source": item.bound.source,
        "usage": item.bound.state.value,
        "pointer": native.pointer,
        "accepted": item.published.decision.is_accepted,
        "occurrence": item.published.occurrence_id,
        "record": item.published.record_digest,
    }


def _diagnostic(item: Diagnostic) -> dict[str, object]:
    """Summarize one reason for the status.

    Returns
    -------
    dict[str, object]
        For example, status 1, reason "unaccepted" and a capability key.
    """
    return {"status": int(item.status), "reason": item.reason, "key": item.key}


def encode_refusal(diagnostics: tuple[Diagnostic, ...]) -> bytes:
    """Report why an audit did not start, for example unsupported authority.

    Returns
    -------
    bytes
        Canonical JSON with the most urgent status and no targets.
    """
    return canonical({
        "schema_version": 1,
        "status": max(int(item.status) for item in diagnostics),
        "diagnostics": [_diagnostic(item) for item in diagnostics],
        "targets": [],
    })


def encode_result(result: AuditResult) -> bytes:
    """Report a finished audit, including any incomplete target.

    Returns
    -------
    bytes
        Canonical JSON whose status equals the command's exit status.
    """
    return canonical({
        "schema_version": 1,
        "status": int(result.outcome.status),
        "repository": result.repository,
        "policy": result.policy,
        "evaluated_at": result.evaluated_at.isoformat(),
        "diagnostics": [_diagnostic(item) for item in result.outcome.diagnostics],
        "targets": [
            {
                "id": item.evidence.target.identifier,
                "path": item.evidence.target.path,
                "profile": item.evidence.target.profile,
                "objects": dict(item.objects),
                "findings": [_finding(finding) for finding in item.findings],
            }
            for item in result.targets
        ],
    })
