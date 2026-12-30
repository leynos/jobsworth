"""Build disposable authority evidence for policy interaction tests.

The fixture executes only Git plumbing and never scans or executes policy data.
"""

import dataclasses
import datetime as dt
import typing as typ

from tests.test_policy_access_support import traced_acquisition

if typ.TYPE_CHECKING:
    from pathlib import Path

import cuprum

from jobsworth.authority_modes import (
    AuthorityRequest,
    AuthoritySelection,
)
from jobsworth.cache_files import ProofCache
from jobsworth.git_authority import LocalGitAuthority
from jobsworth.git_commands import CATALOGUE, GIT
from jobsworth.lifecycle import LifecycleTimes, evaluate_lifecycle
from jobsworth.policy import Ledger
from jobsworth.policy_authority import snapshot_guardrails
from jobsworth.policy_composition import CompositionContext, Guardrails, compose_policy
from jobsworth.policy_scopes import ScopeContext
from jobsworth.toml_adapter import decode_document

IDENTITY = "github.com/example/policy"
INDEX = "index.toml"
EXPIRY = dt.datetime(2026, 1, 3, tzinfo=dt.UTC)
CONTEXT = ScopeContext(
    "github.com/example/product", ".", "github-actions-v1", "github.com/example/product"
)
HEADER = (
    'schema_version = 1\ndocument_type = "central-exceptions"\nnamespace = "central"\n'
)
INDEX_TEXT = """schema_version = 1
namespace = "central"
exception_files = ["grants.toml"]
[groups]
products = ["github.com/example/product"]
[guardrails]
allow_local_exceptions = true
max_exception_days = 7
max_local_exception_days = 3
"""
GRANT = """[[exceptions]]
id = "FIRST"
state = "active"
category = "misconfiguration"
owner = "team:fixture"
reviewed_by = "team:fixture"
issue = "https://example.invalid/fixture"
rationale = "Synthetic integration witness"
removal_criteria = "Fixture deletion or exact expiry"
created_at = "2026-01-01T00:00:00Z"
reviewed_at = "2026-01-02T00:00:00Z"
expires_at = "2026-01-03T00:00:00Z"
[exceptions.scope]
kind = "global"
[exceptions.match]
identifier = "checkov:CKV_GHA_2"
[exceptions.match.subject]
type = "file"
path = ".github/workflows/test.yml"
content_digest = "sha256:DIGEST"
""".replace("DIGEST", "0" * 64)


def git(repository: Path, *arguments: str) -> str:
    """Run fixed fixture Git commands, for example ``git(repo, 'status')``.

    Returns
    -------
    str
        Captured standard output from a successful Git invocation.
    """
    with cuprum.scoped(catalogue=CATALOGUE):
        result = cuprum.sh.make(GIT)(*arguments).run_sync(
            context=cuprum.ExecutionContext(cwd=repository), timeout=15
        )
    assert result.ok, "Disposable fixture Git operation must succeed"
    return result.stdout or ""


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyFixture:
    """A disposable authority repository and independently stored cache."""

    repository: Path
    cache: ProofCache
    source: LocalGitAuthority

    def commit(self, *, first: bool, allow_local: bool = True) -> str:
        """Publish two overlapping grants or remove only FIRST.

        Returns
        -------
        str
            Exact commit ID of the new authority revision.
        """
        policy_index = INDEX_TEXT.replace(
            "allow_local_exceptions = true",
            f"allow_local_exceptions = {str(allow_local).lower()}",
        )
        (self.repository / INDEX).write_text(policy_index, encoding="utf-8")
        grants = (GRANT if first else "") + GRANT.replace(
            'id = "FIRST"', 'id = "SECOND"'
        )
        (self.repository / "grants.toml").write_text(HEADER + grants, encoding="utf-8")
        return self.publish()

    def committed_bytes(self, revision: str, path: str) -> bytes:
        """Read a fixture document at a fixed commit independently of the source.

        Returns
        -------
        bytes
            Exact UTF-8 bytes of the fixture, for example the grants ledger.
        """
        return git(self.repository, "show", f"{revision}:{path}").encode()

    def publish(self) -> str:
        """Commit current fixture documents under an explicit test identity.

        Returns
        -------
        str
            Immutable commit binding both the index and its referenced ledger.
        """
        git(self.repository, "add", "--", INDEX, "grants.toml")
        git(
            self.repository,
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            "policy fixture",
        )
        return self.source.resolve("main")


def authority_fixture(root: Path) -> PolicyFixture:
    """Create a real Git repository with an explicit initial branch.

    Returns
    -------
    PolicyFixture
        Adapters rooted in the test's temporary directory.
    """
    repository = root / "authority"
    repository.mkdir()
    git(repository, "init", "-b", "main")
    (repository / INDEX).write_text(INDEX_TEXT, encoding="utf-8")
    return PolicyFixture(
        repository, ProofCache(root / "cache"), LocalGitAuthority(repository / ".git")
    )


def local_ledger(withdrawal: str = "") -> Ledger:
    """Decode an explicit local grant with an optional named withdrawal.

    Returns
    -------
    Ledger
        A local ledger whose grant remains independent of central mode.
    """
    text = HEADER.replace('"central-exceptions"', '"local-exceptions"').replace(
        'namespace = "central"', 'namespace = "local"'
    )
    if withdrawal:
        text += f'withdrawals = ["{withdrawal}"]\n'
    text += GRANT.replace(
        'kind = "global"',
        'kind = "local"\ntarget_paths = ["."]\nprofiles = ["github-actions-v1"]',
    )
    ledger = decode_document(text)
    assert isinstance(ledger, Ledger), "Fixture decoder must return a typed ledger"
    return ledger


def acquire(fixture: PolicyFixture, mode: str, ref: str) -> AuthoritySelection:
    """Invoke the trust-mode API with one exact authority identity.

    Returns
    -------
    AuthoritySelection
        Selected policy and explicit mode provenance.
    """
    return traced_acquisition(
        AuthorityRequest(mode, IDENTITY, ref, INDEX), fixture.source, fixture
    )


def decisions(
    selection: AuthoritySelection, local: tuple[Ledger, ...], instant: dt.datetime
) -> dict[str, tuple[tuple[str, ...], tuple[str, ...]]]:
    """Evaluate actual selected document bytes through public policy stages.

    Returns
    -------
    dict
        Qualified grant IDs mapped to composition and lifecycle reasons.
    """
    snapshot = selection.snapshot
    central = []
    if snapshot is not None:
        for document in snapshot.documents:
            if document.path != INDEX:
                ledger = decode_document(document.content.decode("utf-8"))
                assert isinstance(ledger, Ledger), (
                    "Snapshot bytes must decode to ledger"
                )
                central.append(ledger)
    groups = () if snapshot is None else snapshot.groups
    guardrails = (
        Guardrails(allow_local_exceptions=selection.mode == "local-only")
        if snapshot is None
        else snapshot_guardrails(snapshot)
    )
    context = CompositionContext(CONTEXT, groups, guardrails)
    result = compose_policy(tuple(central), local, context)
    facts = {}
    for entry in result.entries:
        grant = entry.grant
        times = LifecycleTimes(
            grant.state,
            dt.datetime.fromisoformat(grant.created_at),
            dt.datetime.fromisoformat(grant.reviewed_at),
            dt.datetime.fromisoformat(grant.expires_at),
        )
        facts[entry.qualified_id] = (
            entry.reasons,
            evaluate_lifecycle(times, instant).reasons,
        )
    return facts


@dataclasses.dataclass(slots=True)
class MovingAuthority:
    """Publish B after resolving A while retaining immutable A reads."""

    fixture: PolicyFixture
    moved: bool = False
    resolutions: int = 0
    object_reads: int = 0

    def resolve(self, ref: str) -> str:
        """Resolve once before concurrent publication.

        Returns
        -------
        str
            Exact authority commit at this resolution.
        """
        self.resolutions += 1
        return self.fixture.source.resolve(ref)

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Publish B just before the first A document read.

        Returns
        -------
        bytes
            Original bytes from the already selected immutable commit.
        """
        if not self.moved:
            self.fixture.commit(first=False, allow_local=False)
            self.moved = True
        return self.fixture.source.read_blob(commit, path, limit)

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Read exact membership evidence for the selected commit.

        Returns
        -------
        tuple[str, bytes]
            Object type and exact original bytes.
        """
        self.object_reads += 1
        return self.fixture.source.read_object(object_id, limit)


def active_fixture(root: Path) -> PolicyFixture:
    """Publish the shared two-grant authority before an interaction.

    Returns
    -------
    PolicyFixture
        A committed authority whose cache is initially empty.
    """
    fixture = authority_fixture(root)
    fixture.commit(first=True)
    return fixture


def retained_pin(
    fixture: PolicyFixture, original: AuthoritySelection
) -> AuthoritySelection:
    """Select the original commit and check its complete immutable evidence.

    Returns
    -------
    AuthoritySelection
        A historical pin preserving bytes with explicit revocation uncertainty.
    """
    snapshot = original.snapshot
    assert snapshot is not None, "Pin witness needs an acquired snapshot"
    pinned = acquire(fixture, "pinned", snapshot.commit)
    assert pinned.snapshot == snapshot, "Pin must retain original bytes and commit"
    assert pinned.revocation_unchecked, "Pin must disclose unobserved revocation"
    return pinned


def acquire_committed(fixture: PolicyFixture, commit: str) -> AuthoritySelection:
    """Select the live branch and bind its complete evidence to a known commit.

    Returns
    -------
    AuthoritySelection
        A complete live snapshot corresponding to the published fixture revision.
    """
    selected = acquire(fixture, "live", "main")
    assert selected.snapshot is not None, "Live evidence must be complete"
    assert selected.snapshot.commit == commit, "Live must bind expected commit"
    return selected
