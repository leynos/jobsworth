"""Check input bounds for offline policy review.

Generate time and size boundaries for the parser and file reader used by the
CLI and policy loader.
"""

import datetime as dt
import pathlib
import tempfile

import hypothesis.strategies as st
import pytest
from hypothesis import given

from jobsworth.policy_explain_command import InvalidRequestError, parse_instant
from jobsworth.policy_files import read_policy_file


@given(st.datetimes(), st.integers(min_value=1, max_value=6))
def test_exact_fraction(value: dt.datetime, digits: int) -> None:
    """Truncate the generated input to the requested decimal precision."""
    unit = 10 ** (6 - digits)
    expected = value.replace(
        microsecond=value.microsecond // unit * unit, tzinfo=dt.UTC
    )
    whole = value.isoformat(timespec="seconds")
    text = whole + "." + f"{value.microsecond:06d}"[:digits]
    assert parse_instant(text + "Z") == expected, "Preserve exact UTC precision"
    for invalid in (
        text,
        text + "+00:00",
        whole + ".0000000Z",
        text[:5] + "13" + text[7:] + "Z",
    ):
        with pytest.raises(InvalidRequestError):
            parse_instant(invalid)


@given(st.integers(min_value=-8, max_value=8))
def test_byte_limit(delta: int) -> None:
    """Accept precisely the byte counts that fit the document budget."""
    size = 2**20 + delta
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        with (root / "ledger").open("wb") as stream:
            stream.truncate(size)
        if delta > 0:
            with pytest.raises(OSError, match=r"^$"):
                read_policy_file(root, "ledger")
        else:
            assert read_policy_file(root, "ledger") == "\0" * size, "Read every byte"
