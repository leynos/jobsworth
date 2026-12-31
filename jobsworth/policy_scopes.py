"""Match immutable policy scopes against exact, trusted target context.

The read-only Scope protocol accepts validated values from jobsworth.policy.

For example, ``match_scope(scope, context)`` reports scope eligibility.
"""

import dataclasses
import typing as typ


class Scope(typ.Protocol):
    """Read-only selector interface supplied by validated policy values.

    For example, a frozen policy Scope satisfies this protocol structurally.
    Wire decoding and structural admission belong to the caller.
    """

    @property
    def kind(self) -> str:
        """The admitted scope kind."""
        ...

    @property
    def repositories(self) -> tuple[str, ...]:
        """Exact repository alternatives."""
        ...

    @property
    def groups(self) -> tuple[str, ...]:
        """Central group alternatives."""
        ...

    @property
    def target_paths(self) -> tuple[str, ...]:
        """Exact target roots."""
        ...

    @property
    def profiles(self) -> tuple[str, ...]:
        """Exact profile alternatives."""
        ...


@dataclasses.dataclass(frozen=True, slots=True)
class ScopeContext:
    """Canonical identity facts supplied by the caller.

    For example, ``ScopeContext('github.com/a/b', '.', 'cargo-locked-v1')``
    describes one known target. Missing facts use None.
    """

    repository: str | None
    target_path: str | None
    profile: str | None
    local_repository: str | None = None


@dataclasses.dataclass(frozen=True, slots=True)
class ScopeResult:
    """Scope status and deterministic dimension diagnostics.

    For example, an empty reasons tuple accompanies a matched result.
    """

    status: str
    reasons: tuple[str, ...]


def _dimension(value: str | None, selectors: tuple[str, ...]) -> str:
    """Evaluate exact alternatives against one known value.

    Returns
    -------
    str
        Unknown for missing context, otherwise matched or unmatched.
    """
    if value is None:
        return "unknown"
    if not selectors or value in selectors:
        return "matched"
    return "unmatched"


def combine_statuses(statuses: tuple[str, ...]) -> str:
    """Combine dimension results using three-valued conjunction.

    For example, unmatched dominates unknown.

    Returns
    -------
    str
        Unmatched if any dimension fails, unknown if facts are missing,
        otherwise matched.
    """
    for priority in ("unmatched", "unknown"):
        if priority in statuses:
            return priority
    return "matched"


def _repository(
    scope: Scope, context: ScopeContext, groups: tuple[tuple[str, tuple[str, ...]], ...]
) -> str:
    """Evaluate repository authority and group membership.

    Returns
    -------
    str
        The exact repository dimension result.
    """
    if context.repository is None:
        return "unknown"
    if scope.kind == "global":
        return "matched"
    if scope.kind == "repository":
        return _dimension(context.repository, scope.repositories)
    if scope.kind == "local":
        return (
            _dimension(context.repository, (context.local_repository,))
            if context.local_repository is not None
            else "unknown"
        )
    return _group_repository(scope, context.repository, groups)


def _group_repository(
    scope: Scope, repository: str, groups: tuple[tuple[str, tuple[str, ...]], ...]
) -> str:
    """Evaluate OR membership in centrally defined groups.

    Returns
    -------
    str
        Matched for any known member, otherwise unknown or unmatched.
    """
    memberships = dict(groups)
    known = tuple(
        member for name in scope.groups for member in memberships.get(name, ())
    )
    if repository in known:
        return "matched"
    if any(name not in memberships for name in scope.groups):
        return "unknown"
    return "unmatched"


def match_scope(
    scope: Scope,
    context: ScopeContext,
    groups: tuple[tuple[str, tuple[str, ...]], ...] = (),
) -> ScopeResult:
    """Evaluate scope dimensions without granting occurrence acceptance.

    Inputs are structurally validated immutable values. Group definitions are
    coherent central authority facts. For example, a global scope still needs
    complete repository, target and profile context.

    Returns
    -------
    ScopeResult
        Scope conjunction and every failed dimension in fixed order.
    """
    dimensions = (
        ("repository", _repository(scope, context, groups)),
        ("target", _dimension(context.target_path, scope.target_paths)),
        ("profile", _dimension(context.profile, scope.profiles)),
    )
    return ScopeResult(
        combine_statuses(tuple(status for _, status in dimensions)),
        tuple(
            name + ":" + status for name, status in dimensions if status != "matched"
        ),
    )
