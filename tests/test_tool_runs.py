"""Check that external tools run isolated and never fail silently."""

import asyncio
import contextlib
import os
import signal
import tempfile
import time
import types
import typing as typ

import cuprum
import pytest

from jobsworth.tool_runs import ToolCall, resolve_staging, run_tool, staging_location
from tests.tool_support import stand_in

if typ.TYPE_CHECKING:
    from pathlib import Path


def _call(tmp_path: Path, body: str, timeout: float = 20) -> ToolCall:
    """Describe a stand-in run in its own empty working directory.

    Returns
    -------
    ToolCall
        A complete invocation labelled as the example tool.
    """
    work = tmp_path / "work"
    work.mkdir()
    return ToolCall(
        label="example",
        program=stand_in(tmp_path / "tool", body),
        arguments=("one two", "$HOME"),
        environment=(("PATH", "/usr/bin"), ("KEPT", "yes")),
        directory=work,
        timeout=timeout,
        output_limit=1024,
    )


def _has_survivor(call: ToolCall) -> bool:
    """Wait for any process that outlived its run and writes after two seconds.

    Returns
    -------
    bool
        Whether such a process left its file.
    """
    survivor, deadline = call.directory / "survivor", time.monotonic() + 2.5
    while time.monotonic() < deadline and not survivor.exists():
        time.sleep(0.1)
    return survivor.exists()


def test_isolated_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only the listed environment, arguments and directory reach the tool."""
    monkeypatch.setitem(os.environ, "TRIVY_IGNOREFILE", "ambient")
    call = _call(tmp_path, 'pwd; printf "%s\\n" "$@"; env; echo problem >&2')
    out, err = tmp_path / "out", tmp_path / "err"
    assert run_tool(call, out, err) is None, "successful run reported a problem"
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[:3] == [str(call.directory), "one two", "$HOME"], "changed invocation"
    names = {line.partition("=")[0] for line in lines[3:]}
    # The shell itself adds PWD, SHLVL and _.
    assert names - {"PWD", "SHLVL", "_", "OLDPWD"} == {"PATH", "KEPT"}, (
        "ambient environment reached the tool"
    )
    assert err.read_text(encoding="utf-8") == "problem\n", "lost diagnostics"


@pytest.mark.parametrize(
    ("body", "problem"),
    [
        ("exit 3", "example-failed"),
        ("kill -9 $$", "example-failed"),
        ("head -c 1025 /dev/zero", "example-output-limit"),
        ("head -c 1048577 /dev/zero >&2", "example-output-limit"),
    ],
)
def test_failed_run(tmp_path: Path, body: str, problem: str) -> None:
    """A nonzero exit, a fatal signal and excess output are all failures."""
    call = _call(tmp_path, body)
    assert run_tool(call, tmp_path / "out", tmp_path / "err") == problem, (
        "failed run was accepted"
    )


def test_output_at_limits(tmp_path: Path) -> None:
    """Exactly the permitted output is accepted on both streams."""
    body = "head -c 1024 /dev/zero; head -c 1048576 /dev/zero >&2"
    call = _call(tmp_path, body)
    assert run_tool(call, tmp_path / "out", tmp_path / "err") is None, (
        "permitted output was refused"
    )


def test_stalled_run(tmp_path: Path) -> None:
    """A deadline stops the tool and any process that it started."""
    call = _call(tmp_path, "(sleep 2; echo late > survivor) & sleep 30", timeout=0.3)
    assert run_tool(call, tmp_path / "out", tmp_path / "err") == "example-timeout", (
        "stalled run was accepted"
    )
    assert not _has_survivor(call), "a child process survived"


def test_interrupted_run(tmp_path: Path) -> None:
    """An interrupt stops the tool instead of becoming a tool failure."""
    call = _call(tmp_path, 'sleep 0.2; kill -INT "$PPID"; sleep 2; echo >survivor')
    with pytest.raises(KeyboardInterrupt):
        run_tool(call, tmp_path / "out", tmp_path / "err")
    assert not _has_survivor(call), "the tool survived"


def test_absorbed_interrupt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An interrupt still ends the run if a library absorbs its cancellation."""

    async def absorb(*_: object, **__: object) -> object:
        """Swallow an interrupt, then report a successful run.

        Returns
        -------
        object
            A result whose tool exited with status zero.
        """
        signal.raise_signal(signal.SIGINT)
        with contextlib.suppress(asyncio.CancelledError):
            await asyncio.sleep(5)
        return types.SimpleNamespace(ok=True)

    monkeypatch.setattr(cuprum.SafeCmd, "run", absorb)
    with pytest.raises(KeyboardInterrupt):
        run_tool(_call(tmp_path, "exit 0"), tmp_path / "out", tmp_path / "err")


def test_missing_program(tmp_path: Path) -> None:
    """An absent executable is distinct from a tool that ran and failed."""
    call = _call(tmp_path, "exit 0")
    call.program.unlink()
    assert run_tool(call, tmp_path / "out", tmp_path / "err") == "example-missing", (
        "missing program was accepted"
    )


def test_staging_location(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """TMPDIR is read without the probe file that tempfile would write there."""
    monkeypatch.setattr(tempfile, "tempdir", None)
    monkeypatch.setitem(os.environ, "TMPDIR", str(tmp_path))
    before = tmp_path.stat().st_mtime_ns
    assert staging_location() == tmp_path, "the operator's choice was ignored"
    assert tmp_path.stat().st_mtime_ns == before, "the location was written"
    monkeypatch.setitem(os.environ, "TMPDIR", "")
    assert staging_location().parts == ("/", "tmp"), "wrong default"


@pytest.mark.parametrize(
    ("mode", "is_safe"), [(0o755, True), (0o1777, True), (0o777, False)]
)
def test_replaceable_staging(tmp_path: Path, mode: int, is_safe: object) -> None:
    """Links are resolved once, and no other user may rename a parent."""
    staging = tmp_path / "parent" / "staging"
    staging.mkdir(parents=True)
    (tmp_path / "source").mkdir()
    (tmp_path / "link").symlink_to(staging)
    staging.parent.chmod(mode)
    found = resolve_staging(tmp_path / "link", tmp_path / "source", "tool")
    expected = staging.resolve() if is_safe else "temporary-unprotected"
    assert found == expected, "wrong protection or an unresolved link"
