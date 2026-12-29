"""Boundary cases that distinguish configured guardrails from default policy."""

import dataclasses
import typing as typ

import pytest
from jobsworth.policy import Ledger, Scope

from jobsworth.policy_composition import CompositionContext, Guardrails, compose_policy
from tests.test_policy_composition import CONTEXT, GRANT


@pytest.mark.parametrize("permission", [None, "false", 0, 1])
def test_local_permission_requires_boolean(permission: object) -> None:
    """Unknown permission facts cannot masquerade as explicit authorization."""
    with pytest.raises(ValueError, match="permission"):
        Guardrails(allow_local_exceptions=typ.cast("bool", permission))


def test_absent_lifetime_cap_adds_no_policy_default() -> None:
    """An owner may omit lifetime ceilings without adopting proposed pilot values."""
    grant = dataclasses.replace(GRANT, expires_at="2027-01-01T00:00:00Z")
    ledger = Ledger("central", is_local=False, grants=(grant,), withdrawals=())
    context = CompositionContext(CONTEXT, (), Guardrails(allow_local_exceptions=True))
    result = compose_policy((ledger,), (), context)
    assert result.entries[0].is_available, "Absent ceiling cannot synthesize a limit"


@pytest.mark.parametrize("wrong_layer", [False, True])
def test_ledger_layer_mismatch_fails(*, wrong_layer: bool) -> None:
    """Caller layer assignment must agree with the independently admitted ledger."""
    grant = (
        dataclasses.replace(GRANT, scope=Scope("local", (".",), ("cargo-v1",)))
        if wrong_layer
        else GRANT
    )
    ledger = Ledger("wrong", is_local=wrong_layer, grants=(grant,), withdrawals=())
    context = CompositionContext(CONTEXT, (), Guardrails(allow_local_exceptions=True))
    with pytest.raises(ValueError, match="origin"):
        compose_policy(
            (ledger,) if wrong_layer else (), () if wrong_layer else (ledger,), context
        )


def test_central_ledger_cannot_withdraw() -> None:
    """Only a local ledger carries named central withdrawals."""
    with pytest.raises(ValueError, match="invalid_scope"):
        Ledger("central", is_local=False, grants=(GRANT,), withdrawals=("central:FIX",))
