"""Boundary cases that distinguish configured guardrails from default policy."""

import dataclasses
import typing as typ

import pytest

from jobsworth.authority_index import snapshot_guardrails
from jobsworth.authority_types import AuthorityError, AuthoritySnapshot, PolicyDocument
from jobsworth.policy import Scope
from jobsworth.policy_composition import Guardrails, compose_policy
from tests import composition_support as fixtures


@pytest.mark.parametrize("permission", [None, "false", 0, 1])
def test_local_permission_requires_boolean(permission: object) -> None:
    """Unknown permission facts cannot masquerade as explicit authorization."""
    with pytest.raises(ValueError, match="permission"):
        Guardrails(allow_local_exceptions=typ.cast("bool", permission))


def test_absent_lifetime_cap_adds_no_policy_default() -> None:
    """An owner may omit lifetime ceilings without adopting proposed pilot values."""
    grant = dataclasses.replace(fixtures.GRANT, expires_at="2027-01-01T00:00:00Z")
    ledger = fixtures.make_ledger(grants=(grant,))
    context = fixtures.composition_context()
    result = compose_policy((ledger,), (), context)
    assert not result.entries[0].reasons, "Absent ceiling cannot synthesize a limit"


@pytest.mark.parametrize("wrong_layer", [False, True])
def test_ledger_layer_mismatch_fails(*, wrong_layer: bool) -> None:
    """Caller layer assignment must agree with the independently admitted ledger."""
    grant = (
        dataclasses.replace(fixtures.GRANT, scope=Scope("local", (".",), ("cargo-v1",)))
        if wrong_layer
        else fixtures.GRANT
    )
    ledger = fixtures.make_ledger(
        is_local=wrong_layer, grants=(grant,), namespace="wrong"
    )
    context = fixtures.composition_context()
    with pytest.raises(ValueError, match="origin"):
        compose_policy(
            (ledger,) if wrong_layer else (), () if wrong_layer else (ledger,), context
        )


def test_central_ledger_cannot_withdraw() -> None:
    """Only a local ledger carries named central withdrawals."""
    with pytest.raises(ValueError, match="invalid_scope"):
        fixtures.make_ledger(
            is_local=False,
            grants=(fixtures.GRANT,),
            withdrawals=("central:FIX",),
            namespace="central",
        )


@pytest.mark.parametrize("permission", [False, True])
def test_original_snapshot_controls_govern_composition(*, permission: bool) -> None:
    """The public snapshot conversion retains authority permission and caps."""
    content = (
        "[guardrails]\nallow_local_exceptions = "
        + str(permission).lower()
        + "\nmax_exception_days = 7\nmax_local_exception_days = 9\n"
    ).encode()
    snapshot = AuthoritySnapshot("a" * 40, (PolicyDocument("index.toml", content),), ())
    controls = snapshot_guardrails(snapshot)
    assert controls == Guardrails(
        allow_local_exceptions=permission,
        max_exception_days=7,
        max_local_exception_days=9,
    ), "Original control values survive conversion"
    context = dataclasses.replace(fixtures.composition_context(), guardrails=controls)
    result = compose_policy((), (fixtures.LOCAL_LEDGER,), context)
    assert (not result.entries[0].reasons) == permission, (
        "Snapshot permission directly governs local availability"
    )


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"[guardrails]\nallow_local_exceptions = true\n",
        b"""[guardrails]
allow_local_exceptions = 'false'
max_exception_days=1
max_local_exception_days=1
""",
    ],
)
def test_snapshot_controls_cannot_fall_back_to_defaults(content: bytes) -> None:
    """Missing or malformed controls cannot become local-only permission."""
    snapshot = AuthoritySnapshot("a" * 40, (PolicyDocument("index.toml", content),), ())
    with pytest.raises(AuthorityError, match=r"invalid-index|guardrail-type"):
        snapshot_guardrails(snapshot)


def test_empty_snapshot_has_no_controls() -> None:
    """No index evidence cannot produce synthetic guardrails."""
    with pytest.raises(AuthorityError, match="snapshot-index-missing"):
        snapshot_guardrails(AuthoritySnapshot("a" * 40, (), ()))


def test_huge_explicit_cap_remains_exact_without_timedelta_overflow() -> None:
    """An admitted positive integer cap has no artificial platform maximum."""
    limit = 10**80
    content = f"""[guardrails]
allow_local_exceptions = true
max_exception_days = {limit}
max_local_exception_days = {limit}
""".encode()
    controls = snapshot_guardrails(
        AuthoritySnapshot("a" * 40, (PolicyDocument("index.toml", content),), ())
    )
    context = dataclasses.replace(fixtures.composition_context(), guardrails=controls)
    result = compose_policy((fixtures.make_ledger((fixtures.GRANT,)),), (), context)
    assert not result.entries[0].reasons, (
        "Huge cap must compare exactly without overflow"
    )
    assert controls.max_exception_days == limit, "Do not clamp authority policy values"
