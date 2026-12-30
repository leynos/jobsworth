"""Pure additive composition of independently admitted policy ledgers.

For example, withdrawing one qualified grant preserves overlapping grants.
"""

import dataclasses
import datetime as dt
import typing as typ

import jobsworth.policy_scopes as scopes
import jobsworth.policy_values as values

if typ.TYPE_CHECKING:
    from jobsworth import policy

QUALIFIED_PARTS = 2


class CompositionError(ValueError):
    """An invalid combination of otherwise admitted policy records."""

    LOCAL_PERMISSION = "local permission must be a boolean"
    LIFETIME_TYPE = "lifetime limit must be an integer"
    LIFETIME_BOUNDS = "lifetime limit must be positive days"
    LEDGER_ORIGIN = "ledger origin mismatch"
    WITHDRAWAL_FORMAT = "invalid qualified withdrawal"
    DUPLICATE_GRANT = "duplicate qualified grant"


@dataclasses.dataclass(frozen=True, slots=True)
class Guardrails:
    """Explicit authority controls, for example ``Guardrails(False)``."""

    allow_local_exceptions: bool
    max_exception_days: int | None = None
    max_local_exception_days: int | None = None

    @classmethod
    def local_only(cls) -> Guardrails:
        """Permit local grants when the operator explicitly chooses local-only.

        Returns
        -------
        Guardrails
            No central lifetime limits or permission denial.
        """
        return cls(allow_local_exceptions=True)

    def __post_init__(self) -> None:
        """Reject malformed controls before composing policy.

        Raises
        ------
        CompositionError
            If permission or a lifetime limit has an invalid type or value.
        """
        if type(self.allow_local_exceptions) is not bool:
            raise CompositionError(CompositionError.LOCAL_PERMISSION)
        _validate_limit(self.max_exception_days)
        _validate_limit(self.max_local_exception_days)


def _validate_limit(limit: int | None) -> None:
    """Admit an optional exact lifetime ceiling, such as seven days.

    Raises
    ------
    CompositionError
        If a configured limit is malformed or nonpositive.
    """
    if limit is None:
        return
    if type(limit) is not int:
        raise CompositionError(CompositionError.LIFETIME_TYPE)
    if limit < 1:
        raise CompositionError(CompositionError.LIFETIME_BOUNDS)


@dataclasses.dataclass(frozen=True, slots=True)
class CompositionContext:
    """All scope and authority facts applied to one complete composition."""

    target: scopes.ScopeContext
    groups: tuple[tuple[str, tuple[str, ...]], ...]
    guardrails: Guardrails


@dataclasses.dataclass(frozen=True, slots=True)
class CompositionEntry:
    """An original grant and all independent composition decisions."""

    qualified_id: str
    is_local: bool
    grant: policy.Grant
    scope: scopes.ScopeResult
    reasons: tuple[str, ...]


@dataclasses.dataclass(frozen=True, slots=True)
class CompositionResult:
    """Sorted grants and visible withdrawal names with no central match."""

    entries: tuple[CompositionEntry, ...]
    unmatched_withdrawals: tuple[str, ...]


def _duration_exceeds(grant: policy.Grant, limit: int | None) -> bool:
    """Compare a validated grant interval with a configured lifetime ceiling.

    Grant admission guarantees both instants are offset-aware ISO 8601 values.

    Returns
    -------
    bool
        Whether expiry minus review exceeds the cap, without rounding.
    """
    if limit is None:
        return False
    reviewed = dt.datetime.fromisoformat(grant.reviewed_at)
    expires = dt.datetime.fromisoformat(grant.expires_at)
    # Ledger admission already enforces offset-aware ISO 8601 instants.
    duration = expires - reviewed
    return (duration.days, duration.seconds, duration.microseconds) > (limit, 0, 0)


def _qualified_id(namespace: str, grant: policy.Grant) -> str:
    """Qualify a grant, for example local namespace and FIX become local:FIX.

    Returns
    -------
    str
        Exact namespace-qualified grant identity.
    """
    return f"{namespace}:{grant.identifier}"


def _withdrawal_names(names: tuple[str, ...]) -> set[str]:
    """Validate exact qualified references and deduplicate them.

    Returns
    -------
    set[str]
        Admitted names without duplicates.

    Raises
    ------
    CompositionError
        If a name lacks exactly one namespace separator.
    """
    admitted = set()
    for name in names:
        parts = name.split(":")
        if len(parts) != QUALIFIED_PARTS:
            raise CompositionError(CompositionError.WITHDRAWAL_FORMAT)
        for part in parts:
            values.identifier(part, "/withdrawals")
        admitted.add(name)
    return admitted


def _add_ledger(
    indexed: dict[str, tuple[bool, policy.Grant]],
    withdrawals: set[str],
    ledger: policy.Ledger,
    *,
    is_local: bool,
) -> None:
    """Add one admitted ledger while enforcing its caller-assigned layer.

    Raises
    ------
    CompositionError
        If the assigned origin or any qualified identity conflicts.
    """
    if ledger.is_local != is_local:
        raise CompositionError(CompositionError.LEDGER_ORIGIN)
    withdrawals.update(_withdrawal_names(ledger.withdrawals))
    for grant in ledger.grants:
        qualified = _qualified_id(ledger.namespace, grant)
        if qualified in indexed:
            raise CompositionError(CompositionError.DUPLICATE_GRANT)
        indexed[qualified] = is_local, grant


def _collect(
    central: tuple[policy.Ledger, ...], local: tuple[policy.Ledger, ...]
) -> tuple[dict[str, tuple[bool, policy.Grant]], set[str]]:
    """Collect unique qualified grants and withdrawal names before evaluation.

    Returns
    -------
    tuple
        Complete grant inventory and deduplicated withdrawal names.
    """
    indexed: dict[str, tuple[bool, policy.Grant]] = {}
    withdrawals: set[str] = set()
    for ledger in central:
        _add_ledger(indexed, withdrawals, ledger, is_local=False)
    for ledger in local:
        _add_ledger(indexed, withdrawals, ledger, is_local=True)
    return indexed, withdrawals


def _entry_reasons(
    entry: CompositionEntry,
    withdrawals: set[str],
    guardrails: Guardrails,
) -> tuple[str, ...]:
    """Collect every independent reason one original grant is unavailable.

    Returns
    -------
    tuple[str, ...]
        Stable scope, withdrawal and guardrail reason codes.
    """
    reasons = []
    if entry.scope.status != "matched":
        reasons.append("scope_" + entry.scope.status)
    if entry.qualified_id in withdrawals and not entry.is_local:
        reasons.append("withdrawn")
    if entry.is_local and not guardrails.allow_local_exceptions:
        reasons.append("local_disabled")
    limit = (
        guardrails.max_local_exception_days
        if entry.is_local
        else guardrails.max_exception_days
    )
    if _duration_exceeds(entry.grant, limit):
        reasons.append("lifetime_exceeded")
    return tuple(reasons)


def compose_policy(
    central: tuple[policy.Ledger, ...],
    local: tuple[policy.Ledger, ...],
    context: CompositionContext,
) -> CompositionResult:
    """Compose exact policy identities, retaining every overlapping grant.

    Returns
    -------
    CompositionResult
        Sorted entries and unmatched named withdrawals.
    """
    indexed, withdrawals = _collect(central, local)
    central_ids = {key for key, (is_local, _) in indexed.items() if not is_local}
    entries = []
    for qualified, (is_local, grant) in sorted(indexed.items()):
        scope = scopes.match_scope(grant.scope, context.target, context.groups)
        entry = CompositionEntry(qualified, is_local, grant, scope, ())
        reasons = _entry_reasons(entry, withdrawals, context.guardrails)
        entries.append(dataclasses.replace(entry, reasons=reasons))
    return CompositionResult(tuple(entries), tuple(sorted(withdrawals - central_ids)))
