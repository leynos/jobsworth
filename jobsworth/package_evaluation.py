"""Decide whether composed grants accept a supplied package occurrence.

Policy composition and scope matching identify applicable entries. Lifecycle
evaluation checks each entry at the same instant. The result retains every
rejection reason and separate evidence gaps for downstream explanations.
"""

import dataclasses
import datetime as dt
import typing as typ

from jobsworth import lifecycle, package_admission, selected_policy
from jobsworth import policy_composition as composition
from jobsworth.policy_scopes import ScopeContext

if typ.TYPE_CHECKING:
    from jobsworth import policy
    from jobsworth.authority_modes import AuthoritySelection, PendingPublication


@dataclasses.dataclass(frozen=True, slots=True)
class PackageOccurrence:
    """One normalized occurrence, for example a package at pointer /records/0.

    Missing identity or report facts use None. The caller verifies the report
    bytes and resolves the pointer before supplying normalized identities.
    """

    repository: str | None
    target_path: str | None
    profile: str | None
    advisory: str | None
    ecosystem: str | None
    name: str | None
    version: str | None
    source: str | None
    report_digest: str | None
    pointer: str | None


@dataclasses.dataclass(frozen=True, slots=True)
class PackagePolicy:
    """Admitted policy and independent authority facts for one evaluation.

    For example, an empty central tuple can represent explicit local-only mode.
    """

    central: tuple[policy.Ledger, ...]
    local: tuple[policy.Ledger, ...]
    local_repository: str | None
    groups: tuple[tuple[str, tuple[str, ...]], ...]
    guardrails: composition.Guardrails


@dataclasses.dataclass(frozen=True, slots=True)
class GrantAssessment:
    """One original grant and all barriers, for example expiry and withdrawal."""

    entry: composition.CompositionEntry
    reasons: tuple[str, ...]

    @property
    def outcome(self) -> GrantOutcome:
        """Expose the facts needed for replay, including scope exclusion."""
        return GrantOutcome(
            scope_matched=self.entry.scope.status == "matched", reasons=self.reasons
        )

    @property
    def is_match(self) -> bool:
        """True for an eligible exact grant, including a version alternative."""
        return self.outcome.is_match


@dataclasses.dataclass(frozen=True, slots=True)
class PackageDecision:
    """An occurrence-level trace, including rejected grants even on acceptance."""

    occurrence: PackageOccurrence
    evaluated_at: dt.datetime
    assessments: tuple[GrantAssessment, ...]
    evidence_gaps: tuple[str, ...]
    unmatched_withdrawals: tuple[str, ...]

    @property
    def is_accepted(self) -> bool:
        """Preserve any independent match, for example after a named withdrawal."""
        return any_grant_matches(tuple(item.outcome for item in self.assessments))

    @property
    def is_complete(self) -> bool:
        """Check supplied facts only, for example detect a missing resolved source."""
        return evidence_complete(self.evidence_gaps)


def _evidence_gaps(
    facts: PackageOccurrence, validity: package_admission.CoordinateValidity
) -> tuple[str, ...]:
    """Describe missing facts, even if no grant exists.

    Returns
    -------
    tuple[str, ...]
        Stable codes such as missing_source.
    """
    identities = {
        "repository": facts.repository,
        "target_path": facts.target_path,
        "profile": facts.profile,
        "advisory": facts.advisory,
        "ecosystem": facts.ecosystem,
        "name": facts.name,
        "version": facts.version,
        "source": facts.source,
    }
    gaps = [
        "missing_" + key
        for key, value in identities.items()
        if not (value or "").strip()
    ]
    if not validity.has_digest:
        gaps.append("invalid_report_digest")
    if not validity.has_pointer:
        gaps.append("invalid_pointer")
    return tuple(gaps)


def _mismatches(facts: PackageOccurrence, match: policy.Match) -> tuple[str, ...]:
    """Compare every known selector without inferring any missing values.

    Returns
    -------
    tuple[str, ...]
        Ordered failures, for example source_mismatch and version_mismatch.
    """
    if match.subject_type != "package":
        return ("subject_mismatch",)
    checks = (
        ("advisory", facts.advisory, (match.identifier,)),
        ("ecosystem", facts.ecosystem, (match.ecosystem,)),
        ("name", facts.name, (match.name,)),
        ("source", facts.source, (match.source,)),
        ("version", facts.version, match.versions),
    )
    return tuple(
        key + "_mismatch"
        for key, value, allowed in checks
        if value and value.strip() and value not in allowed
    )


def _scope_fact(value: str | None) -> str | None:
    """Map absent evidence to unknown without changing any known identity.

    Returns
    -------
    str | None
        For example, a tab becomes None while " cargo" keeps its space.
    """
    return value if value and value.strip() else None


def _target(
    occurrence: PackageOccurrence, local_repository: str | None
) -> ScopeContext:
    """Derive target facts for each call, including an unknown repository.

    Returns
    -------
    ScopeContext
        The occurrence's own scope and the trusted local repository.
    """
    return ScopeContext(
        _scope_fact(occurrence.repository),
        _scope_fact(occurrence.target_path),
        _scope_fact(occurrence.profile),
        local_repository,
    )


def _compose(
    occurrence: PackageOccurrence, policy_input: PackagePolicy
) -> composition.CompositionResult:
    """Bind policy to this occurrence, never an externally chosen target.

    Returns
    -------
    CompositionResult
        All grants, for example including those scoped to another repository.
    """
    target = _target(occurrence, policy_input.local_repository)
    context = composition.CompositionContext(
        target, policy_input.groups, policy_input.guardrails
    )
    return composition.compose_policy(policy_input.central, policy_input.local, context)


@dataclasses.dataclass(frozen=True, slots=True, init=False)
class _PackageAdmission:
    """Bind derived facts to their original inputs before the domain decision.

    For example, a caller cannot substitute valid coordinates for a malformed
    pointer or attach a different grant's expiry to an entry.
    """

    occurrence: PackageOccurrence
    validity: package_admission.CoordinateValidity
    entries: tuple[tuple[composition.CompositionEntry, lifecycle.LifecycleTimes], ...]
    unmatched_withdrawals: tuple[str, ...]

    def __init__(
        self, facts: PackageOccurrence, composed: composition.CompositionResult
    ) -> None:
        """Translate exactly once, including when there are no grants."""
        object.__setattr__(self, "occurrence", facts)
        validity = package_admission.coordinates(facts.report_digest, facts.pointer)
        entries = tuple(
            (entry, package_admission.grant_times(entry.grant))
            for entry in composed.entries
        )
        object.__setattr__(self, "validity", validity)
        object.__setattr__(self, "entries", entries)
        object.__setattr__(
            self, "unmatched_withdrawals", composed.unmatched_withdrawals
        )


def evaluate_package(
    occurrence: PackageOccurrence, policy_input: PackagePolicy, now: dt.datetime
) -> PackageDecision:
    """Admit one occurrence and its grants before evaluating the typed evidence.

    For example, a withdrawn grant remains visible alongside a matching one.
    Unknown scope disables the affected grant and leaves a separate evidence gap.

    Returns
    -------
    PackageDecision
        Stable, ordered assessments and original evidence coordinates.

    Notes
    -----
    A supplied instant without an offset raises ValueError.
    """
    instant = _utc_instant(now)
    return _decide(
        _PackageAdmission(occurrence, _compose(occurrence, policy_input)), instant
    )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class GrantOutcome:
    """Immutable eligibility facts for a current or historical assessment."""

    scope_matched: bool
    reasons: tuple[str, ...]

    @property
    def is_match(self) -> bool:
        """Exclude an unmatched target even in the absence of other reasons."""
        return self.scope_matched and not self.reasons


def _utc_instant(now: dt.datetime) -> dt.datetime:
    """Require an explicit offset, for example +01:00.

    Returns
    -------
    datetime
        The same instant in UTC.

    Raises
    ------
    ValueError
        If no offset is available.
    """
    if now.utcoffset() is None:
        msg = "evaluation requires an aware instant"
        raise ValueError(msg)
    return now.astimezone(dt.UTC)


def _decide(admitted: _PackageAdmission, instant: dt.datetime) -> PackageDecision:
    """Evaluate bound evidence at a single UTC instant.

    Returns
    -------
    PackageDecision
        Every assessment, including withdrawn and overlapping grants.
    """
    occurrence = admitted.occurrence
    gaps = _evidence_gaps(occurrence, admitted.validity)
    assessments = tuple(
        GrantAssessment(
            entry,
            entry.reasons
            + lifecycle.evaluate_lifecycle(times, instant).reasons
            + gaps
            + _mismatches(occurrence, entry.grant.match),
        )
        for entry, times in admitted.entries
    )
    # A known mismatch decides scope but does not restore missing evidence.
    if any(
        reason.endswith(":unknown")
        for entry, _ in admitted.entries
        for reason in entry.scope.reasons
    ):
        gaps += ("scope_unknown",)
    return PackageDecision(
        occurrence, instant, assessments, gaps, admitted.unmatched_withdrawals
    )


@dataclasses.dataclass(frozen=True, slots=True)
class LocalPolicy:
    """Bind admitted local ledgers to their trusted repository identity."""

    ledgers: tuple[policy.Ledger, ...]
    repository: str | None


@dataclasses.dataclass(frozen=True, slots=True)
class SelectedPackageDecision:
    """Record provenance even when authority acquisition prevents a decision."""

    occurrence: PackageOccurrence
    evaluated_at: dt.datetime
    policy: selected_policy.SelectedPolicy
    decision: PackageDecision | None


def any_grant_matches(matches: tuple[GrantOutcome, ...]) -> bool:
    """Check independent matches without cancelling overlaps.

    Returns
    -------
    bool
        False for an empty policy, true for one match alongside a rejection.
    """
    return any(item.is_match for item in matches)


def evaluate_selected_package(
    occurrence: PackageOccurrence,
    selection: AuthoritySelection | PendingPublication,
    local: LocalPolicy,
    now: dt.datetime,
) -> SelectedPackageDecision:
    """Evaluate one occurrence under its own scope and one verified selection.

    For example, a failed live lookup retains its diagnostic without evaluating
    local grants. An explicitly empty policy still yields a package decision.

    Parameters
    ----------
    occurrence : PackageOccurrence
        Normalized facts from the caller's verified report.
    selection : AuthoritySelection | PendingPublication
        Result from the trusted acquisition path.
    local : LocalPolicy
        Admitted local ledgers and their trusted repository, if known.
    now : datetime
        A single aware instant after evidence collection.

    Returns
    -------
    SelectedPackageDecision
        The original occurrence, UTC instant, policy trace and optional decision.

    Notes
    -----
    An offset-free instant raises ValueError. Composition and admission errors
    propagate separately from incomplete acquisition.
    """
    instant = _utc_instant(now)
    target = _target(occurrence, local.repository)
    selected = selected_policy.compose_selection(selection, local.ledgers, target)
    decision = None
    if selected.composition is not None:
        admitted = _PackageAdmission(occurrence, selected.composition)
        decision = _decide(admitted, instant)
    return SelectedPackageDecision(occurrence, instant, selected, decision)


def evidence_complete(gaps: tuple[str, ...]) -> bool:
    """Evaluate the supplied facts separately from grant matching.

    Returns
    -------
    bool
        False for missing source identity even with no applicable grants.
    """
    return not gaps
