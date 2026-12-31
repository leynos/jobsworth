"""Check the report store against real private directories and injected failures.

Exercise ReportFiles directly so orchestration cannot mask a storage failure.
Use the same whole-object digest as the explanation and receipt boundaries.
"""

import errno
import os
import stat
import typing as typ
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import mock

import pytest
from test_report_store import provenance

from jobsworth.explanation_json import digest
from jobsworth.report_files import ReportFiles
from jobsworth.report_store import (
    RECEIPT_LIMIT,
    REPORT_LIMIT,
    RetentionError,
    recover,
    retain,
)

if typ.TYPE_CHECKING:
    from pathlib import Path

    from jobsworth.report_store import ObjectKind

_DATA = b"\x00\xffmalformed\n"
_KEY = digest(_DATA)
_NAME = "report-" + _KEY.removeprefix("sha256:")


@pytest.fixture
def private_root(tmp_path: Path) -> Path:
    """Prepare a separate source tree and evidence directory.

    Returns
    -------
    Path
        An empty private root.
    """
    (tmp_path / "source").mkdir()
    root = tmp_path / "evidence"
    root.mkdir()
    root.chmod(0o700)
    return root


@pytest.fixture
def files(private_root: Path) -> ReportFiles:
    """Configure the real adapter.

    Returns
    -------
    ReportFiles
        Storage outside the supplied source.
    """
    return ReportFiles(private_root, private_root.parent / "source")


def test_concurrent_publication(files: ReportFiles, private_root: Path) -> None:
    """All contenders observe the same complete private inode."""
    path = private_root / _NAME
    barrier = Barrier(4, timeout=5)

    def publish() -> int:
        """Synchronize writers and read back immediately.

        Returns
        -------
        int
            The published inode.
        """
        barrier.wait()
        files.put("report", _KEY, _DATA)
        assert files.get("report", _KEY) == _DATA, "partial read"
        return path.stat().st_ino

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(publish) for _ in range(4)]
        inodes = {task.result() for task in futures}
    files.put("report", _KEY, _DATA)
    assert inodes == {path.stat().st_ino}, "retry replaced evidence"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600, "wrong object mode"
    assert list(private_root.iterdir()) == [path], "temporary name leaked"


def test_corrupt_retry(files: ReportFiles, private_root: Path) -> None:
    """A name cannot authenticate its own bytes or permit silent repair."""
    path = private_root / _NAME
    path.write_bytes(b"corrupt")
    path.chmod(0o600)
    inode = path.stat().st_ino
    with pytest.raises(RetentionError):
        files.get("report", _KEY)
    with pytest.raises(RetentionError):
        files.put("report", _KEY, _DATA)
    assert path.stat().st_ino == inode, "corruption replaced"
    assert path.read_bytes() == b"corrupt", "corruption overwritten"


def test_missing_report(files: ReportFiles, private_root: Path) -> None:
    """A valid receipt cannot recover its report from another capture."""
    facts = provenance()
    other = b"another capture"
    key = retain(files, _DATA, facts)
    retain(files, other, facts)
    (private_root / _NAME).unlink()
    assert files.get("receipt", key), "The receipt must remain readable"
    assert files.get("report", digest(other)) == other, "The other capture was lost"
    with pytest.raises(FileNotFoundError):
        recover(files, key)


@pytest.mark.parametrize(
    ("kind", "limit"), [("report", REPORT_LIMIT), ("receipt", RECEIPT_LIMIT)]
)
def test_object_limit(files: ReportFiles, kind: ObjectKind, limit: int) -> None:
    """Accept the exact limit and reject even an extra byte."""
    data = bytes(limit)
    key = digest(data)
    files.put(kind, key, data)
    assert files.get(kind, key) == data, "boundary data changed"
    oversized = data + b"x"
    with pytest.raises(RetentionError):
        files.put(kind, digest(oversized), oversized)


def test_wrong_key(files: ReportFiles, private_root: Path) -> None:
    """Reject malformed paths and authentic-looking wrong digests before linking."""
    for key in ("../escape", digest(b"other")):
        with pytest.raises(RetentionError):
            files.put("report", key, _DATA)
    with pytest.raises(RetentionError):
        files.get(typ.cast("ObjectKind", "../escape"), _KEY)
    assert not list(private_root.iterdir()), "unexpected publication"


def test_unsafe_roots(private_root: Path) -> None:
    """Check resolved containment as well as symlink and mode restrictions."""
    source = private_root.parent / "source"
    inside = source / "private"
    inside.mkdir()
    inside.chmod(0o700)
    alias = private_root.parent / "alias"
    alias.symlink_to(source)
    link = private_root.parent / "link"
    link.symlink_to(private_root)
    for root in (source, inside, alias / "private", link):
        with pytest.raises((OSError, RetentionError)):
            ReportFiles(root, source).put("report", _KEY, _DATA)
    private_root.chmod(0o750)
    with pytest.raises(RetentionError):
        ReportFiles(private_root, source).put("report", _KEY, _DATA)


@pytest.mark.parametrize("entry", ["link", "fifo", "alias", "mode", "oversize"])
def test_unsafe_entry(files: ReportFiles, private_root: Path, entry: str) -> None:
    """Refuse special, externally visible or oversized objects without repair."""
    target = private_root / _NAME
    other = private_root.parent / "source" / "other"
    other.write_bytes(_DATA)
    other.chmod(0o600)
    match entry:
        case "link":
            target.symlink_to(other)
        case "fifo":
            os.mkfifo(target, 0o600)
        case "alias":
            target.hardlink_to(other)
        case "mode":
            target.write_bytes(_DATA)
            target.chmod(0o640)
        case "oversize":
            target.touch(mode=0o600)
            os.truncate(target, REPORT_LIMIT + 1)
    with pytest.raises((OSError, RetentionError)):
        files.get("report", _KEY)
    with pytest.raises((OSError, RetentionError)):
        files.put("report", _KEY, _DATA)
    assert other.read_bytes() == _DATA, "external entry changed"


@pytest.mark.parametrize("kind", ["report", "receipt"])
def test_failed_directory_sync(
    files: ReportFiles, monkeypatch: pytest.MonkeyPatch, kind: ObjectKind
) -> None:
    """A linked object survives a failed sync and retries must also sync."""
    real_sync = os.fsync
    directories = []

    def fail_directory(fd: int) -> None:
        """Abort each attempt to persist the directory entry.

        Raises
        ------
        OSError
            On directory sync only.
        """
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            directories.append(fd)
            raise OSError("directory")
        real_sync(fd)

    monkeypatch.setattr(os, "fsync", fail_directory)
    for _ in range(2):
        with pytest.raises(OSError, match="directory"):
            files.put(kind, _KEY, _DATA)
        assert files.get(kind, _KEY) == _DATA, "partial publication"
    assert len(directories) == 2, "retry skipped directory sync"


@pytest.mark.parametrize("operation", ["write", "fsync", "link"])
def test_prepublication_failure(
    files: ReportFiles,
    private_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    """A failed write, file sync or link leaves no published name."""
    fail = mock.Mock(side_effect=OSError("injected"))
    with monkeypatch.context() as patch:
        patch.setattr(os, operation, fail)
        with pytest.raises(OSError, match="injected"):
            files.put("report", _KEY, _DATA)
    fail.assert_called_once()
    assert not list(private_root.iterdir()), "failed object leaked"


def test_foreign_owner(files: ReportFiles, monkeypatch: pytest.MonkeyPatch) -> None:
    """Reject the private directory if the caller is a different user."""
    foreign = os.getuid() + 1
    monkeypatch.setattr(os, "getuid", lambda: foreign)
    with pytest.raises(RetentionError):
        files.put("report", _KEY, _DATA)


@pytest.mark.parametrize("progress", [0, 2])
def test_short_writes(
    files: ReportFiles, monkeypatch: pytest.MonkeyPatch, progress: int
) -> None:
    """Complete a series of short writes or abort on zero progress."""
    write = os.write

    def partial(fd: int, data: memoryview) -> int:
        """Write a prefix of each buffer.

        Returns
        -------
        int
            Actual progress on this descriptor.
        """
        return write(fd, data[:progress])

    with monkeypatch.context() as patch:
        patch.setattr(os, "write", partial)
        if progress:
            files.put("report", _KEY, _DATA)
            assert files.get("report", _KEY) == _DATA, "partial content published"
        else:
            with pytest.raises(OSError, match="stalled write"):
                files.put("report", _KEY, _DATA)
            with pytest.raises(FileNotFoundError):
                files.get("report", _KEY)


def test_failed_stream_construction(
    files: ReportFiles, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed stream wrapper cannot keep the report descriptor open."""
    files.put("report", _KEY, _DATA)
    descriptors: list[int] = []

    def fail_open(fd: int, *_args: object, **_kwargs: object) -> None:
        """Record ownership before rejecting the wrapper.

        Raises
        ------
        OSError
            Simulate descriptor wrapper failure.
        """
        descriptors.append(fd)
        raise OSError("wrapper")

    monkeypatch.setattr(os, "fdopen", fail_open)
    with pytest.raises(OSError, match="wrapper"):
        files.get("report", _KEY)
    (descriptor,) = descriptors
    with pytest.raises(OSError, check=lambda exc: exc.errno == errno.EBADF):
        os.fstat(descriptor)
