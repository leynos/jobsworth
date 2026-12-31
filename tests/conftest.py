"""Configure property tests and share isolated policy sources.

Pytest loads this module before any test. It registers and loads the jobsworth
Hypothesis profile for the whole suite, which sets no deadline for a single
example. test_property_settings checks that profile.

The in-memory authority fixture records reads for test_authority,
test_authority_index and test_authority_transaction. The git_repository and
git_source fixtures supply a disposable object store and local reader for
test_authority and test_authority_properties. The committed_policy fixture
seeds a revision for test_authority and test_policy_entrypoint. The
cargo_metadata fixture supplies immutable bytes to the Cargo binding
scenarios and properties.
"""

import typing as typ

import hypothesis as hyp
import pytest
from fixtures.cargo_workspace import workspace_bytes

from jobsworth.git_authority import LocalGitAuthority
from tests import authority_support as support

if typ.TYPE_CHECKING:
    from pathlib import Path

# A busy host can stall any example, so elapsed time says nothing about the
# property. pytest-timeout still stops a test that hangs.
hyp.settings.register_profile("jobsworth", deadline=None)
hyp.settings.load_profile("jobsworth")


@pytest.fixture
def authority() -> support.MemoryAuthority:
    """Supply a valid authority with two independently retrieved ledgers.

    Returns
    -------
    support.MemoryAuthority
    """
    return support.MemoryAuthority({
        "index.toml": support.INDEX,
        "first.toml": support.LEDGER,
        "second.toml": support.LEDGER,
    })


@pytest.fixture
def git_repository(tmp_path: Path) -> Path:
    """Initialize an isolated Git repository with an inert commit identity.

    Returns
    -------
    Path
        An empty repository ready for fixture commits.
    """
    support.git(tmp_path, "init", "-q")
    support.git(tmp_path, "config", "user.name", "Fixture")
    support.git(tmp_path, "config", "user.email", "fixture@example.invalid")
    return tmp_path


@pytest.fixture
def git_source(git_repository: Path) -> LocalGitAuthority:
    """Bind the real adapter to the isolated repository.

    Returns
    -------
    LocalGitAuthority
        A reader sharing the fixture object store, including later commits.
    """
    return LocalGitAuthority(git_repository / ".git")


@pytest.fixture
def committed_policy(git_repository: Path, authority: support.MemoryAuthority) -> Path:
    """Commit a complete policy and a nested path for direct blob reads.

    Returns
    -------
    Path
        Repository containing the same policy files as the in-memory witness.
    """
    for name, content in authority.files.items():
        (git_repository / name).write_bytes(content)
    (git_repository / "nested").mkdir()
    (git_repository / "nested/ledger.toml").write_bytes(support.LEDGER)
    support.commit_changes(git_repository, "Initial policy")
    return git_repository


@pytest.fixture(scope="module")
def cargo_metadata() -> bytes:
    """Provide one immutable document for independent per-test decoding.

    Returns
    -------
    bytes
        A format 1 workspace with two sources for the same package version.
    """
    return workspace_bytes()
