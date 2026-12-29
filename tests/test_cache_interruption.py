"""Preserve interruption when publication has already replaced a cache entry."""

import typing as typ

import pytest
from test_authority_modes import _authority

from jobsworth import cache_files
from jobsworth.cache_files import ProofCache

if typ.TYPE_CHECKING:
    from pathlib import Path


def test_interruption_after_replace_remains_interruption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cleanup of an already renamed temporary file cannot mask interruption."""
    source = _authority()
    cache = ProofCache(tmp_path / "cache")
    replacement = cache_files.os.replace

    def interrupted_replace(
        src: str, dst: str, *, src_dir_fd: int, dst_dir_fd: int
    ) -> None:
        """Publish the complete generation, then inject interruption.

        Raises
        ------
        KeyboardInterrupt
            Exercise cleanup after a completed atomic replacement.
        """
        replacement(src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)
        raise KeyboardInterrupt

    monkeypatch.setattr(cache_files.os, "replace", interrupted_replace)
    with pytest.raises(KeyboardInterrupt):
        cache.store("authority", "index.toml", source.proof)
    restored = cache.load("authority", source.proof.commit, "index.toml")
    assert restored is not None, "Readers may retain the fully published generation"
