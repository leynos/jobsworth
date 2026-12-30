"""Verify stable offline policy projection.

Compare rendered domain decisions with independent expectations for grant
states, review instants and scope knowledge.
"""

import dataclasses
import datetime as dt
import json
import typing as typ

import hypothesis.strategies as st
from hypothesis import given
from hypothesis import given as generate
from test_authority_modes import Source

from jobsworth import policy
from jobsworth.policy_composition import CompositionContext, Guardrails
from jobsworth.policy_explanation import PolicyInputs, describe_policy
from jobsworth.policy_review_json import render_review
from jobsworth.policy_scopes import ScopeContext
from jobsworth.toml_adapter import decode_document

if typ.TYPE_CHECKING:
    import collections.abc as cabc


def _projection(
    order: cabc.Sequence[str],
    target_path: str | None,
    instant: dt.datetime | None = None,
    drafts: frozenset[str] = frozenset(),
) -> list[dict[str, object]]:
    """Review one order of active central grants.

    Returns
    -------
    list[dict[str, object]]
        The complete array of projected grants.
    """
    source = Source()
    document = decode_document(
        source.read_blob(source.proof.commit, "ledger.toml", 1048576).decode()
    )
    assert isinstance(document, policy.Ledger), "A central witness must be a ledger"
    grants = tuple(
        dataclasses.replace(
            document.grants[0],
            identifier=key,
            state="draft" if key in drafts else "active",
        )
        for key in order
    )
    target = ScopeContext("github.com/example/product", target_path, "cargo-locked-v1")
    local = policy.Ledger("local", is_local=True, grants=(), withdrawals=())
    context = CompositionContext(target, (), Guardrails(allow_local_exceptions=True))
    inputs = PolicyInputs(
        local,
        (dataclasses.replace(document, grants=grants),),
        source.proof.commit,
        context,
    )
    result = json.loads(
        json.dumps(
            render_review(
                describe_policy(
                    inputs, instant or dt.datetime(2026, 1, 1, tzinfo=dt.UTC)
                )
            )
        )
    )
    return result["grants"]


@generate(st.permutations(["A", "B", "C"]))
def test_stable_projection(order: cabc.Sequence[str]) -> None:
    """Permuting the same central ledger preserves order and every decision."""
    assert _projection(order, ".") == _projection(["A", "B", "C"], "."), (
        "Require stable full records"
    )
    assert [grant["qualified_id"] for grant in _projection(order, ".")] == [
        "central:A",
        "central:B",
        "central:C",
    ], "Preserve every qualified grant"


def test_unknown_scope() -> None:
    """An otherwise active global grant still requires target evidence."""
    grant = _projection(["A"], None)[0]
    assert grant["scope_reasons"] == ["target:unknown"], (
        "Identify missing target knowledge"
    )
    assert not grant["eligible"], "Missing evidence must never enable a grant"


@given(st.sampled_from([1, 2]), st.integers(min_value=-1000, max_value=1000))
def test_eligibility_boundary(day: int, offset: int) -> None:
    """Compare review-time eligibility to an independent half-open interval."""
    start = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)
    expiry = start + dt.timedelta(days=1)
    instant = start.replace(day=day) + dt.timedelta(microseconds=offset)
    row = _projection(["A"], ".", instant)[0]
    assert row["eligible"] is (start <= instant < expiry), "Require exact bounds"
    assert row["eligible"] is not bool(
        row["composition_reasons"] or row["timing_reasons"]
    ), "Eligibility requires both reason lists to be empty"


@given(
    st.permutations(["A", "B", "C"]),
    st.frozensets(st.sampled_from(["A", "B", "C"])),
    st.sampled_from([".", None]),
    st.integers(min_value=-1, max_value=86400),
)
def test_mixed_eligibility(
    order: cabc.Sequence[str], drafts: frozenset[str], root: str | None, seconds: int
) -> None:
    """Keep inactive, expired and scope-unknown grants visible and ineligible."""
    instant = dt.datetime(2026, 1, 1, tzinfo=dt.UTC) + dt.timedelta(seconds=seconds)
    rows = _projection(order, root, instant, drafts)
    for key, row in zip(sorted(order), rows, strict=True):
        expected = key not in drafts and root is not None and 0 <= seconds < 86400
        assert row["qualified_id"] == f"central:{key}", "Preserve sorted identity"
        assert row["eligible"] is expected, "Require all independent conditions"
        assert row["eligible"] is not bool(
            row["composition_reasons"] or row["timing_reasons"]
        ), "Preserve the domain reasons"


def assert_denials(grants: list[dict[str, object]]) -> None:
    """Keep local denial independent from withdrawal and lifecycle reasons."""
    central, local = grants
    reasons = central["composition_reasons"]
    assert reasons == ["withdrawn"], "Withdrawal must be explained"
    assert central["timing_reasons"] == ["draft"], "Withdrawal cannot hide state"
    denial = local["composition_reasons"]
    assert denial == ["local_disabled"], "Respect local guardrails"
    assert not local["eligible"], "The authority disabled local grants"
