"""Independent set oracles for composition identity and ordering invariants."""

import dataclasses

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jobsworth.policy import Ledger

from jobsworth.policy_composition import CompositionContext, Guardrails, compose_policy
from tests.test_policy_composition import CONTEXT, GRANT


@given(
    order=st.permutations(("A", "B", "C")),
    names=st.lists(st.sampled_from(("A", "B", "C", "UNKNOWN")), max_size=8),
    allow=st.booleans(),
)
def test_permutations_match_identity_set_oracle(
    order: list[str], names: list[str], *, allow: bool
) -> None:
    """Independent membership sets predict every grant disposition."""
    central = tuple(
        Ledger(
            namespace="central",
            is_local=False,
            grants=(dataclasses.replace(GRANT, identifier=name),),
            withdrawals=(),
        )
        for name in order
    )
    withdrawals = tuple("central:" + name for name in names)
    local = Ledger("local", is_local=True, grants=(), withdrawals=withdrawals)
    context = CompositionContext(
        CONTEXT,
        (),
        Guardrails(allow_local_exceptions=allow),
    )
    result = compose_policy(central, (local,), context)
    actual = {entry.qualified_id: entry.is_available for entry in result.entries}
    expected = {"central:" + name: name not in set(names) for name in ("A", "B", "C")}
    assert actual == expected, (
        "Composition must match independent exact-name membership"
    )
    unmatched = ("central:UNKNOWN",) if "UNKNOWN" in names else ()
    assert result.unmatched_withdrawals == unmatched, (
        "Unknown references deduplicate independently"
    )
    reordered = compose_policy(
        tuple(reversed(central)),
        (dataclasses.replace(local, withdrawals=tuple(reversed(withdrawals))),),
        context,
    )
    assert result == reordered, (
        "Input permutation must preserve full deterministic output"
    )


@given(st.permutations(("first", "second", "third")))
def test_qualified_id_collision_is_permutation_invariant(order: list[str]) -> None:
    """The same bare ID remains distinct until the namespace also collides."""
    ledgers = tuple(
        Ledger(name, is_local=False, grants=(GRANT,), withdrawals=()) for name in order
    )
    context = CompositionContext(CONTEXT, (), Guardrails(allow_local_exceptions=True))
    result = compose_policy(ledgers, (), context)
    assert len(result.entries) == 3, "Namespace qualification separates equal bare IDs"
    with pytest.raises(ValueError, match="duplicate qualified grant"):
        compose_policy((*ledgers, ledgers[0]), (), context)
