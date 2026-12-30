"""Check the binding between inventory scope and package coverage keys.

These properties exercise the public key constructor independently of the
batch evaluator so unrelated diagnostics cannot hide identity regressions.
"""

import dataclasses as dc

import hypothesis
from hypothesis import strategies as st

from jobsworth.inventory_outcomes import coverage_key
from jobsworth.policy import Target

_PART = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyz0123456789-", min_size=1, max_size=16
)


@hypothesis.given(
    parts=st.tuples(_PART, _PART, _PART, _PART),
    paths=st.lists(_PART, unique=True, min_size=2, max_size=8),
    data=st.data(),
)
def test_claim_coordinates(
    parts: tuple[str, str, str, str], paths: list[str], data: st.DataObject
) -> None:
    """Only input order and the display label may vary without rebinding."""
    repository, root, profile, capability = parts
    inputs = tuple(paths)
    target = Target("first", root, inputs, profile, (capability,))
    original = coverage_key(repository, target, capability)
    reordered = tuple(data.draw(st.permutations(paths)))
    display = dc.replace(target, identifier="second", inputs=reordered)
    assert coverage_key(repository, display, capability) == original, "Same obligation"
    different = {
        coverage_key(repository + "x", target, capability),
        coverage_key(repository, dc.replace(target, path=root + "x"), capability),
        coverage_key(repository, dc.replace(target, profile=profile + "x"), capability),
        coverage_key(repository, dc.replace(target, inputs=inputs[1:]), capability),
        coverage_key(repository, target, capability + "x"),
    }
    assert len(different | {original}) == 6, "Each coordinate must bind independently"
