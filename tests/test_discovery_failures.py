"""Preserve independent evidence when a directory entry cannot be inspected."""

import contextlib
import dataclasses
import os
import pathlib
from unittest import mock

import pytest

from jobsworth import discover_command as command
from jobsworth import discovery as d
from jobsworth import discovery_files as fs
from jobsworth import discovery_io as io


def test_configuration_changed_size(tmp_path: pathlib.Path) -> None:
    """A truncated but decodable configuration is still an incomplete read."""
    path = tmp_path / "config"
    path.write_text("before", encoding="utf-8")
    initial = path.stat()
    path.write_bytes(b"x")
    access = fs.FileAccess(fstat=lambda _: initial)

    def read(candidate: pathlib.Path) -> str:
        """Read using a stale descriptor size.

        Returns
        -------
        str
            The admitted text if the length matches.
        """
        return io.read_configuration(candidate, access=access)

    _assert_read_failure(path, read, "size_changed")


@dataclasses.dataclass(frozen=True, slots=True)
class _DeniedSibling:
    """Fail one operation on the blocked sibling without patching global I/O."""

    failure: str
    blocked_first: bool

    def inspect(
        self, name: str, *, dir_fd: int, follow_symlinks: bool
    ) -> os.stat_result:
        """Inject disappearance before classification.

        Returns
        -------
        os.stat_result
            Real metadata for other names such as Cargo.lock.

        Raises
        ------
        FileNotFoundError
            When the selected entry disappears.
        """
        if self.failure == "stat" and name == "blocked":
            raise FileNotFoundError
        return os.stat(name, dir_fd=dir_fd, follow_symlinks=follow_symlinks)

    def opener(self, name: str, flags: int, *, dir_fd: int | None = None) -> int:
        """Simulate losing access after reading metadata.

        Returns
        -------
        int
            An open descriptor for accessible entries such as Cargo.toml.

        Raises
        ------
        PermissionError
            When the selected directory cannot be opened.
        """
        if self.failure == "open" and name == "blocked":
            raise PermissionError
        return os.open(name, flags, dir_fd=dir_fd)

    def entries(
        self,
        descriptor: int,
    ) -> contextlib.AbstractContextManager[list[os.DirEntry[str]]]:
        """Place the denied directory first or last in the root stream.

        Returns
        -------
        contextlib.AbstractContextManager[list[os.DirEntry[str]]]
            Ordered entries, for example blocked before Cargo.toml.

        Raises
        ------
        PermissionError
            When listing the child is denied.
        """
        with os.scandir(descriptor) as listing:
            items = list(listing)
        if self.failure == "iterate" and not items:
            raise PermissionError
        items.sort(key=lambda item: item.name == "blocked", reverse=self.blocked_first)
        return contextlib.nullcontext(items)


@pytest.mark.parametrize("blocked_first", [False, True])
@pytest.mark.parametrize("failure", ["stat", "open", "iterate"])
def test_failed_sibling(
    tmp_path: pathlib.Path, *, blocked_first: bool, failure: str
) -> None:
    """A denied sibling cannot hide missing authority for a new lock."""
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    for name in ("Cargo.toml", "Cargo.lock", "uv.lock"):
        (tmp_path / name).touch()
    os.mkfifo(tmp_path / "pipe")
    config = pathlib.Path(__file__).parent / "fixtures" / "discovery-cargo.toml"

    fault = _DeniedSibling(failure, blocked_first)
    access = fs.FileAccess(
        opener=fault.opener, scandir=fault.entries, stat=fault.inspect
    )
    result, status = command.discover(
        str(tmp_path),
        config=str(config),
        source=lambda path: fs.enumerate_inputs(path, access=access),
    )
    assert status == 2, "Traversal failure passed"
    assert result.observed == ("Cargo.lock", "Cargo.toml", "uv.lock"), "Lost sibling"
    expected = (
        d.Gap("unexpected", "uv.lock"),
        d.Gap("unreadable", "blocked"),
        d.Gap("unsafe_entry", "pipe"),
    )
    assert result.diagnostics == expected, "Unrelated diagnostics changed"


def test_interrupted_listing(tmp_path: pathlib.Path) -> None:
    """If the root stream fails, keep observed entries with a root gap."""
    (tmp_path / "uv.lock").touch()
    with os.scandir(tmp_path) as directory:
        item = next(directory)
    iterator = iter(mock.Mock(side_effect=[item, OSError()]), None)
    listing = mock.Mock(return_value=contextlib.nullcontext(iterator))
    observed = fs.enumerate_inputs(tmp_path, access=fs.FileAccess(scandir=listing))
    assert observed == (("uv.lock",), (d.Gap("unreadable"),)), "Root evidence lost"


def test_configuration_reasons(tmp_path: pathlib.Path) -> None:
    """Distinguish admission failures without changing the private envelope."""
    config = tmp_path / "jobsworth.toml"
    wrong = """schema_version = 1
document_type = "local-exceptions"
namespace = "local"
exceptions = []
"""
    for text, reason in ((None, "io"), ("not toml", "parse"), (wrong, "wrong_kind")):
        if text is not None:
            config.write_text(text, encoding="utf-8")
        observed = command.admit_configuration(str(config), fs.read_configuration)
        assert observed == reason, "Configuration rejection lost its cause"
        inventory, status = command.discover(str(tmp_path), config=str(config))
        assert status == 3, "Private error status changed"
        expected = (d.Gap("invalid_configuration"),)
        assert inventory.diagnostics == expected, "Leaked configuration details"


def test_probe_metadata_denied(tmp_path: pathlib.Path) -> None:
    """Preserve the filename when probing an open descriptor fails."""
    (tmp_path / "uv.lock").touch()
    access = fs.FileAccess(fstat=mock.Mock(side_effect=PermissionError))
    observed = fs.enumerate_inputs(tmp_path, access=access)
    expected = (("uv.lock",), (d.Gap("unreadable", "uv.lock"),))
    assert observed == expected, "Failed metadata probe lost the file"
    clean = fs.enumerate_inputs(tmp_path)
    assert clean == (("uv.lock",), ()), "A query changed the next query"


def test_supplied_probe(tmp_path: pathlib.Path) -> None:
    """Preserve the legacy probe and opener arguments with injected access."""
    (tmp_path / "uv.lock").touch()
    opener = mock.Mock(wraps=os.open)
    probe = mock.Mock(return_value=False)
    access = fs.FileAccess(opener=mock.Mock(side_effect=AssertionError))
    result = fs.enumerate_inputs(tmp_path, opener=opener, probe=probe, access=access)
    probe.assert_called_once_with(mock.ANY, "uv.lock", opener)
    assert result[1] == (d.Gap("unreadable", "uv.lock"),), "Probe denial lost"


def _assert_read_failure(
    path: pathlib.Path, reader: command.Reader, expected: str
) -> None:
    """Check the typed cause separately from the public diagnostic."""
    with pytest.raises(io.ConfigurationReadError, match=r"^$") as caught:
        reader(path)
    assert caught.value.reason == expected, "File observation lost its cause"
    reason = command.admit_configuration(str(path), reader)
    assert reason == expected, "Admission reclassified a file failure"
    result, status = command.discover(str(path.parent), config=str(path), reader=reader)
    assert status == 3, "Private error status changed"
    assert result.diagnostics == (d.Gap("invalid_configuration"),), "Cause leaked"


def test_rejected_files(tmp_path: pathlib.Path) -> None:
    """Special files and oversized files are independent of document syntax."""
    pipe = tmp_path / "private-pipe"
    os.mkfifo(pipe)
    _assert_read_failure(pipe, io.read_configuration, "non_regular")
    oversized = tmp_path / "private-oversized"
    oversized.write_bytes(b"x" * ((1 << 20) + 1))
    _assert_read_failure(oversized, io.read_configuration, "oversized")
    assert fs.read_configuration is io.read_configuration, "Reader alias drifted"
    assert fs.Opener is io.Opener, "Opener alias drifted"
