"""Exercise the pure comparison independently of authorization and coverage."""

from hashlib import sha256

import hypothesis
import pytest
from hypothesis import strategies as st
from pytest_bdd import given as given_step
from pytest_bdd import scenario, then, when

from jobsworth.file_identity import FileComparison, FileEvidence, compare_file
from jobsworth.policy import Match

_RULE = "checkov:CKV_GHA_2"
_PATH = ".github/workflows/ci.yml"
_EMPTY = Match(
    "file",
    _RULE,
    path=_PATH,
    content_digest="sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
)


@pytest.mark.parametrize(
    ("observation", "expected"),
    [
        (FileEvidence(_RULE, _PATH, b""), FileComparison.SAME),
        (FileEvidence("checkov:CKV_GHA_3", _PATH, b""), FileComparison.DIFFERENT),
        (FileEvidence(_RULE, _PATH.upper(), b""), FileComparison.DIFFERENT),
        (FileEvidence("other:CKV_GHA_2", _PATH, b""), FileComparison.UNKNOWN),
        (FileEvidence(None, _PATH, b""), FileComparison.UNKNOWN),
        (FileEvidence(_RULE, None, b""), FileComparison.UNKNOWN),
        (FileEvidence(_RULE, "./" + _PATH, b""), FileComparison.UNKNOWN),
        (FileEvidence(_RULE, "../ci.yml", b""), FileComparison.UNKNOWN),
        (FileEvidence(_RULE, "/" + _PATH, b""), FileComparison.UNKNOWN),
        (FileEvidence(_RULE, "other.yml", None), FileComparison.UNKNOWN),
    ],
)
def test_empty_file(observation: FileEvidence, expected: FileComparison) -> None:
    """Empty bytes have a known digest and missing evidence remains unknown."""
    assert compare_file(_EMPTY, observation) is expected, "unexpected empty-file result"


def _selector(content: bytes) -> Match:
    """Build the expected digest independently of the observed file.

    Returns
    -------
    Match
        Selector for the supplied bytes.
    """
    return Match(
        "file",
        _RULE,
        path=_PATH,
        content_digest=f"sha256:{sha256(content).hexdigest()}",
    )


@hypothesis.given(content=st.binary(min_size=1), offset=st.integers(min_value=0))
def test_changed_byte(content: bytes, offset: int) -> None:
    """A single flipped bit anywhere invalidates the unchanged selector."""
    selector = _selector(content)
    changed = bytearray(content)
    changed[offset % len(content)] ^= 1
    original = compare_file(selector, FileEvidence(_RULE, _PATH, content))
    altered = compare_file(selector, FileEvidence(_RULE, _PATH, bytes(changed)))
    assert original is FileComparison.SAME, "original bytes should match"
    assert altered is FileComparison.DIFFERENT, "changed byte should differ"


@scenario("features/file_identity.feature", "A change elsewhere in the file")
def test_trailing_change() -> None:
    """Compare the complete file even when its first line survives."""


@given_step("a selector for the original complete file", target_fixture="selector")
def original_file() -> Match:
    """Capture the original file.

    Returns
    -------
    Match
        Selector before the edit.
    """
    return _selector(b"first line\r\nsecond line")


@when("a trailing newline is added", target_fixture="comparison")
def append_newline(selector: Match) -> FileComparison:
    """Keep the original lines intact.

    Returns
    -------
    FileComparison
        Identity result after adding a newline.
    """
    return compare_file(
        selector, FileEvidence(_RULE, _PATH, b"first line\r\nsecond line\n")
    )


@then("the file identity differs")
def assert_changed(comparison: FileComparison) -> None:
    """Require a definite difference."""
    assert comparison is FileComparison.DIFFERENT, "appended newline should differ"
