"""Build immutable witnesses for policy composition tests.

Supply validated ledgers, scope facts and guardrails to policy_composition.
The acquired_snapshot helper exercises authority acquisition so tests can
compare a decoded snapshot with policy constructed directly.
"""

import dataclasses
import typing as typ

from jobsworth import policy
from jobsworth import policy_scopes as scopes
from jobsworth.authority import acquire_snapshot
from jobsworth.policy_composition import CompositionContext, Guardrails
from tests import test_authority as authority_fixtures
from tests.authority_support import FIXTURES

if typ.TYPE_CHECKING:
    from jobsworth.authority_types import AuthoritySnapshot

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
CENTRAL_GRANT = (FIXTURES / "authority-grant.toml").read_bytes()


def acquired_snapshot(
    *,
    allow_local: bool = True,
    max_days: int = 7,
    max_local_days: int = 9,
    second_ledger: bytes = authority_fixtures.LEDGER,
) -> AuthoritySnapshot:
    """Acquire original index and ledger bytes through the real public transaction.

    Returns
    -------
    AuthoritySnapshot
        A complete snapshot with explicitly selected controls.
    """
    content = (
        authority_fixtures.INDEX
        .replace(
            b"allow_local_exceptions = true",
            b"allow_local_exceptions = " + str(allow_local).lower().encode(),
        )
        .replace(
            b"max_exception_days = 90", f"max_exception_days = {max_days}".encode()
        )
        .replace(
            b"max_local_exception_days = 30",
            f"max_local_exception_days = {max_local_days}".encode(),
        )
    )
    source = authority_fixtures.MemoryAuthority({
        "index.toml": content,
        "first.toml": authority_fixtures.LEDGER,
        "second.toml": second_ledger,
    })
    return acquire_snapshot(source, "main", "index.toml")
