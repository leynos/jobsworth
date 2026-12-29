"""Collect bounded subprocess evidence for the local Git authority adapter.

GitCommands is the authority adapter's sole Git subprocess boundary. It uses
Cuprum and an isolated environment, excluding ambient Git configuration and
denying transport protocols before git_authority interprets the returned bytes.
"""

import dataclasses
import tempfile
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
            Policy or object evidence violates the required contract.
        """
        environment = {
            "PATH": "/usr/bin:/bin",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_ALLOW_PROTOCOL": "",
            "GIT_TERMINAL_PROMPT": "0",
            "LC_ALL": "C",
            "GIT_NO_LAZY_FETCH": "1",
        }
        if output is None:
            return self._metadata(*arguments)
        options = RunOutputOptions(
            capture=False,
            stdout=StdioTarget.path(output),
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
                    context=ExecutionContext(env=environment, env_mode=EnvMode.REPLACE),
                    timeout=15,
                    output=options,
                )
        except OSError, TimeoutError:
            raise AuthorityError("git-execution-failed") from None
        if not result.ok:
            raise AuthorityError("git-object-unavailable")
        return result.stdout or ""

    def _metadata(self, *arguments: str) -> str:
        """Collect one bounded textual plumbing result outside the repository.

        Returns
        -------
        str
            Decoded metadata after its byte count has been checked.

        Raises
        ------
        AuthorityError
            The metadata is excessive or cannot be decoded.
        """
        with tempfile.TemporaryDirectory(prefix="jobsworth-git-") as temporary:
            destination = Path(temporary) / "metadata"
            self.run(*arguments, output=destination)
            if destination.stat().st_size > METADATA_LIMIT:
                raise AuthorityError("metadata-limit")
            try:
                return destination.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                raise AuthorityError("invalid-git-metadata") from None
