"""Examples and mutation controls for exact additive policy composition.

These tests exercise existing immutable policy records through the pure
composition service. No scanner, authority lookup or current clock is used.
"""

import dataclasses
import typing as typ

import pytest

from jobsworth import policy
from jobsworth import policy_scopes as scopes
from jobsworth.policy_composition import CompositionContext, Guardrails, compose_policy

CONTEXT = scopes.ScopeContext(
    "github.com/example/project", ".", "cargo-v1", "github.com/example/project"
)
GRANT = policy.Grant(
    "FIX",
    "active",
    "vulnerability",
    "team",
    "reviewer",
    "https://example.invalid/1",
    "Synthetic witness",
    "Remove on fix",
    "2026-01-01T00:00:00Z",
    "2026-01-01T00:00:00Z",
    "2026-01-08T00:00:00Z",
    policy.Scope("global"),
    policy.Match(
        "package",
        "EXAMPLE-001",
        "cargo",
        "example",
        "registry+https://example.invalid",
        ("1.0.0",),
    ),
    "/exceptions/0",
)


def _composition_context(
    *,
    target: scopes.ScopeContext = CONTEXT,
    allow_local_exceptions: bool = True,
    max_exception_days: int | None = None,
    max_local_exception_days: int | None = None,
) -> CompositionContext:
    """Build explicit composition facts for one test scenario.

    Returns
    -------
    CompositionContext
        The requested target and guardrail facts.
    """
    return CompositionContext(
        target,
        (),
        Guardrails(
            allow_local_exceptions=allow_local_exceptions,
            max_exception_days=max_exception_days,
            max_local_exception_days=max_local_exception_days,
        ),
    )


def test_withdrawal_preserves_overlapping_grants_and_payloads() -> None:
    """Withdrawing one exact qualified identity preserves every other record."""
    first = policy.Ledger(
        namespace="central",
        is_local=False,
        grants=(GRANT, dataclasses.replace(GRANT, identifier="OTHER")),
        withdrawals=(),
    )
    second = policy.Ledger(
        namespace="local",
        is_local=True,
        grants=(
            dataclasses.replace(
                GRANT, scope=policy.Scope("local", (".",), ("cargo-v1",))
            ),
        ),
        withdrawals=("central:FIX", "missing:FIX", "central:FIX"),
    )
    result = compose_policy((first,), (second,), _composition_context())
    assert tuple(entry.qualified_id for entry in result.entries) == (
        "central:FIX",
        "central:OTHER",
        "local:FIX",
    ), "Every qualified grant remains visible"
    assert tuple(entry.reasons for entry in result.entries) == (
        ("withdrawn",),
        (),
        (),
    ), "Withdrawal names exactly one grant"
    assert result.entries[0].grant is GRANT, "Original selectors and ownership survive"
    assert result.unmatched_withdrawals == ("missing:FIX",), (
        "Unknown references remain visible"
    )


@pytest.mark.parametrize("permission", [False, True])
def test_local_permission_and_central_deletion(*, permission: bool) -> None:
    """Deleting central policy cannot prohibit an independent local grant."""
    local = policy.Ledger(
        namespace="local",
        is_local=True,
        grants=(
            dataclasses.replace(
                GRANT, scope=policy.Scope("local", (".",), ("cargo-v1",))
            ),
        ),
        withdrawals=(),
    )
    result = compose_policy(
        (),
        (local,),
        _composition_context(allow_local_exceptions=permission),
    )
    assert result.entries[0].is_available == permission, (
        "Explicit permission controls only local availability"
    )


@pytest.mark.parametrize("origin", [False, True])
@pytest.mark.parametrize(
    ("expiry", "expected"),
    [
        ("2026-01-08T00:00:00Z", ()),
        ("2026-01-08T01:00:00+01:00", ()),
        ("2026-01-08T01:00:00.000001+01:00", ("lifetime_exceeded",)),
        ("2026-01-08T00:00:00.000001Z", ("lifetime_exceeded",)),
    ],
)
def test_explicit_lifetime_cap_is_exact(
    *, origin: bool, expiry: str, expected: tuple[str, ...]
) -> None:
    """A configured cap admits equality and rejects one microsecond beyond."""
    grant = dataclasses.replace(
        GRANT,
        expires_at=expiry,
        scope=policy.Scope("local", (".",), ("cargo-v1",)) if origin else GRANT.scope,
    )
    ledger = policy.Ledger("example", is_local=origin, grants=(grant,), withdrawals=())
    result = compose_policy(
        () if origin else (ledger,),
        (ledger,) if origin else (),
        _composition_context(max_exception_days=7, max_local_exception_days=7),
    )
    assert result.entries[0].reasons == expected, "Lifetime comparison must not round"


@pytest.mark.parametrize("duplicate_local", [False, True])
def test_duplicate_qualified_identity_rejects_all(*, duplicate_local: bool) -> None:
    """An invalid combined inventory cannot publish partially valid results."""
    central = policy.Ledger("same", is_local=False, grants=(GRANT,), withdrawals=())
    other = policy.Ledger(
        "same",
        is_local=duplicate_local,
        grants=(
            dataclasses.replace(
                GRANT, scope=policy.Scope("local", (".",), ("cargo-v1",))
            )
            if duplicate_local
            else GRANT,
        ),
        withdrawals=(),
    )
    with pytest.raises(ValueError, match="duplicate qualified grant"):
        compose_policy(
            (central,) if duplicate_local else (central, other),
            (other,) if duplicate_local else (),
            _composition_context(),
        )


@pytest.mark.parametrize("limit", [True, 0, -1, 1_000_000_000, "7"])
def test_invalid_guardrail_limit_fails(*, limit: object) -> None:
    """Malformed authority control facts cannot become permissive defaults."""
    with pytest.raises(ValueError, match="lifetime limit"):
        Guardrails(
            allow_local_exceptions=True,
            max_exception_days=typ.cast("int", limit),
        )


@pytest.mark.parametrize("reference", ["FIX", "central:FIX:EXTRA", ":FIX"])
def test_malformed_withdrawal_fails(*, reference: str) -> None:
    """An invalid qualified name cannot become an unbounded selector."""
    local = policy.Ledger("local", is_local=True, grants=(), withdrawals=(reference,))
    with pytest.raises(
        ValueError, match=r"invalid qualified withdrawal|expected_nonempty_text"
    ):
        compose_policy((), (local,), _composition_context())


def test_scope_and_guardrail_failures_remain_independent() -> None:
    """Unknown scope and disabled locals both remain visible in one result."""
    local = policy.Ledger(
        "local",
        is_local=True,
        grants=(
            dataclasses.replace(
                GRANT, scope=policy.Scope("local", (".",), ("cargo-v1",))
            ),
        ),
        withdrawals=(),
    )
    result = compose_policy(
        (),
        (local,),
        _composition_context(
            target=dataclasses.replace(CONTEXT, repository=None),
            allow_local_exceptions=False,
        ),
    )
    assert result.entries[0].reasons == ("scope_unknown", "local_disabled"), (
        "No independent diagnostic is lost"
    )
