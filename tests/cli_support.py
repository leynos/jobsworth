"""Shared in-process CLI status assertions."""

import pytest

from jobsworth import cli


def assert_exit_status(expected: int) -> None:
    """Exercise the real entry point, for example an invalid request returning 3."""
    with pytest.raises(SystemExit) as error:
        cli.main()
    if error.value.code != expected:
        pytest.fail("The command returned an unexpected status")
