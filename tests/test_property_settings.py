"""Check the Hypothesis profile that every property test in this suite uses.

``tests/conftest.py`` loads the profile when pytest starts. It has no deadline
for a single example, because a busy host can delay any example. This module
fails if that profile is not loaded or sets a deadline again. pytest-timeout
still limits each whole test.
"""

import time

import hypothesis as hyp
from hypothesis import strategies as st


@hyp.settings(max_examples=2)
@hyp.given(st.booleans())
def test_slow_example(value: object) -> None:
    """An example slower than the default deadline passes on a loaded host."""
    assert hyp.settings().deadline is None, "the shared profile sets a deadline"
    time.sleep(0.25)
    assert value in {True, False}, "the strategy produced another value"
