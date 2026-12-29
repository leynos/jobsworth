"""Shared immutable policy witnesses and explicit composition context builders."""

import dataclasses

from jobsworth import policy
from jobsworth import policy_scopes as scopes
from jobsworth.policy_composition import CompositionContext, Guardrails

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


def composition_context(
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


def make_ledger(
    grants: tuple[policy.Grant, ...],
    *,
    namespace: str = "central",
    is_local: bool = False,
    withdrawals: tuple[str, ...] = (),
) -> policy.Ledger:
    """Construct an admitted ledger with explicit overrides for layer and names.

    Returns
    -------
    policy.Ledger
        The immutable independently validated ledger.
    """
    return policy.Ledger(
        namespace, is_local=is_local, grants=grants, withdrawals=withdrawals
    )


LOCAL_GRANT = dataclasses.replace(
    GRANT, scope=policy.Scope("local", (".",), ("cargo-v1",))
)
LOCAL_LEDGER = make_ledger((LOCAL_GRANT,), namespace="local", is_local=True)
