"""Generated policy transitions complement the fixed authority replay witnesses."""

import dataclasses
import datetime as dt

from hypothesis import given
from hypothesis import strategies as st

from jobsworth.lifecycle import LifecycleTimes, evaluate_lifecycle
from jobsworth.policy_composition import compose_policy
from tests import composition_support as fixtures

_COMPONENT = st.from_regex(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,30}", fullmatch=True)
_INSTANT = st.datetimes(
    min_value=dt.datetime.fromordinal(2),
    max_value=dt.datetime.fromordinal(dt.date.max.toordinal()),
    timezones=st.just(dt.UTC),
)


@given(namespace=_COMPONENT, identifier=_COMPONENT)
def test_exact_withdrawal_pair(namespace: str, identifier: str) -> None:
    """Vary each component independently while retaining one immutable grant."""
    grant = dataclasses.replace(fixtures.GRANT, identifier=identifier)
    central = fixtures.make_ledger((grant,), namespace=namespace)
    context = fixtures.composition_context()
    for owner in (namespace, namespace + "x"):
        for name in (identifier, identifier + "x"):
            local = fixtures.make_ledger(
                (), is_local=True, namespace="local", withdrawals=(f"{owner}:{name}",)
            )
            result = compose_policy((central,), (local,), context)
            exact = (owner, name) == (namespace, identifier)
            expected = ("withdrawn",) if exact else ()
            assert result.entries[0].reasons == expected, "Wrong withdrawal applied"


@given(
    days=st.integers(min_value=1, max_value=2_000_000),
    offset=st.integers(min_value=-86_399_999_999, max_value=86_399_999_999),
)
def test_lifetime_ceiling_in_microseconds(days: int, offset: int) -> None:
    """Use signed offsets from the cap independently of duration decomposition."""
    review = dt.datetime.fromisoformat(fixtures.GRANT.reviewed_at)
    controls = fixtures.composition_context(max_exception_days=days)
    for delta in (-1, 0, 1, offset):
        expiry = review + dt.timedelta(days=days, microseconds=delta)
        grant = dataclasses.replace(fixtures.GRANT, expires_at=expiry.isoformat())
        ledger = fixtures.make_ledger((grant,))
        result = compose_policy((ledger,), (), controls)
        expected = ("lifetime_exceeded",) if delta > 0 else ()
        assert result.entries[0].reasons == expected, "Incorrect lifetime boundary"


@given(expiry=_INSTANT, offset=st.integers(-999_999, 999_999))
def test_expiry_transition_without_authority(expiry: dt.datetime, offset: int) -> None:
    """Re-evaluate the same immutable facts using only an explicit instant."""
    review = expiry - dt.timedelta(seconds=1)
    times = LifecycleTimes("active", review, review, expiry)
    for delta in (-1, 0, 1, offset):
        now = expiry + dt.timedelta(microseconds=delta)
        result = evaluate_lifecycle(times, now)
        expected = ("expired",) if delta >= 0 else ()
        assert result.reasons == expected, "Wrong side of exclusive expiry"
        assert result.is_eligible == (delta < 0), "Eligibility disagrees with time"
