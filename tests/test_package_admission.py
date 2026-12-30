"""Check binding of typed scope and lifecycle facts at the package boundary."""

import dataclasses
import datetime as dt

import hypothesis as hyp
from hypothesis import strategies as st

from jobsworth.package_evaluation import evaluate_package
from tests.package_examples import FACTS, GRANT, NOW, POLICY, fixtures


@hyp.given(
    shift=st.timedeltas(
        min_value=-dt.timedelta(days=1), max_value=dt.timedelta(days=365)
    ),
    offset=st.timedeltas(
        min_value=-dt.timedelta(days=1) + dt.timedelta.resolution,
        max_value=dt.timedelta(days=1) - dt.timedelta.resolution,
    ),
)
@hyp.example(shift=dt.timedelta(), offset=dt.timedelta(hours=-4))
@hyp.example(shift=-dt.timedelta.resolution, offset=dt.timedelta(minutes=45))
def test_expiry_replay(shift: dt.timedelta, offset: dt.timedelta) -> None:
    """Compare equal instants and both sides of the exclusive expiry boundary."""
    expiry = dt.datetime.fromisoformat(GRANT.expires_at)
    instant = expiry + shift
    decision = evaluate_package(FACTS, POLICY, instant)
    local = instant.astimezone(dt.timezone(offset))
    assert evaluate_package(FACTS, POLICY, local) == decision, "Offset changed verdict"
    assert decision.evaluated_at.tzinfo is dt.UTC, "Keep the canonical instant"
    assert decision.is_accepted == (shift < dt.timedelta()), "Exclusive expiry"
    expected = () if instant < expiry else ("expired",)
    assert decision.assessments[0].reasons == expected, "Exact timing reason"


@hyp.given(repository=st.text() | st.none(), reverse=st.booleans())
@hyp.example(repository=FACTS.repository, reverse=True)
def test_scope_and_time_binding(repository: str | None, *, reverse: bool) -> None:
    """Different grants retain their own lifecycle on every target."""
    expired = dataclasses.replace(GRANT, identifier="OLD", expires_at=NOW.isoformat())
    grants = (expired, GRANT) if reverse else (GRANT, expired)
    inputs = dataclasses.replace(POLICY, central=(fixtures.make_ledger(grants),))
    occurrence = dataclasses.replace(FACTS, repository=repository)
    decision = evaluate_package(occurrence, inputs, NOW)
    current, old = decision.assessments
    assert "expired" not in current.reasons, "Active grant inherited the wrong time"
    assert "expired" in old.reasons, "Expired grant borrowed another lifetime"
    assert decision.is_accepted == (repository == FACTS.repository), "Exact repository"
    assert decision.occurrence is occurrence, "Coordinates must stay bound"
