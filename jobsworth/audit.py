"""Coordinate one local audit from native evidence to a retained decision.

run_audit collects evidence for every configured target, reads the clock once,
then evaluates and stores each finding. Its status is clear only if every
required capability was completely examined and every finding was accepted.
"""

import dataclasses as dc
import datetime as dt
import itertools
import typing as typ

from jobsworth import audit_records as records
from jobsworth.audit_evaluation import Evaluation
from jobsworth.audit_policy import CARGO_PROFILE, cargo_inputs
from jobsworth.cargo_capture import CargoTool, capture_workspace
from jobsworth.explanation_json import digest
from jobsworth.outcomes import Coverage, Diagnostic, Exit, Observation
from jobsworth.package_outcomes import summarize_packages
from jobsworth.source_files import file_digest, is_current, member_state, read_member
from jobsworth.trivy_collection import TRIVY, Scanner, ScannerPin, collect_lock

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path

    from jobsworth.audit_policy import AuditPolicy
    from jobsworth.outcomes import Outcome
    from jobsworth.package_evaluation import PackageDecision
    from jobsworth.policy import Target
    from jobsworth.report_store import ReportStore

_CAPABILITY = "dependency-vulnerabilities"
_LOCK_LIMIT = 8 * 1024 * 1024
_MANIFEST_LIMIT = 1024 * 1024
_PROGRAM_LIMIT = 1024**3


def utc_now() -> dt.datetime:
    """Read the host clock.

    Returns
    -------
    dt.datetime
        The current instant in UTC.
    """
    return dt.datetime.now(dt.UTC)


@dc.dataclass(frozen=True, slots=True)
class AuditTools:
    """Operator-supplied tools and the clock.

    Attributes
    ----------
    scanner : Scanner
        Trivy and its database.
    cargo : CargoTool
        Cargo and its package cache.
    pin : ScannerPin
        Accepted scanner build. Only tests should replace the default.
    clock : Callable[[], datetime]
        Source of the evaluation instant, read once after every scan.
    """

    scanner: Scanner
    cargo: CargoTool
    pin: ScannerPin = TRIVY
    clock: cabc.Callable[[], dt.datetime] = utc_now


def _key(target: Target, capability: str) -> str:
    """Name one required observation, for example "root/licences".

    Returns
    -------
    str
        The target's identifier and the capability.
    """
    return f"{target.identifier}/{capability}"


def _observe(
    target: Target, problems: tuple[str, ...], *, has_report: bool
) -> tuple[Observation, ...]:
    """Give every required capability a state, so that none can be forgotten.

    Returns
    -------
    tuple[Observation, ...]
        For example, a failed state for a capability that no tool supports.
    """
    if not problems:
        state = Coverage.COMPLETE
    else:
        state = Coverage.PARTIAL if has_report else Coverage.FAILED
    return tuple(
        Observation(
            _key(target, name), state if name == _CAPABILITY else Coverage.FAILED
        )
        for name in target.required_capabilities
    )


def _unsupported(target: Target) -> tuple[str, ...]:
    """Name configured work that this version cannot perform.

    Returns
    -------
    tuple[str, ...]
        Problems, for example "unexecuted-input" for an extra file.
    """
    if target.profile != CARGO_PROFILE:
        return ("unsupported-profile",)
    problems = []
    if {*target.required_capabilities} != {_CAPABILITY}:
        problems.append("unsupported-capability")
    if {*target.inputs} != {*cargo_inputs(target)}:
        problems.append("unexecuted-input")
    return tuple(problems)


def _tool_digest(cargo: CargoTool) -> tuple[tuple[str, str], ...]:
    """Identify Cargo, whose absence the capture reports separately.

    Returns
    -------
    tuple[tuple[str, str], ...]
        One named digest, or nothing if the program cannot be read.
    """
    try:
        return (("tool:cargo", file_digest(cargo.program, _PROGRAM_LIMIT)),)
    except OSError:
        return ()


def _examine(target: Target, source: Path, tools: AuditTools) -> records.TargetEvidence:
    """Scan and capture one Cargo target, whatever problems either one has.

    Returns
    -------
    TargetEvidence
        Partial evidence with its problems, or complete evidence with none.

    Notes
    -----
    OSError propagates if the manifest or lock cannot be read before the scan.
    A later change is only a problem, so the evidence is still kept.
    """
    manifest_name, lock_name = cargo_inputs(target)
    before = member_state(source, manifest_name)
    manifest = read_member(source, manifest_name, _MANIFEST_LIMIT)
    lock = read_member(source, lock_name, _LOCK_LIMIT)
    scan = collect_lock(lock, source, tools.scanner, tools.pin)
    graph = capture_workspace(source / target.path, lock, tools.cargo, source)
    problems = [*_unsupported(target), *scan.problems, *graph.problems]
    if not is_current(source, manifest_name, manifest, before):
        problems.append("source-changed")
    inputs = [
        (manifest_name, digest(manifest)),
        (lock_name, digest(lock)),
        *_tool_digest(tools.cargo),
    ]
    if graph.metadata is not None:
        inputs.append(("cargo-metadata", digest(graph.metadata)))
    if scan.feed is not None:
        inputs += [
            ("tool:trivy", tools.pin.digest),
            ("feed:trivy.db", scan.feed.database),
            ("feed:metadata.json", scan.feed.metadata),
        ]
    # One fault can be noticed by both collectors.
    unique = tuple(dict.fromkeys(problems))
    return records.TargetEvidence(
        target,
        unique,
        _observe(target, unique, has_report=scan.report is not None),
        tuple(inputs),
        records.NativeEvidence(lock, tools.pin.version, scan, graph),
    )


def _collect(target: Target, source: Path, tools: AuditTools) -> records.TargetEvidence:
    """Collect a target's evidence, treating unsupported work as a failure.

    Returns
    -------
    TargetEvidence
        Failed coverage, for example, if the source has no readable lock.
    """
    problems = _unsupported(target)
    if target.profile == CARGO_PROFILE and _CAPABILITY in target.required_capabilities:
        try:
            return _examine(target, source, tools)
        except OSError:
            problems = (*problems, "source-unreadable")
    observations = _observe(target, problems, has_report=False)
    return records.TargetEvidence(target, problems, observations)


def _diagnostics(result: records.TargetResult) -> tuple[Diagnostic, ...]:
    """Turn each problem into a reason for an incomplete status.

    Returns
    -------
    tuple[Diagnostic, ...]
        Reasons in the spelling that policy and outcome diagnostics use.
    """
    problems = (*result.evidence.problems, *result.failures)
    return tuple(
        Diagnostic(
            Exit.INCOMPLETE, name.replace("-", "_"), result.evidence.target.identifier
        )
        for name in problems
    )


def _required(target: Target) -> tuple[str, ...]:
    """Name every capability that policy requires for a target.

    Returns
    -------
    tuple[str, ...]
        Keys, for example "root/dependency-vulnerabilities".
    """
    return tuple(_key(target, name) for name in target.required_capabilities)


def _decisions(
    result: records.TargetResult,
) -> tuple[tuple[str, PackageDecision], ...]:
    """Attach each decision to the capability that found it.

    Returns
    -------
    tuple[tuple[str, PackageDecision], ...]
        Keys, for example "root/dependency-vulnerabilities", with decisions.
    """
    key = _key(result.evidence.target, _CAPABILITY)
    return tuple((key, item.published.decision) for item in result.findings)


def _summarize(results: tuple[records.TargetResult, ...]) -> Outcome:
    """Choose one status for every capability, decision and problem.

    Returns
    -------
    Outcome
        Clear, for example, only if coverage is complete and each finding is
        accepted.
    """
    combine = itertools.chain.from_iterable
    evidence = [result.evidence for result in results]
    return summarize_packages(
        tuple(combine(_required(item.target) for item in evidence)),
        tuple(combine(item.observations for item in evidence)),
        tuple(combine(map(_decisions, results))),
        tuple(combine(map(_diagnostics, results))),
    )


def run_audit(
    policy: AuditPolicy, source: Path, store: ReportStore, tools: AuditTools
) -> records.AuditResult:
    """Audit every target, for example returning an incomplete result.

    Parameters
    ----------
    policy : AuditPolicy
        Admitted local policy.
    source : Path
        Audited tree. It is only read.
    store : ReportStore
        Private evidence storage outside the audited tree.
    tools : AuditTools
        Scanner, Cargo and clock.

    Returns
    -------
    AuditResult
        The status with every reason, decision and stored object.
    """
    collected = [
        _collect(target, source, tools) for target in policy.configuration.targets
    ]
    # A scan can outlast a grant, so expiry is judged when the scans are over.
    evaluation = Evaluation(policy, store, tools.clock())
    results = tuple(evaluation.publish(evidence) for evidence in collected)
    return records.AuditResult(
        policy.configuration.repository,
        policy.digest,
        evaluation.evaluated_at,
        _summarize(results),
        results,
    )
