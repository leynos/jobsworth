"""Exercise jobsworth.git_commands failure categories and diagnostic privacy.

The tests check Cuprum invocation results, bounded output and sanitized
authority errors.
"""

import logging
import typing as typ
from pathlib import Path
from unittest import mock

import pytest
from cuprum import Program

from jobsworth.authority_types import AuthorityError
from jobsworth.git_commands import GitCommands, GitSettings, git_output

if typ.TYPE_CHECKING:
    from jobsworth.git_commands import GitInvocation


def _check_event(
    caplog: pytest.LogCaptureFixture, operation: str, code: str, timeout: int
) -> None:
    """Require one bounded failure event without command data."""
    events = [
        record for record in caplog.records if record.name == "jobsworth.git_commands"
    ]
    assert len(events) == 1, "expected exactly one Git failure event"
    event = events[0]
    assert event.levelno == logging.DEBUG, "library diagnostics must be opt-in"
    assert event.__dict__["operation"] == operation, "wrong plumbing operation"
    assert event.__dict__["category"] == code, "wrong failure category"
    assert event.__dict__["timeout_s"] == timeout, "lost configured timeout"
    assert event.__dict__["elapsed_s"] >= 0, "negative duration"
    assert event.exc_info is None, "exception may contain private arguments"
    assert "SECRET" not in repr(vars(event)), "private command data logged"


@pytest.mark.parametrize(
    ("case", "code"),
    [
        ("timeout", "git-timeout"),
        ("missing", "git-executable-missing"),
        ("exit", "git-object-unavailable"),
    ],
)
def test_real_command_failure(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, case: str, code: str
) -> None:
    """Exercise Cuprum's actual immediate deadline, spawn failure and exit paths."""
    caplog.set_level(logging.DEBUG, logger="jobsworth.git_commands")
    settings = GitSettings(
        program=Program(
            str(tmp_path / "SECRET") if case == "missing" else "/usr/bin/git"
        ),
        timeout=0 if case == "timeout" else 15,
    )
    runner = GitCommands(tmp_path / "SECRET-store", settings)
    with pytest.raises(AuthorityError) as failure:
        runner.run("rev-parse", "--verify", "SECRET-ref")
    assert str(failure.value) == code, "wrong static diagnostic"
    _check_event(caplog, "rev-parse", code, settings.timeout)


def test_missing_output_is_not_missing_git(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Keep an unrelated missing path and an unknown operation private."""
    caplog.set_level(logging.DEBUG, logger="jobsworth.git_commands")
    fault = FileNotFoundError(2, "SECRET-detail", "/SECRET-output")
    runner = GitCommands(tmp_path, execute=mock.Mock(side_effect=fault))
    with pytest.raises(AuthorityError, match=r"^git-execution-failed$"):
        runner.run("SECRET-operation")
    _check_event(caplog, "other", "git-execution-failed", 15)


@pytest.mark.parametrize("operation", ["rev-parse", "cat-file"])
def test_execution_event(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, operation: str
) -> None:
    """Keep failed output retrieval separate from executable lookup."""
    caplog.set_level(logging.DEBUG, logger="jobsworth.git_commands")
    runner = GitCommands(tmp_path, execute=mock.Mock(return_value=True))
    if operation == "rev-parse":
        runner.run(operation, "SECRET")
        _check_event(caplog, operation, "success", 15)
        return
    with pytest.raises(AuthorityError, match=r"^git-execution-failed$"):
        runner.capture("blob", "SECRET", 1)
    _check_event(caplog, "cat-file", "git-execution-failed", 15)


@pytest.mark.parametrize("size", [6, 7])
def test_capture_validation_event(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, size: int
) -> None:
    """A short capture cannot publish even when Git reports success."""

    def write_blob(invocation: GitInvocation) -> bool:
        """Simulate a successful subprocess with known bytes.

        Returns
        -------
        bool
        """
        assert invocation.output is not None, "Use a private destination"
        invocation.output.write_bytes(b"SECRET")
        return True

    caplog.set_level(logging.DEBUG, logger="jobsworth.git_commands")
    runner = GitCommands(tmp_path, execute=write_blob)
    if size == 6:
        assert runner.capture("blob", "a" * 40, size) == b"SECRET", "Unexpected bytes"
        _check_event(caplog, "cat-file", "success", 15)
        return
    with pytest.raises(AuthorityError, match="object-size-mismatch"):
        runner.capture("blob", "a" * 40, size)
    _check_event(caplog, "cat-file", "object-size-mismatch", 15)


def test_no_default_output(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    """A real non-zero exit keeps command stderr and private paths off the CLI."""
    runner = GitCommands(tmp_path / "SECRET-store")
    with pytest.raises(AuthorityError, match=r"^git-object-unavailable$"):
        runner.run("rev-parse", "--verify", "SECRET-ref")
    assert capfd.readouterr() == ("", ""), "subprocess failure wrote to a stream"


def test_explicit_diagnostic_destination(tmp_path: Path) -> None:
    """Raw and metadata commands opt out of ambient stderr routing."""
    for output in (None, tmp_path / "object"):
        target = git_output(output).stderr
        assert target is not None, "Do not depend on default stream handling"
        assert target.path_value == Path("/dev/null"), "Discard private diagnostics"
