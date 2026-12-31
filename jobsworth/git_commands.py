"""Collect bounded subprocess evidence for the local Git authority adapter.

GitCommands is the authority adapter's sole Git subprocess boundary. It uses
Cuprum and an isolated environment, excluding ambient Git configuration and
denying transport protocols before git_authority interprets the returned bytes.
"""

import dataclasses
import io
import logging
import tempfile
import time
import typing as typ
from contextlib import suppress
from pathlib import Path

from cuprum import (
    ExecutionContext,
    Program,
    ProgramCatalogue,
    RunOutputOptions,
    StdioTarget,
    scoped,
    sh,
)
from cuprum.context import EnvMode

from jobsworth.authority_types import AuthorityError

if typ.TYPE_CHECKING:
    import collections.abc as cabc

METADATA_LIMIT = 8192


@dataclasses.dataclass(frozen=True, slots=True)
class GitSettings:
    """Trusted command configuration; never populate this from policy data."""

    program: Program = dataclasses.field(
        default_factory=lambda: Program("/usr/bin/git")
    )
    timeout: int = 15
    environment: tuple[tuple[str, str], ...] = (
        ("PATH", "/usr/bin:/bin"),
        ("GIT_CONFIG_NOSYSTEM", "1"),
        ("GIT_CONFIG_GLOBAL", "/dev/null"),
        ("GIT_NO_REPLACE_OBJECTS", "1"),
        ("GIT_ALLOW_PROTOCOL", ""),
        ("GIT_TERMINAL_PROMPT", "0"),
        ("LC_ALL", "C"),
        ("GIT_NO_LAZY_FETCH", "1"),
    )


# Existing fixture clients use these exports to build disposable repositories.
GIT = GitSettings().program
CATALOGUE = ProgramCatalogue.from_programs(GIT, name="authority-objects")


class MetadataSink(io.StringIO):
    """Retain bounded metadata and drain excess chunks without keeping them."""

    is_exceeded: bool = False

    def write(self, text: str) -> int:
        """Append a bounded UTF-8 metadata chunk.

        Parameters
        ----------
        text : str
            Next decoded chunk from the metadata stream.

        Returns
        -------
        int
            Characters consumed, including any discarded after overflow.
        """
        size = len(self.getvalue().encode()) + len(text.encode())
        self.is_exceeded = self.is_exceeded or size > METADATA_LIMIT
        return len(text) if self.is_exceeded else super().write(text)


@dataclasses.dataclass(frozen=True, slots=True)
class GitInvocation:
    """A fixed plumbing operation with an explicit destination and sink."""

    settings: GitSettings
    arguments: tuple[str, ...]
    sink: MetadataSink
    output: Path | None


def git_output(output: Path | None) -> RunOutputOptions:
    """Discard diagnostics even when raw object output goes to a private file.

    Returns
    -------
    RunOutputOptions
        A metadata stream for None or an explicit object destination.
    """
    return RunOutputOptions(
        capture=False,
        echo_stdout=output is None,
        max_echo_line_bytes=None,
        stdout=None if output is None else StdioTarget.path(output),
        stderr=StdioTarget.path(Path("/dev/null")),
    )


def execute_git(invocation: GitInvocation) -> bool:
    """Execute one invocation, for example a bounded metadata query.

    Parameters
    ----------
    invocation : GitInvocation
        Trusted arguments, isolated settings, sink and output path.

    Returns
    -------
    bool
        Whether Git exited successfully.

    Notes
    -----
    Execution and decoding errors propagate to the invocation helper for
    translation into static authority diagnostics.
    """
    settings = invocation.settings
    options = git_output(invocation.output)
    catalogue = ProgramCatalogue.from_programs(
        settings.program, name="authority-objects"
    )
    with scoped(catalogue=catalogue):
        result = sh.make(settings.program)(*invocation.arguments).run_sync(
            context=ExecutionContext(
                env=dict(settings.environment),
                env_mode=EnvMode.REPLACE,
                stdout_sink=invocation.sink,
                errors="strict",
            ),
            timeout=settings.timeout,
            output=options,
        )
    return result.ok


def _execution_code(error: OSError, settings: GitSettings) -> str:
    """Distinguish a missing executable from other missing files.

    Returns
    -------
    str
        A static category, for example git-timeout for an expired command.
    """
    match error:
        case TimeoutError():
            return "git-timeout"
        case FileNotFoundError(filename=path) if path == str(settings.program):
            return "git-executable-missing"
        case _:
            return "git-execution-failed"


@dataclasses.dataclass(frozen=True, slots=True)
class GitCommands:
    """Run the object adapter's fixed Git commands against one local store."""

    git_dir: Path
    settings: GitSettings = dataclasses.field(default_factory=GitSettings)
    execute: cabc.Callable[[GitInvocation], bool] = execute_git

    def capture(self, kind: str, object_id: str, size: int) -> bytes:
        """Capture preflighted object bytes in a private temporary directory.

        Parameters
        ----------
        kind : str
            Git type verified before capture, for example blob.
        object_id : str
            Full identifier of the selected Git object.
        size : int
            Exact preflighted size in bytes.

        Returns
        -------
        bytes
            Unchanged bytes of the requested object.

        Raises
        ------
        AuthorityError
            Capture failed or the size disagrees with immutable metadata.
        """
        started = time.monotonic()
        try:
            with tempfile.TemporaryDirectory(prefix="jobsworth-policy-") as temporary:
                destination = Path(temporary) / "object"
                _invoke(
                    self, ("cat-file", kind, object_id), MetadataSink(), destination
                )
                if destination.stat().st_size != size:
                    _log_operation(
                        self.settings, "cat-file", started, "object-size-mismatch"
                    )
                    raise AuthorityError("object-size-mismatch")
                content = destination.read_bytes()
        except OSError:
            _log_operation(self.settings, "cat-file", started, "git-execution-failed")
            raise AuthorityError("git-execution-failed") from None
        _log_operation(self.settings, "cat-file", started, "success")
        return content

    def run(self, *arguments: str) -> str:
        """Query bounded metadata, for example an object size.

        Parameters
        ----------
        *arguments : str
            Trusted plumbing command and its individual arguments.

        Returns
        -------
        str
            Complete metadata text.

        Notes
        -----
        A failed command or excessive metadata raises AuthorityError.
        """
        sink = MetadataSink()
        _invoke(self, arguments, sink, None)
        return sink.getvalue()


def _argv(git_dir: Path, arguments: tuple[str, ...]) -> tuple[str, ...]:
    """Bind plumbing arguments to the local object store.

    Returns
    -------
    tuple[str, ...]
        Fixed flags followed by the command, for example rev-parse.
    """
    return (
        "--no-pager",
        "--no-optional-locks",
        "--git-dir",
        str(git_dir.resolve()),
        "-c",
        "core.hooksPath=/dev/null",
        *arguments,
    )


def _log_operation(
    settings: GitSettings, operation: str, started: float, code: str
) -> None:
    """Log a fixed category, for example object-size-mismatch, without argv."""
    label = operation if operation in {"rev-parse", "ls-tree", "cat-file"} else "other"
    # A broken log handler must not change the result of a Git operation.
    with suppress(Exception):
        logging.getLogger(__name__).debug(
            "Authority Git operation succeeded"
            if code == "success"
            else "Authority Git operation failed",
            extra={
                "operation": label,
                "category": code,
                "elapsed_s": time.monotonic() - started,
                "timeout_s": settings.timeout,
            },
        )


def _invoke(
    commands: GitCommands,
    arguments: tuple[str, ...],
    sink: MetadataSink,
    destination: Path | None,
) -> None:
    """Run a query or capture and record only static failure categories.

    Raises
    ------
    AuthorityError
        For example, an oversized reply takes precedence over Git failure.
    """
    started = time.monotonic()
    operation = arguments[0] if arguments else "other"
    try:
        argv = _argv(commands.git_dir, arguments)
        successful = commands.execute(
            GitInvocation(commands.settings, argv, sink, destination)
        )
    except UnicodeDecodeError:
        code = "invalid-git-metadata"
    except OSError as error:
        code = (
            "metadata-limit"
            if sink.is_exceeded
            else _execution_code(error, commands.settings)
        )
    else:
        if successful and not sink.is_exceeded:
            if destination is None:
                _log_operation(commands.settings, operation, started, "success")
            return
        code = "metadata-limit" if sink.is_exceeded else "git-object-unavailable"
    _log_operation(commands.settings, operation, started, code)
    raise AuthorityError(code) from None
