"""Run one external evidence tool in a replaced environment.

Collectors describe a fixed invocation as a ToolCall. run_tool sends both
output streams to files and reports failure as a static problem name, so
neither tool output nor exception text can reach a diagnostic.
"""

import dataclasses as dc
import os
import pathlib
import typing as typ

import cuprum
from cuprum.context import EnvMode

if typ.TYPE_CHECKING:
    from pathlib import Path

ERROR_LIMIT = 1024 * 1024
# Collectors only create randomly named private directories here.
_DEFAULT_STAGING = "/tmp"  # ruff: ignore[hardcoded-temp-file]


@dc.dataclass(frozen=True, slots=True)
class ToolCall:
    """Describe one trusted invocation, for example a scan of a staged lock.

    Attributes
    ----------
    label : str
        Fixed prefix for problem names. Never derive it from input.
    program : Path
        Operator-supplied executable.
    arguments : tuple[str, ...]
        Exact arguments. No shell interprets them.
    environment : tuple[tuple[str, str], ...]
        The complete environment. Nothing is inherited.
    directory : Path
        Working directory, which must hold nothing that the tool would read.
    timeout : float
        Seconds before the tool and its children are stopped.
    output_limit : int
        Largest accepted standard output in bytes. Standard error has a fixed
        limit of 1 MiB.
    """

    label: str
    program: Path
    arguments: tuple[str, ...]
    environment: tuple[tuple[str, str], ...]
    directory: Path
    timeout: float
    output_limit: int


def staging_directory(source: Path, label: str) -> Path | str:
    """Choose where to create temporary directories for one audited tree.

    The tempfile module would first write a probe file in each candidate, which
    could itself be inside the tree.

    Returns
    -------
    Path | str
        TMPDIR, or /tmp by default. A problem name, for example
        "temporary-in-source", if that location cannot be used.
    """
    named = pathlib.Path(os.environ.get("TMPDIR") or _DEFAULT_STAGING)
    try:
        staging = named.resolve(strict=True)
        is_inside = staging.is_relative_to(source.resolve(strict=True))
    except OSError:
        return f"{label}-setup-failed"
    return "temporary-in-source" if is_inside else staging


def _execute(call: ToolCall, stdout: Path, stderr: Path) -> bool:
    """Run the tool in its own process group and wait for it.

    Returns
    -------
    bool
        Whether the tool exited with status zero.
    """
    program = cuprum.Program(str(call.program))
    catalogue = cuprum.ProgramCatalogue.from_programs(program, name="evidence-tools")
    with cuprum.scoped(catalogue=catalogue):
        result = cuprum.sh.make(program)(*call.arguments).run_sync(
            context=cuprum.ExecutionContext(
                env=dict(call.environment),
                env_mode=EnvMode.REPLACE,
                cwd=call.directory,
                process_group=cuprum.ProcessGroupPolicy.OWN_GROUP,
            ),
            timeout=call.timeout,
            output=cuprum.RunOutputOptions(
                capture=False,
                stdout=cuprum.StdioTarget.path(stdout),
                stderr=cuprum.StdioTarget.path(stderr),
            ),
        )
    return result.ok


def run_tool(call: ToolCall, stdout: Path, stderr: Path) -> str | None:
    """Run a tool, for example returning "trivy-timeout" at its deadline.

    Parameters
    ----------
    call : ToolCall
        The complete invocation.
    stdout, stderr : Path
        Private files that receive the tool's output.

    Returns
    -------
    str | None
        A problem name, or None after a zero exit within both output limits.
        That does not show that the tool examined its input.

    Notes
    -----
    Output is measured after the run. Only the deadline limits how much a tool
    can write before then, so the host must supply any disk quota.
    """
    try:
        succeeded = _execute(call, stdout, stderr)
        excessive = (
            stdout.stat().st_size > call.output_limit
            or stderr.stat().st_size > ERROR_LIMIT
        )
    except TimeoutError:
        return f"{call.label}-timeout"
    except FileNotFoundError, PermissionError:
        return f"{call.label}-missing"
    except OSError:
        return f"{call.label}-failed"
    if excessive:
        return f"{call.label}-output-limit"
    return None if succeeded else f"{call.label}-failed"
