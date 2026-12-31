"""Give each native finding the package source recorded in its lock.

Trivy reports a name and version only. bind_findings supplies the source when
exactly one locked package has both, and otherwise leaves it unknown so that
no grant can match.
"""

import dataclasses as dc
import typing as typ

from jobsworth.cargo_binding import State
from jobsworth.cargo_lock import Evidence, bind_reference, inventory

if typ.TYPE_CHECKING:
    from jobsworth.cargo_binding import Reference
    from jobsworth.cargo_capture import CargoCapture
    from jobsworth.trivy_report import Finding


@dc.dataclass(frozen=True, slots=True)
class BoundFinding:
    """A native finding and what is known about its package.

    Attributes
    ----------
    finding : Finding
        The original finding and its position in the report.
    source : str or None
        Cargo source from the lock, or None if it is ambiguous, local or
        unsupported by a complete capture.
    state : State
        Whether the workspace selects the package, or the lock merely names it.
    """

    finding: Finding
    source: str | None
    state: State


def _only_row(rows: frozenset[Reference], finding: Finding) -> Reference | None:
    """Find the single locked package that a finding can describe.

    Returns
    -------
    Reference | None
        None when the package is absent or has two sources, for example.
    """
    key = (finding.name, finding.version)
    matches = [row for row in rows if (row.name, row.version) == key]
    return matches[0] if len(matches) == 1 else None


def bind_findings(
    findings: tuple[Finding, ...], lock: bytes, graph: CargoCapture
) -> tuple[BoundFinding, ...]:
    """Bind findings in order, for example keeping an ambiguous one unknown.

    Parameters
    ----------
    findings : tuple[Finding, ...]
        Findings from the scan of this lock.
    lock : bytes
        Original lock contents.
    graph : CargoCapture
        Capture of the workspace that owns the lock.

    Returns
    -------
    tuple[BoundFinding, ...]
        One result for each finding, so that none can disappear.
    """
    known = inventory(lock)
    rows = known.rows if known is not None else frozenset()
    evidence = Evidence(lock, graph.metadata or b"", graph.receipt)
    states: dict[Reference, State] = {}
    bound = []
    for finding in findings:
        row = _only_row(rows, finding)
        if row is None or graph.receipt is None:
            bound.append(BoundFinding(finding, None, State.UNKNOWN))
            continue
        if row not in states:
            binding = bind_reference(row, graph.receipt.selection, evidence)
            states[row] = binding.state
        state = states[row]
        source = None if state is State.UNKNOWN else row.source
        bound.append(BoundFinding(finding, source, state))
    return tuple(bound)
