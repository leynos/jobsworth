"""Qualify cache membership against actual local Git objects."""

import typing as typ

if typ.TYPE_CHECKING:
    from pathlib import Path

from cuprum import ExecutionContext, scoped, sh
from test_authority_modes import Source

from jobsworth.authority_modes import AuthorityRequest
from jobsworth.authority_wiring import acquire_authority
from jobsworth.cache_files import ProofCache
from jobsworth.git_authority import LocalGitAuthority
from jobsworth.git_commands import CATALOGUE, GIT


def test_local_git_modes_and_cached_pin(tmp_path: Path) -> None:
    """A pinned cache remains replayable when its source is unavailable."""
    repository = tmp_path / "authority"
    repository.mkdir()
    witness = Source()
    for path in ("index.toml", "ledger.toml"):
        (repository / path).write_bytes(
            witness.read_blob(witness.proof.commit, path, 1048576)
        )
    with scoped(catalogue=CATALOGUE):
        for arguments in (
            ("init", "-b", "main"),
            ("add", "--", "index.toml", "ledger.toml"),
            (
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "commit",
                "-m",
                "fixture",
            ),
        ):
            result = sh.make(GIT)(*arguments).run_sync(
                context=ExecutionContext(cwd=repository), timeout=15
            )
            assert result.ok, "Fixture Git operation must succeed"
    cache = ProofCache(tmp_path / "cache")
    assert not cache.root.exists(), "Constructor performs no filesystem effects"
    source = LocalGitAuthority(repository / ".git")
    live = acquire_authority(
        AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
        source,
        cache,
    )
    assert live.snapshot is not None, "Live snapshot must be complete"
    assert len(live.snapshot.documents) == 2, "Every indexed ledger must be retained"
    unavailable = LocalGitAuthority(tmp_path / "absent")
    pinned = acquire_authority(
        AuthorityRequest(
            "pinned", "github.com/example/policy", live.snapshot.commit, "index.toml"
        ),
        unavailable,
        cache,
    )
    assert pinned.snapshot == live.snapshot, "Exact cached pin"
    assert pinned.revocation_unchecked, "Pinned mode must disclose delayed revocation"

    _change_authority(repository)
    newer = acquire_authority(
        AuthorityRequest("live", "github.com/example/policy", "main", "index.toml"),
        source,
        cache,
    )
    assert newer.snapshot is not None, "Moved authority must remain valid"
    assert newer.snapshot.commit != live.snapshot.commit, (
        "Live must observe branch movement"
    )
    old = acquire_authority(
        AuthorityRequest(
            "pinned", "github.com/example/policy", live.snapshot.commit, "index.toml"
        ),
        unavailable,
        cache,
    )
    assert old.snapshot == live.snapshot, "Pin survives branch movement"


def _change_authority(repository: Path) -> None:
    """Publish a changed draft policy in the disposable Git authority."""
    ledger_path = repository / "ledger.toml"
    ledger_path.write_bytes(
        ledger_path.read_bytes().replace(b"Synthetic witness", b"Changed witness")
    )
    with scoped(catalogue=CATALOGUE):
        changed = sh.make(GIT)(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-am",
            "change authority",
        ).run_sync(context=ExecutionContext(cwd=repository), timeout=15)
        assert changed.ok, "Changed authority fixture must commit"
