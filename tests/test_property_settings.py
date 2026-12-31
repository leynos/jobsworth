"""Keep property tests independent of the speed of the host."""

import time

import hypothesis as hyp
from hypothesis import strategies as st


@hyp.settings(max_examples=2)
@hyp.given(st.integers())
def test_slow_example(value: int) -> None:
    """A stalled example must not fail a property that holds.

    The delay exceeds Hypothesis's default deadline of 200 ms.
    """
    time.sleep(0.25)
    assert abs(value) >= 0, "the witness property is false"
