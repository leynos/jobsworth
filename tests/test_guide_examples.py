"""Exercise tests.guide_examples against docs/users-guide.md.

These tests check marker uniqueness, fence placement and valid extraction of
executable examples.
"""

import pytest

from tests.guide_examples import examples

_MARKER = "<!-- tested-example: sample -->\n"
_CODE = "```bash\nmake test\n```\n"


@pytest.mark.parametrize(
    ("document", "error"),
    [
        (_CODE, "Missing example"),
        (_MARKER + "\n" + _CODE, "Missing example"),
        (_MARKER.replace("sample", "") + _CODE, "Missing example"),
        ((_MARKER + _CODE) * 2, "Duplicate example"),
        (_MARKER + "```python\nprint(1)", "Missing matching"),
        (_MARKER + "```", "Missing matching"),
        (_MARKER + "```bash\n~~~", "Missing matching"),
        (_MARKER + "````bash\n```", "Missing matching"),
        (_MARKER + "```bash\n    ```", "Missing matching"),
    ],
)
def test_invalid_guide(document: str, error: str) -> None:
    """Reject the entire document even if the first example was valid."""
    with pytest.raises(ValueError, match=error):
        examples(document)


@pytest.mark.parametrize("opener", ["```", "~~~~"])
def test_longer_closer(opener: str) -> None:
    """A longer matching fence closes the example without entering its code."""
    document = f"{_MARKER}{opener}bash\nmake test\n  {opener}{opener[0]}\t\n"
    assert examples(document) == {"sample": "make test\n"}, "Valid closing fence"
