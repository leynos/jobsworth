"""Supply recording doubles, policy bytes and independent accounting for tests.

MemoryAuthority and the index and ledger bytes drive test_authority,
test_authority_bdd, test_authority_properties and test_authority_transaction.
The git helper builds objects for test_authority and test_authority_properties
and selects branches in test_policy_entrypoint. Both conftest and test_authority
use commit_changes to publish disposable revisions. The prefix_oracle predicts
read budgets for test_authority_model and test_authority_transaction.
"""

import dataclasses
from pathlib import Path

import pytest
from cuprum import ExecutionContext, scoped, sh
from cuprum.context import EnvMode

from jobsworth.authority import AuthorityError
from jobsworth.git_commands import CATALOGUE, GIT, GitSettings

OBJECT_CAP = 1 << 20
FIXTURES = Path(__file__).parent / "fixtures"
INDEX = (FIXTURES / "authority-index.toml").read_bytes()
LEDGER = (FIXTURES / "authority-empty.toml").read_bytes()


@dataclasses.dataclass(slots=True)
class MemoryAuthority:
    """Record immutable object reads independently of branch movement."""

    files: dict[str, bytes]
    commits: list[str] = dataclasses.field(default_factory=list)
    resolutions: int = 0
    commit: str = "a" * 40

    def resolve(self, ref: str) -> str:
        """Resolve once to an immutable witness.

        Returns
        -------
        str
        """
        if ref != "main":
            pytest.fail("unexpected fixture reference")
        self.resolutions += 1
        return self.commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read an object while checking the caller's remaining bound.

        Returns
        -------
        bytes

        Raises
        ------
        AuthorityError
        """
        self.commits.append(commit)
        if path not in self.files:
            raise AuthorityError("missing-blob")
        content = self.files[path]
        if len(content) > limit:
            raise AuthorityError("object-limit")
        return content


def git(repository: Path, *args: str, should_use_replacements: bool = False) -> str:
    """Run controlled fixture-only Git commands and return their output.

    Returns
    -------
    str
    """
    environment = dict(GitSettings().environment)
    if should_use_replacements:
        # Only the ordinary Git witness must observe the replacement ref.
        del environment["GIT_NO_REPLACE_OBJECTS"]
    with scoped(catalogue=CATALOGUE):
        result = sh.make(GIT)("-C", str(repository), *args).run_sync(
            context=ExecutionContext(
                env=environment,
                env_mode=EnvMode.REPLACE,
            ),
            timeout=10,
        )
    if not result.ok:
        pytest.fail("fixture Git failed")
    return (result.stdout or "").strip()


def commit_changes(repository: Path, message: str) -> None:
    """Commit fixture changes to make them available through Git objects."""
    git(repository, "add", ".")
    git(repository, "commit", "-qm", message)


def prefix_oracle(
    lengths: tuple[int, ...],
    total: int,
    missing: int | None,
    rejected: int | None = None,
) -> tuple[list[int], str | None]:
    """Predict read limits and the first rejection using independent prefixes.

    Returns
    -------
    The attempted limits and the first error code, if any.
    """
    limits = []
    for position, length in enumerate(lengths):
        available = total - sum(lengths[:position])
        if available <= 0:
            return limits, "snapshot-limit-or-cycle"
        limits.append(min(OBJECT_CAP, available))
        if position == missing:
            return limits, "missing-blob"
        if length > limits[-1]:
            return limits, "object-limit"
        if position == rejected:
            return limits, "decoder-rejection"
    return limits, None
