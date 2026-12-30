"""Combine evaluated package occurrences and withheld evidence into diagnostics.

The inventory_outcomes caller supplies keyed requirements and facts.
package_admission validates report coordinates. package_evaluation applies
the selected policy to eligible rows. outcomes.summarize combines coverage
and decision diagnostics into one exit status. Withheld rows retain their
evidence gaps without a fabricated rejection.

Keep raw reports, pointers and package facts private. Diagnostic keys and
reasons must be safe to disclose before the caller publishes any summary.
"""

import dataclasses as dc
import typing as typ

from jobsworth import outcomes, package_admission, selected_policy
from jobsworth import package_evaluation as evaluation
from jobsworth.authority import AuthorityError
from jobsworth.composition_core import CompositionError
from jobsworth.policy_scopes import ScopeContext

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.authority_modes import AuthoritySelection, PendingPublication


type PackageRow = tuple[str, evaluation.PackageDecision]


type EvidenceRow = tuple[str, evaluation.PackageOccurrence]


def _coordinate_reasons(
    evidence: tuple[EvidenceRow, ...],
    observed: set[str],
    prior: tuple[EvidenceRow, ...] = (),
) -> list[outcomes.Diagnostic]:
    """Check coordinates independently of whether evaluation was possible.

    Returns
    -------
    list[outcomes.Diagnostic]
        For example, two rows at one pointer produce a duplicate diagnostic.
    """
    reasons: list[outcomes.Diagnostic] = []
    coordinates = {(key, facts.report_digest, facts.pointer) for key, facts in prior}
    for key, facts in evidence:
        if key not in observed:
            reasons.append(
                outcomes.Diagnostic(
                    outcomes.Exit.INCOMPLETE, "unobserved_capability", key
                )
            )
        coordinate = (key, facts.report_digest, facts.pointer)
        if coordinate in coordinates:
            reasons.append(
                outcomes.Diagnostic(
                    outcomes.Exit.INCOMPLETE, "duplicate_coordinate", key
                )
            )
        coordinates.add(coordinate)
    return reasons


def _package_reasons(
    rows: tuple[PackageRow, ...],
    observed: set[str],
) -> list[outcomes.Diagnostic]:
    """Collect every cause without disclosing raw report content.

    Returns
    -------
    list[outcomes.Diagnostic]
        For example, an unaccepted package without a source contributes
        both a blocking diagnostic and an incomplete one.
    """
    reasons: list[outcomes.Diagnostic] = []
    if len({decision.evaluated_at for _, decision in rows}) > 1:
        reasons.append(outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "mixed_instants"))
    evidence = tuple((key, decision.occurrence) for key, decision in rows)
    reasons.extend(_coordinate_reasons(evidence, observed))
    for key, decision in rows:
        if not decision.is_accepted:
            reasons.append(
                outcomes.Diagnostic(outcomes.Exit.BLOCKING, "unaccepted", key)
            )
        reasons.extend(
            outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, gap, key)
            for gap in decision.evidence_gaps
        )
    return reasons


def summarize_packages(
    required: tuple[str, ...],
    observations: tuple[outcomes.Observation, ...],
    decisions: tuple[PackageRow, ...],
    diagnostics: tuple[outcomes.Diagnostic, ...] = (),
) -> outcomes.Outcome:
    """Combine zero or more decisions per observed capability.

    The caller retains the original decisions and binds all occurrences to
    their capability. A complete observation may genuinely have no rows.

    Returns
    -------
    Outcome
        For example, summarize_packages(("live",), (), ()) is incomplete.
    """
    reasons = _package_reasons(decisions, {item.key for item in observations})
    return outcomes.summarize(required, observations, (*diagnostics, *reasons))


@dc.dataclass(frozen=True, slots=True)
class PackageBatch:
    """One trusted inventory and its keyed occurrences, including clean reports."""

    required: tuple[str, ...]
    observations: tuple[outcomes.Observation, ...]
    rows: tuple[EvidenceRow, ...]
    diagnostics: tuple[outcomes.Diagnostic, ...] = ()


@dc.dataclass(frozen=True, slots=True)
class BatchResult:
    """Keep the supplied evidence even when no package decisions were possible."""

    batch: PackageBatch
    decisions: tuple[PackageRow, ...]
    outcome: outcomes.Outcome


def withheld_reasons(
    batch: PackageBatch, prior: tuple[EvidenceRow, ...] = ()
) -> list[outcomes.Diagnostic]:
    """Collect gaps without treating unbound evidence as a decision.

    Returns
    -------
    list[outcomes.Diagnostic]
        Includes duplicates against earlier rows, e.g. a reused pointer.
    """
    observed = {item.key for item in batch.observations}
    reasons = _coordinate_reasons(batch.rows, observed, prior)
    for key, facts in batch.rows:
        validity = package_admission.coordinates(facts.report_digest, facts.pointer)
        reasons.extend(
            outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, gap, key)
            for gap in evaluation.evidence_gaps(facts, validity)
        )
    return reasons


def _withhold(batch: PackageBatch, cause: outcomes.Diagnostic) -> BatchResult:
    """Preserve independent evidence problems when policy is unavailable.

    Returns
    -------
    BatchResult
        For example, an outage and a missing source coexist without a finding.
    """
    reasons = withheld_reasons(batch)
    result = outcomes.summarize(
        batch.required, batch.observations, (*batch.diagnostics, cause, *reasons)
    )
    return BatchResult(batch, (), result)


def _empty_result(
    batch: PackageBatch,
    selection: AuthoritySelection | PendingPublication,
    local: evaluation.LocalPolicy,
) -> BatchResult:
    """Check policy without authorizing from an invented target.

    Returns
    -------
    BatchResult
        For example, a clean report with pending policy stays incomplete.
    """
    scope = ScopeContext(None, None, None, local.repository)
    selected = selected_policy.compose_selection(selection, local.ledgers, scope)
    if selected.diagnostic is not None:
        return _withhold(
            batch, outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, selected.diagnostic)
        )
    summary = outcomes.summarize(batch.required, batch.observations, batch.diagnostics)
    return BatchResult(batch, (), summary)


def evaluate_batch(
    batch: PackageBatch,
    selection: AuthoritySelection | PendingPublication,
    local: evaluation.LocalPolicy,
    now: dt.datetime,
) -> BatchResult:
    """Evaluate every occurrence with one selection and instant.

    Returns
    -------
    BatchResult
        For example, failed live policy makes even a clean batch incomplete.

    Notes
    -----
    An offset-free time raises ValueError.
    """
    instant = evaluation.utc_instant(now)
    decisions: list[PackageRow] = []
    try:
        if not batch.rows:
            return _empty_result(batch, selection, local)
        for key, facts in batch.rows:
            result = evaluation.evaluate_selected_package(
                facts, selection, local, instant
            )
            if result.decision is None:
                return _withhold(
                    batch,
                    outcomes.Diagnostic(
                        outcomes.Exit.INCOMPLETE,
                        result.policy.diagnostic or "invalid-selection",
                    ),
                )
            decisions.append((key, result.decision))
    except CompositionError, AuthorityError:
        return _withhold(
            batch, outcomes.Diagnostic(outcomes.Exit.INVALID, "invalid_policy")
        )
    rows = tuple(decisions)
    summary = summarize_packages(
        batch.required, batch.observations, rows, batch.diagnostics
    )
    return BatchResult(batch, rows, summary)
