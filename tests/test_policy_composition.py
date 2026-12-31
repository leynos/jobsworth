"""Examples and mutation controls for exact additive policy composition.

These tests exercise existing immutable policy records through the pure
composition service. Snapshot cases use an in-memory authority transaction;
no scanner or current clock participates.
"""

import dataclasses
import typing as typ

import pytest

from jobsworth import policy
from jobsworth import policy_values as field_values
from jobsworth.authority_types import AuthorityError, AuthoritySnapshot
from jobsworth.policy import Scope
from jobsworth.policy_authority import snapshot_guardrails
from jobsworth.policy_composition import CompositionError, Guardrails, compose_policy
from tests import composition_support as fixtures


def test_withdrawal_preserves_overlapping_grants_and_payloads() -> None:
    """Withdrawing one exact qualified identity preserves every other record."""
    first = fixtures.make_ledger(
        namespace="central",
        is_local=False,
        grants=(
            fixtures.GRANT,
            dataclasses.replace(fixtures.GRANT, identifier="OTHER"),
        ),
        withdrawals=(),
    )
    second = dataclasses.replace(
        fixtures.LOCAL_LEDGER,
        withdrawals=("central:FIX", "missing:FIX", "central:FIX", "local:FIX"),
    )
    result = compose_policy((first,), (second,), fixtures.composition_context())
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
    assert result.entries[0].grant is fixtures.GRANT, (
        "Original selectors and ownership survive"
    )
    assert result.unmatched_withdrawals == ("local:FIX", "missing:FIX"), (
        "Unknown references remain visible"
    )


@pytest.mark.parametrize("permission", [False, True])
def test_local_permission_and_central_deletion(*, permission: bool) -> None:
    """Deleting central policy cannot prohibit an independent local grant."""
    local = fixtures.LOCAL_LEDGER
    result = compose_policy(
        (), (local,), fixtures.composition_context(allow_local_exceptions=permission)
    )
    assert (not result.entries[0].reasons) == permission, (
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
        fixtures.GRANT,
        expires_at=expiry,
        scope=policy.Scope("local", (".",), ("cargo-v1",))
        if origin
        else fixtures.GRANT.scope,
    )
    ledger = fixtures.make_ledger(
        is_local=origin, grants=(grant,), withdrawals=(), namespace="example"
    )
    result = compose_policy(
        () if origin else (ledger,),
        (ledger,) if origin else (),
        fixtures.composition_context(max_exception_days=7, max_local_exception_days=7),
    )
    assert result.entries[0].reasons == expected, "Lifetime comparison must not round"


@pytest.mark.parametrize("duplicate_local", [False, True])
def test_duplicate_qualified_identity_rejects_all(*, duplicate_local: bool) -> None:
    """An invalid combined inventory cannot publish partially valid results."""
    central = fixtures.make_ledger(
        is_local=False, grants=(fixtures.GRANT,), withdrawals=(), namespace="same"
    )
    other = fixtures.make_ledger(
        is_local=duplicate_local,
        grants=(
            dataclasses.replace(
                fixtures.GRANT, scope=policy.Scope("local", (".",), ("cargo-v1",))
            )
            if duplicate_local
            else fixtures.GRANT,
        ),
        withdrawals=(),
        namespace="same",
    )
    with pytest.raises(ValueError, match="duplicate qualified grant"):
        compose_policy(
            (central,) if duplicate_local else (central, other),
            (other,) if duplicate_local else (),
            fixtures.composition_context(),
        )


@pytest.mark.parametrize("limit", [True, 0, -1, "7"])
def test_invalid_guardrail_limit_fails(*, limit: object) -> None:
    """Malformed authority control facts cannot become permissive defaults."""
    with pytest.raises(ValueError, match="lifetime limit"):
        Guardrails(
            allow_local_exceptions=True, max_exception_days=typ.cast("int", limit)
        )


@pytest.mark.parametrize("reference", ["FIX", "central:FIX:EXTRA", ":FIX"])
def test_malformed_withdrawal_fails(*, reference: str) -> None:
    """An invalid qualified name cannot become an unbounded selector."""
    local = fixtures.make_ledger(
        is_local=True, grants=(), withdrawals=(reference,), namespace="local"
    )
    with pytest.raises(
        ValueError, match=r"invalid qualified withdrawal|expected_nonempty_text"
    ):
        compose_policy((), (local,), fixtures.composition_context())


def test_scope_and_guardrail_failures_remain_independent() -> None:
    """Unknown scope and disabled locals both remain visible in one result."""
    local = fixtures.make_ledger(
        is_local=True,
        grants=(
            dataclasses.replace(
                fixtures.GRANT, scope=policy.Scope("local", (".",), ("cargo-v1",))
            ),
        ),
        withdrawals=(),
        namespace="local",
    )
    result = compose_policy(
        (),
        (local,),
        fixtures.composition_context(
            target=dataclasses.replace(fixtures.CONTEXT, repository=None),
            allow_local_exceptions=False,
        ),
    )
    assert result.entries[0].reasons == ("scope_unknown", "local_disabled"), (
        "No independent diagnostic is lost"
    )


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
    snapshot = fixtures.acquired_snapshot(allow_local=permission)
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


@pytest.mark.parametrize("mutation", ["empty", "missing-cap", "wrong-permission"])
def test_snapshot_controls_cannot_fall_back_to_defaults(mutation: str) -> None:
    """Malformed original controls cannot become local-only permission."""
    snapshot = fixtures.acquired_snapshot()
    content = snapshot.documents[0].content
    match mutation:
        case "empty":
            content = b""
        case "missing-cap":
            content = content.replace(b"max_exception_days = 7\n", b"")
        case _:
            content = content.replace(
                b"allow_local_exceptions = true", b"allow_local_exceptions = 'false'"
            )
    documents = (
        dataclasses.replace(snapshot.documents[0], content=content),
        *snapshot.documents[1:],
    )
    changed = dataclasses.replace(snapshot, documents=documents)
    with pytest.raises(AuthorityError, match=r"invalid-index|guardrail-type"):
        snapshot_guardrails(changed)


def test_empty_snapshot_has_no_controls() -> None:
    """No index evidence cannot produce synthetic guardrails."""
    with pytest.raises(AuthorityError, match="snapshot-index-missing"):
        snapshot_guardrails(AuthoritySnapshot("a" * 40, (), ()))


def test_huge_explicit_cap_remains_exact_without_timedelta_overflow() -> None:
    """An admitted positive integer cap has no artificial platform maximum."""
    limit = 10**80
    snapshot = fixtures.acquired_snapshot(max_days=limit, max_local_days=limit)
    controls = snapshot_guardrails(snapshot)
    context = dataclasses.replace(fixtures.composition_context(), guardrails=controls)
    result = compose_policy((fixtures.make_ledger((fixtures.GRANT,)),), (), context)
    assert not result.entries[0].reasons, (
        "Huge cap must compare exactly without overflow"
    )
    assert controls.max_exception_days == limit, "Do not clamp authority policy values"


@pytest.mark.parametrize("field", ["max_exception_days", "max_local_exception_days"])
def test_authority_caps_cannot_be_unknown(field: str) -> None:
    """Unknown authority ceilings cannot inherit optional domain defaults."""
    snapshot = fixtures.acquired_snapshot()
    admitted = snapshot_guardrails(snapshot)
    expected = Guardrails(
        allow_local_exceptions=True, max_exception_days=7, max_local_exception_days=9
    )
    assert admitted == expected, "Positive controls are admitted"
    value = 7 if field == "max_exception_days" else 9
    content = snapshot.documents[0].content.replace(
        f"{field} = {value}\n".encode(), b""
    )
    changed = dataclasses.replace(
        snapshot,
        documents=(
            dataclasses.replace(snapshot.documents[0], content=content),
            *snapshot.documents[1:],
        ),
    )
    with pytest.raises(AuthorityError, match="invalid-index"):
        snapshot_guardrails(changed)


@pytest.mark.parametrize(
    "reviewed_at", ["2026-02-30T00:00:00Z", "2026-13-01T00:00:00Z"]
)
def test_review_calendar_dates_require_admission(reviewed_at: str) -> None:
    """A lexical timestamp cannot supply an impossible calendar review instant."""
    field_values.timestamp("2026-02-28T00:00:00Z", "/reviewed_at")
    with pytest.raises(
        field_values.InvalidDocumentError, match="invalid_timestamp"
    ) as error:
        field_values.timestamp(reviewed_at, "/reviewed_at")
    assert error.value.location == "/reviewed_at", "Calendar error retains location"


def test_unmatched_targets_across_layers() -> None:
    """Both origins retain a known mismatch, distinct from missing evidence."""
    central = fixtures.make_ledger((
        dataclasses.replace(fixtures.GRANT, scope=Scope("global", ("elsewhere",))),
    ))
    local = dataclasses.replace(
        fixtures.LOCAL_LEDGER,
        grants=(
            dataclasses.replace(
                fixtures.GRANT, scope=Scope("local", ("elsewhere",), ("cargo-v1",))
            ),
        ),
        withdrawals=(),
    )
    result = compose_policy((central,), (local,), fixtures.composition_context())
    assert tuple(item.reasons for item in result.entries) == (
        ("scope_unmatched",),
        ("scope_unmatched",),
    ), "Both target exclusions are known"


def test_supplied_groups_determine_membership() -> None:
    """A missing group, a non-member and an actual member remain distinct."""
    grant = dataclasses.replace(fixtures.GRANT, scope=Scope("group", groups=("team",)))
    ledger = fixtures.make_ledger((grant,))
    repository = fixtures.CONTEXT.repository
    assert repository is not None, "Known repository witness"
    for groups, reasons in (
        ((("team", (repository,)),), ()),
        ((("team", ("github.com/example/other",)),), ("scope_unmatched",)),
        ((("unrelated", (repository,)),), ("scope_unknown",)),
    ):
        result = compose_policy(
            (ledger,),
            (),
            dataclasses.replace(fixtures.composition_context(), groups=groups),
        )
        assert result.entries[0].reasons == reasons, "Only the named group may match"


@pytest.mark.parametrize("name", ["central:", ":FIX", "central:bad name", "bad/id:FIX"])
def test_withdrawal_failure_is_domain_only(name: str) -> None:
    """Malformed identity components do not emit document diagnostics."""
    ledger = dataclasses.replace(fixtures.LOCAL_LEDGER, withdrawals=(name,))
    with pytest.raises(CompositionError, match="invalid qualified withdrawal"):
        compose_policy((), (ledger,), fixtures.composition_context())


def test_namespace_change_only_withdraws_exact_grant() -> None:
    """Keep the other central grant and an unrelated local grant available."""
    other = dataclasses.replace(fixtures.GRANT, identifier="OTHER")
    central = fixtures.make_ledger((fixtures.GRANT, other))
    unrelated = dataclasses.replace(
        fixtures.LOCAL_LEDGER.grants[0],
        match=dataclasses.replace(fixtures.GRANT.match, name="unrelated"),
    )
    for name, reasons in (("centrals:FIX", ()), ("central:FIX", ("withdrawn",))):
        local = dataclasses.replace(
            fixtures.LOCAL_LEDGER, grants=(unrelated,), withdrawals=(name,)
        )
        result = compose_policy((central,), (local,), fixtures.composition_context())
        assert tuple(
            (entry.qualified_id, entry.grant, entry.reasons) for entry in result.entries
        ) == (
            ("central:FIX", fixtures.GRANT, reasons),
            ("central:OTHER", other, ()),
            ("local:FIX", unrelated, ()),
        ), "Only the named grant may be withdrawn"


def test_distinct_caps_follow_each_origin() -> None:
    """Seven days falls strictly between both synthetic limits."""
    exceeded = ("lifetime_exceeded",)
    central = fixtures.make_ledger((fixtures.GRANT,))
    for shared, local, expected in ((6, 8, (exceeded, ())), (8, 6, ((), exceeded))):
        context = fixtures.composition_context(
            max_exception_days=shared, max_local_exception_days=local
        )
        result = compose_policy((central,), (fixtures.LOCAL_LEDGER,), context)
        assert tuple(entry.reasons for entry in result.entries) == expected, (
            "Each origin uses only its own configured limit"
        )
