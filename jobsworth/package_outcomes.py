"""Map evaluated package evidence to independent coverage diagnostics."""

from jobsworth import outcomes
from jobsworth.package_evaluation import PackageDecision

type PackageRow = tuple[str, PackageDecision]


def _package_reasons(
    rows: tuple[PackageRow, ...], observed: set[str]
) -> list[outcomes.Diagnostic]:
    """Collect every cause without disclosing raw report content.

    Returns
    -------
    list[outcomes.Diagnostic]
        For example, an unaccepted package without a source contributes
        both a blocking diagnostic and an incomplete one.
    """
    reasons: list[outcomes.Diagnostic] = []
    coordinates: set[tuple[str, str | None, str | None]] = set()
    if len({decision.evaluated_at for _, decision in rows}) > 1:
        reasons.append(outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "mixed_instants"))
    for key, decision in rows:
        if key not in observed:
            reasons.append(
                outcomes.Diagnostic(
                    outcomes.Exit.INCOMPLETE, "unobserved_capability", key
                )
            )
        facts = decision.occurrence
        coordinate = (key, facts.report_digest, facts.pointer)
        if coordinate in coordinates:
            reasons.append(
                outcomes.Diagnostic(
                    outcomes.Exit.INCOMPLETE, "duplicate_coordinate", key
                )
            )
        coordinates.add(coordinate)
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
