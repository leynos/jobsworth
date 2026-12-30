"""Replay a moving Git authority through verified TLS on loopback.

Use real loose Git objects and a temporary certificate authority. Only the
TCP destination port changes. The TLS hostname, HTTP parser, object decoder,
proof verification and file cache are the installed application boundaries.
"""

import dataclasses
import socket
import ssl
import threading
import typing as typ
from pathlib import Path
from unittest import mock
from wsgiref.simple_server import make_server

import pytest
import trustme
from authority_support import commit_changes, git
from pytest_bdd import given as given_step
from pytest_bdd import scenario, then, when
from test_https_authority import LIVE
from test_policy_cache import make_cache

from jobsworth.authority import acquire_snapshot
from jobsworth.authority_modes import AuthoritySelection
from jobsworth.authority_wiring import ProofCache
from jobsworth.https_authority import HttpsAuthority
from tests.guide_examples import run_example

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from wsgiref.types import StartResponse, WSGIEnvironment

from jobsworth.authority_types import AuthoritySnapshot
from jobsworth.git_authority import LocalGitAuthority

_BRANCH = "/org/policy.git/refs/heads/main"


@dataclasses.dataclass(slots=True)
class Origin:
    """Hold only disposable branch replies and allowlisted Git objects."""

    authority: HttpsAuthority
    paths: list[str] = dataclasses.field(default_factory=list)
    heads: list[bytes] = dataclasses.field(default_factory=list)
    pending_head: bytes | None = None
    objects: dict[str, bytes] = dataclasses.field(default_factory=dict)

    def publish(self, repository: Path) -> str:
        """Queue the next branch reply with its immutable object witnesses.

        Returns
        -------
        str
            The commit selected by the next live request.
        """
        commit = git(repository, "rev-parse", "HEAD")
        self.heads.append(f"{commit}\n".encode())
        for entry in ("", ":", ":index.toml", ":first.toml", ":second.toml"):
            oid = git(repository, "rev-parse", f"{commit}{entry}")
            relative = f"objects/{oid[:2]}/{oid[2:]}"
            self.objects[f"/org/policy.git/{relative}"] = (
                repository / ".git" / relative
            ).read_bytes()
        return commit

    def respond(self, env: WSGIEnvironment, start: StartResponse) -> list[bytes]:
        """Serve the next branch value or an allowlisted Git object.

        Returns
        -------
        list[bytes]
            A single HTTP response body.
        """
        path = env["PATH_INFO"]
        self.paths.append(path)
        data = self.objects.get(path)
        if data is not None and self.pending_head is not None:
            # Move only after the client has resolved the old branch tip.
            self.heads[:] = [self.pending_head]
            self.pending_head = None
        if path == _BRANCH and self.heads:
            data = self.heads.pop(0)
        if data is None or env["HTTP_HOST"] != "git.example.org":
            start("503 Unavailable", [("Content-Length", "0")])
            return [b""]
        start("200 OK", [("Content-Length", str(len(data)))])
        return [data]


@pytest.fixture
def tls_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> cabc.Iterator[Origin]:
    """Listen on loopback with an ephemeral test certificate.

    Yields
    ------
    Origin
        A real TLS origin scoped to this test.
    """
    ca = trustme.CA()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ca.issue_cert("git.example.org").configure_cert(context)
    bundle = tmp_path / "roots.pem"
    ca.cert_pem.write_to_path(str(bundle))
    origin = Origin(HttpsAuthority(LIVE.authority, "127.0.0.1", bundle))
    connect = socket.socket.connect
    with make_server("127.0.0.1", 0, origin.respond) as server:
        server.socket = context.wrap_socket(server.socket, server_side=True)

        def redirect(peer: socket.socket, address: tuple[str, int]) -> None:
            """Check the production destination before using the fixture port."""
            assert address == ("127.0.0.1", 443), "Unexpected destination"
            connect(peer, ("127.0.0.1", server.server_port))

        monkeypatch.setattr(socket.socket, "connect", redirect)
        thread = threading.Thread(target=server.serve_forever, args=(0.02,))
        thread.start()
        try:
            yield origin
        finally:
            server.shutdown()
            thread.join()


@scenario(
    "features/https_authority.feature",
    "A live authority moves and then becomes unavailable",
)
def test_tls_movement() -> None:
    """Compare two HTTPS selections to independent local Git snapshots."""


@given_step(
    "a verified TLS origin with two successive Git revisions",
    target_fixture="revisions",
)
def publish_revisions(
    tls_origin: Origin, committed_policy: Path, git_source: LocalGitAuthority
) -> tuple[AuthoritySnapshot, AuthoritySnapshot]:
    """Bind the origin to two independently committed generations.

    Returns
    -------
    tuple[AuthoritySnapshot, AuthoritySnapshot]
        Local snapshots at the original and revised commits.
    """
    first = tls_origin.publish(committed_policy)
    index = committed_policy / LIVE.index
    index.write_bytes(index.read_bytes() + b"\n# second generation\n")
    commit_changes(committed_policy, "Move authority")
    second = tls_origin.publish(committed_policy)
    assert first != second, "The fixture must move"
    return (
        acquire_snapshot(git_source, first, LIVE.index),
        acquire_snapshot(git_source, second, LIVE.index),
    )


@pytest.fixture
def https_cache(tmp_path: Path) -> ProofCache:
    """Provide one cache shared by the live and offline steps.

    Returns
    -------
    ProofCache
        File-backed cache with no pre-existing entries.
    """
    return make_cache(tmp_path)


@when("the runner acquires both revisions over HTTPS", target_fixture="selections")
def acquire_revisions(
    tls_origin: Origin, https_cache: ProofCache
) -> list[AuthoritySelection]:
    """Run two fresh commands with a common cache.

    Returns
    -------
    list[AuthoritySelection]
        The live results in acquisition order.
    """
    return [tls_origin.authority.acquire(LIVE, https_cache) for _ in range(2)]


@then("each selection matches its local Git snapshot")
def compare_snapshots(
    revisions: tuple[AuthoritySnapshot, AuthoritySnapshot],
    selections: list[AuthoritySelection],
) -> None:
    """Compare complete selected bytes, provenance and document order."""
    for expected, selected in zip(revisions, selections, strict=True):
        assert selected.snapshot == expected, "HTTPS and local Git disagree"
        assert selected.cache == "published", "Did not publish new evidence"


@then("a live outage refuses both cached revisions")
def refuse_outage(tls_origin: Origin, https_cache: ProofCache) -> None:
    """No branch reply remains, even though both commits are cached."""
    failed = tls_origin.authority.acquire(LIVE, https_cache)
    assert failed.snapshot is None, "A stale live cache leaked policy"
    assert failed.diagnostic == "https-response", "Expected an unavailable branch"
    assert tls_origin.paths.count(_BRANCH) == 3, "Resolve once per live acquisition"


@then("the earlier explicit pin remains usable offline with delayed revocation")
def replay_pin(
    tls_origin: Origin,
    https_cache: ProofCache,
    revisions: tuple[AuthoritySnapshot, AuthoritySnapshot],
) -> None:
    """Replay the first generation without an HTTP request."""
    first = revisions[0].commit
    tls_origin.paths.clear()
    pin = dataclasses.replace(LIVE, mode="pinned", ref=first)
    replay = tls_origin.authority.acquire(pin, https_cache)
    assert replay.commit == first, "A pinned acquisition followed the branch"
    assert replay.revocation_unchecked, "Pin omitted delayed revocation"
    assert not tls_origin.paths, "Cached pin contacted the origin"


def test_rejected_peer(tls_origin: Origin, tmp_path: Path) -> None:
    """A trusted CA does not permit a different hostname."""
    alternate = "other.example.org/org/policy"
    origin = dataclasses.replace(tls_origin.authority, authority=alternate)
    request = dataclasses.replace(LIVE, authority=alternate)
    refused = origin.acquire(request, make_cache(tmp_path))
    assert refused.diagnostic == "https-exchange", "TLS rejection was lost"
    assert not tls_origin.paths, "Policy sent before authenticating the peer"


def test_removal_during_selection(
    tls_origin: Origin,
    committed_policy: Path,
    git_source: LocalGitAuthority,
    tmp_path: Path,
) -> None:
    """A moving branch cannot mix generations or conceal a removed ledger."""
    cache = make_cache(tmp_path)
    before = tls_origin.publish(committed_policy)
    index = committed_policy / LIVE.index
    index.write_bytes(index.read_bytes().replace(b', "second.toml"', b""))
    commit_changes(committed_policy, "Remove the second ledger from policy")
    after = tls_origin.publish(committed_policy)
    tls_origin.pending_head = tls_origin.heads.pop()

    original = tls_origin.authority.acquire(LIVE, cache)
    assert tls_origin.pending_head is None, "No movement during acquisition"
    assert tls_origin.paths.count(_BRANCH) == 1, "The selection resolved twice"
    assert original.snapshot is not None, "Original selection was incomplete"
    assert original.snapshot == acquire_snapshot(git_source, before, LIVE.index), (
        "The first selection must retain the resolved generation"
    )
    assert len(original.snapshot.documents) == 3, "Expected both ledgers"

    current = tls_origin.authority.acquire(LIVE, cache)
    assert tls_origin.paths.count(_BRANCH) == 2, "Live replay skipped resolution"
    assert current.snapshot is not None, "Revised selection was incomplete"
    assert current.snapshot == acquire_snapshot(git_source, after, LIVE.index), (
        "The next selection must observe the new generation"
    )
    assert len(current.snapshot.documents) == 2, "Removed ledger was retained"


def test_published_origin(
    tmp_path: Path, tls_origin: Origin, committed_policy: Path
) -> None:
    """The published program selects the served commit through a private cache."""
    revision = tls_origin.publish(committed_policy)
    with (
        mock.patch(
            "jobsworth.https_authority.HttpsAuthority",
            return_value=tls_origin.authority,
        ) as constructor,
        mock.patch(
            "jobsworth.authority_wiring.ProofCache", return_value=make_cache(tmp_path)
        ),
    ):
        module = run_example(tmp_path, "https-authority")
    constructor.assert_called_once_with("git.example.org/org/policy", "192.0.2.1")
    assert module.selection.commit == revision, "The guide selected a different commit"
    assert module.selection.cache == "published", "The guide did not publish the proof"
