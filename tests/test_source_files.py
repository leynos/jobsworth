"""Check that source reads stay bounded, regular and below their root."""

import os
from pathlib import Path

import pytest

from jobsworth.source_files import (
    file_digest,
    hold,
    is_current,
    member_state,
    read_member,
)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Place one readable member beside every unsafe kind of entry.

    Returns
    -------
    Path
        The trusted directory.
    """
    base = tmp_path / "root"
    (base / "nested").mkdir(parents=True)
    (base / "nested" / "lock").write_bytes(b"four")
    (tmp_path / "outside").write_bytes(b"four")
    (base / "link").symlink_to(base / "nested" / "lock")
    (base / "linked").symlink_to(base / "nested")
    os.mkfifo(base / "pipe")
    return base


@pytest.mark.parametrize("relative", ["nested/lock", "./nested/lock"])
def test_member_at_limit(root: Path, relative: str) -> None:
    """A regular file of exactly the permitted size is returned unchanged."""
    assert read_member(root, relative, 4) == b"four", "lost original bytes"


@pytest.mark.parametrize(
    "relative",
    [
        "",
        ".",
        "..",
        "../outside",
        "nested/../nested/lock",
        "/etc/hostname",
        "missing",
        "nested",
        "link",
        "linked/lock",
        "pipe",
        "bad\0name",
    ],
)
def test_unsafe_member(root: Path, relative: str) -> None:
    """Links, special files and escapes fail without blocking."""
    with pytest.raises(OSError, match=r".*"):
        read_member(root, relative, 4)


def test_current_member(root: Path) -> None:
    """Only a readable member with exactly the same bytes is current."""
    since = member_state(root, "nested/lock")
    assert is_current(root, "nested/lock", b"four", since), (
        "an unchanged file was refused"
    )
    for data in (b"five", b"fou", b"fours"):
        assert not is_current(root, "nested/lock", data, since), "a change was missed"
    for name in ("missing", "link"):
        assert not is_current(root, name, b"four", member_state(root, name)), (
            "an unsafe file was accepted"
        )


def test_member_over_limit(root: Path) -> None:
    """One excess byte rejects the file rather than truncating it."""
    with pytest.raises(OSError, match="limit"):
        read_member(root, "nested/lock", 3)


@pytest.mark.parametrize("relative", ["pipe", "nested", "missing"])
def test_undigestible_file(root: Path, relative: str) -> None:
    """A special file fails at once instead of blocking outside any deadline."""
    with pytest.raises(OSError, match=r".*"):
        file_digest(root / relative, 4)


def test_digest_over_limit(root: Path) -> None:
    """One excess byte refuses the file before it is read."""
    with pytest.raises(OSError, match="limit"):
        file_digest(root / "nested" / "lock", 3)


def test_digest_of_growing_file() -> None:
    """Bytes are counted as they are read, so growth cannot pass the limit.

    A file in /proc reports a size of zero, but still has contents.
    """
    growing = Path("/proc/self/status")
    assert growing.stat().st_size == 0, "the witness reports its real size"
    with pytest.raises(OSError, match="limit"):
        file_digest(growing, 4)


@pytest.mark.parametrize("relative", ["nested/lock", "link"])
def test_file_digest(root: Path, relative: str) -> None:
    """An operator's file may be a link, and its digest names the exact bytes."""
    assert file_digest(root / relative, 4) == (
        "sha256:04efaf080f5a3e74e1c29d1ca6a48569382cbbcd324e8d59d2b83ef21c039f00"
    ), "unexpected digest"


@pytest.mark.parametrize(
    ("mode", "accepted"), [(0o600, True), (0o755, True), (0o620, False), (0o602, False)]
)
def test_held_file_mode(root: Path, mode: int, accepted: object) -> None:
    """Only the owner may be able to write a file while a tool uses it."""
    path = root / "nested" / "lock"
    path.chmod(mode)
    if accepted:
        with hold(path, 4) as held:
            assert held.is_unchanged(), "an untouched file was reported"
        return
    with pytest.raises(OSError, match="writable"), hold(path, 4):
        pass


def test_released_file(root: Path) -> None:
    """A state that can no longer be read is a change, not an exception."""
    with hold(root / "nested" / "lock", 4) as held:
        pass
    assert not held.is_unchanged(), "a closed file was confirmed"


@pytest.mark.skipif(os.geteuid() == 0, reason="root owns every witness")
def test_held_file_owner(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Another unprivileged owner could change the mode and then the file."""
    path = root / "nested" / "lock"
    owner = path.stat().st_uid
    monkeypatch.setattr(os, "geteuid", lambda: owner + 1)
    with pytest.raises(OSError, match="writable"), hold(path, 4):
        pass
