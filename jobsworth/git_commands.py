"""Collect bounded subprocess evidence for the local Git authority adapter.

GitCommands is the authority adapter's sole Git subprocess boundary. It uses
Cuprum and an isolated environment, excluding ambient Git configuration and
denying transport protocols before git_authority interprets the returned bytes.
"""

import dataclasses
import io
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

GIT = Program("/usr/bin/git")
METADATA_LIMIT = 8192
CATALOGUE = ProgramCatalogue.from_programs(GIT, name="authority-objects")
GIT_ENVIRONMENT = {
    "PATH": "/usr/bin:/bin",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_ALLOW_PROTOCOL": "",
    "GIT_TERMINAL_PROMPT": "0",
    "LC_ALL": "C",
    "GIT_NO_LAZY_FETCH": "1",
}


class MetadataSink(io.StringIO):
    """Retain bounded metadata and drain excess chunks without keeping them."""

    is_exceeded: bool = False

    def write(self, text: str) -> int:
        """Append a bounded UTF-8 metadata chunk.

        Returns
        -------
        int
        """
        size = len(self.getvalue().encode()) + len(text.encode())
        self.is_exceeded = self.is_exceeded or size > METADATA_LIMIT
        return len(text) if self.is_exceeded else super().write(text)

    def validate_completion(self, *, is_successful: bool) -> None:
        """Reject incomplete output before publishing a command receipt.

        Raises
        ------
        AuthorityError
        """
        if self.is_exceeded:
            raise AuthorityError("metadata-limit")
        if not is_successful:
            raise AuthorityError("git-object-unavailable")


@dataclasses.dataclass(frozen=True, slots=True)
class GitCommands:
    """Run the object adapter's fixed Git commands against one local store."""

    git_dir: Path

    def run(self, *arguments: str, output: Path | None = None) -> str:
        """Run fixed Git plumbing with ambient configuration excluded.

        Returns
        -------
        str

        Raises
        ------
        AuthorityError
        """
        sink = MetadataSink()
        options = RunOutputOptions(
            capture=False,
            echo_stdout=output is None,
            max_echo_line_bytes=None,
            stdout=None if output is None else StdioTarget.path(output),
            stderr=StdioTarget.path(Path("/dev/null")),
        )
        try:
            with scoped(catalogue=CATALOGUE):
                result = sh.make(GIT)(
                    "--no-pager",
                    "--no-optional-locks",
                    "--git-dir",
                    str(self.git_dir.resolve()),
                    "-c",
                    "core.hooksPath=/dev/null",
                    *arguments,
                ).run_sync(
                    context=ExecutionContext(
                        env=GIT_ENVIRONMENT,
                        env_mode=EnvMode.REPLACE,
                        stdout_sink=sink,
                        errors="strict",
                    ),
                    timeout=15,
                    output=options,
                )
        except UnicodeDecodeError:
            raise AuthorityError("invalid-git-metadata") from None
        except OSError:
            code = "metadata-limit" if sink.is_exceeded else "git-execution-failed"
            raise AuthorityError(code) from None
        sink.validate_completion(is_successful=result.ok)
        return sink.getvalue()
