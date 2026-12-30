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

    def validate_completion(self, *, is_successful: bool) -> None:
        """Reject incomplete output before publishing a command receipt.

        Parameters
        ----------
        is_successful : bool
            Whether the Git invocation succeeded.

        Raises
        ------
        AuthorityError
            Metadata exceeded its bound or the command failed.
        """
        if self.is_exceeded:
            raise AuthorityError("metadata-limit")
        if not is_successful:
            raise AuthorityError("git-object-unavailable")


@dataclasses.dataclass(frozen=True, slots=True)
class GitInvocation:
    """A fixed plumbing operation with an explicit destination and sink."""

    settings: GitSettings
    arguments: tuple[str, ...]
    sink: MetadataSink
    output: Path | None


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
    Execution and decoding errors propagate to GitCommands.run for
    translation into static authority diagnostics.
    """
    settings = invocation.settings
    output = invocation.output
    options = RunOutputOptions(
        capture=False,
        echo_stdout=output is None,
        max_echo_line_bytes=None,
        stdout=None if output is None else StdioTarget.path(output),
        stderr=StdioTarget.path(Path("/dev/null")),
    )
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

    def _log_failure(self, operation: str, started: float, code: str) -> None:
        """Log a fixed category, for example object-size-mismatch, without argv."""
        label = (
            operation if operation in {"rev-parse", "ls-tree", "cat-file"} else "other"
        )
        logging.getLogger(__name__).debug(
            "Authority Git operation failed",
            extra={
                "operation": label,
                "category": code,
                "elapsed_s": time.monotonic() - started,
                "timeout_s": self.settings.timeout,
            },
        )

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
                self.run("cat-file", kind, object_id, output=destination)
                if destination.stat().st_size != size:
                    self._log_failure("cat-file", started, "object-size-mismatch")
                    raise AuthorityError("object-size-mismatch")
                return destination.read_bytes()
        except OSError:
            self._log_failure("cat-file", started, "git-execution-failed")
            raise AuthorityError("git-execution-failed") from None

    def run(self, *arguments: str, output: Path | None = None) -> str:
        """Run fixed Git plumbing with ambient configuration excluded.

        Parameters
        ----------
        *arguments : str
            Trusted plumbing command and its individual arguments.
        output : Path | None
            Private file for raw bytes, or None for metadata.

        Returns
        -------
        str
            Bounded metadata text, empty for redirected output.

        Raises
        ------
        AuthorityError
            The command failed or returned invalid or excessive metadata.
        """
        started = time.monotonic()
        operation = arguments[0] if arguments else "other"
        sink = MetadataSink()
        try:
            argv = (
                "--no-pager",
                "--no-optional-locks",
                "--git-dir",
                str(self.git_dir.resolve()),
                "-c",
                "core.hooksPath=/dev/null",
                *arguments,
            )
            successful = self.execute(GitInvocation(self.settings, argv, sink, output))
        except UnicodeDecodeError:
            self._log_failure(operation, started, "invalid-git-metadata")
            raise AuthorityError("invalid-git-metadata") from None
        except OSError as error:
            code = (
                "metadata-limit"
                if sink.is_exceeded
                else _execution_code(error, self.settings)
            )
            self._log_failure(operation, started, code)
            raise AuthorityError(code) from None
        try:
            sink.validate_completion(is_successful=successful)
        except AuthorityError as error:
            self._log_failure(operation, started, str(error))
            raise
        return sink.getvalue()
