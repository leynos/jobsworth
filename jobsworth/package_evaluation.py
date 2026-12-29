"""Evaluate supplied package facts without reading evidence or consulting a clock."""

import dataclasses
import datetime as dt
import re
import typing as typ

from jobsworth import lifecycle
from jobsworth import policy_composition as composition
from jobsworth.policy_scopes import ScopeContext

if typ.TYPE_CHECKING:
    from jobsworth import policy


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


def _evidence_gaps(facts: PackageOccurrence) -> tuple[str, ...]:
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
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", facts.report_digest or ""):
        gaps.append("invalid_report_digest")
    pointer = facts.pointer or ""
    if not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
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
        if value and value not in allowed
    )


def _temporal_reasons(grant: policy.Grant, instant: dt.datetime) -> tuple[str, ...]:
    """Apply the existing lifecycle to admitted timestamps.

    Returns
    -------
    tuple[str, ...]
        All temporal reasons, for example expired at the exclusive bound.
    """
    times = lifecycle.LifecycleTimes(
        grant.state,
        dt.datetime.fromisoformat(grant.created_at),
        dt.datetime.fromisoformat(grant.reviewed_at),
        dt.datetime.fromisoformat(grant.expires_at),
    )
    return lifecycle.evaluate_lifecycle(times, instant).reasons


def _compose(
    occurrence: PackageOccurrence, policy_input: PackagePolicy
) -> composition.CompositionResult:
    """Bind policy to this occurrence, never an externally chosen target.

    Returns
    -------
    CompositionResult
        All grants, for example including those scoped to another repository.
    """
    target = ScopeContext(
        occurrence.repository,
        occurrence.target_path,
        occurrence.profile,
        policy_input.local_repository,
    )
    context = composition.CompositionContext(
        target, policy_input.groups, policy_input.guardrails
    )
    return composition.compose_policy(policy_input.central, policy_input.local, context)


def evaluate_package(
    occurrence: PackageOccurrence, policy_input: PackagePolicy, now: dt.datetime
) -> PackageDecision:
    """Assess one occurrence at one instant without collapsing overlapping grants.

    For example, a withdrawn grant remains visible alongside a matching one.
    Unknown scope disables the affected grant and leaves a separate evidence gap.

    Returns
    -------
    PackageDecision
        Stable, ordered assessments and original evidence coordinates.

    Raises
    ------
    ValueError
        If the supplied instant lacks an offset.
    """
    if now.utcoffset() is None:
        msg = "evaluation requires an aware instant"
        raise ValueError(msg)
    instant = now.astimezone(dt.UTC)
    composed = _compose(occurrence, policy_input)
    gaps = _evidence_gaps(occurrence)
    assessments = tuple(
        GrantAssessment(
            entry,
            entry.reasons
            + _temporal_reasons(entry.grant, instant)
            + gaps
            + _mismatches(occurrence, entry.grant.match),
        )
        for entry in composed.entries
    )
    # A known mismatch decides scope but does not restore missing evidence.
    if any(
        reason.endswith(":unknown")
        for entry in composed.entries
        for reason in entry.scope.reasons
    ):
        gaps += ("scope_unknown",)
    return PackageDecision(
        occurrence, instant, assessments, gaps, composed.unmatched_withdrawals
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


def any_grant_matches(matches: tuple[GrantOutcome, ...]) -> bool:
    """Check independent matches without cancelling overlaps.

    Returns
    -------
    bool
        False for an empty policy, true for one match alongside a rejection.
    """
    return any(item.is_match for item in matches)


def evidence_complete(gaps: tuple[str, ...]) -> bool:
    """Evaluate the supplied facts separately from grant matching.

    Returns
    -------
    bool
        False for missing source identity even with no applicable grants.
    """
    return not gaps
