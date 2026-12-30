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


def test_configuration_changed_size(tmp_path: pathlib.Path) -> None:
    """A truncated but decodable configuration is still an incomplete read."""
    path = tmp_path / "config"
    path.write_text("before", encoding="utf-8")
    initial = path.stat()
    path.write_bytes(b"x")
    with (
        mock.patch.object(fs, "os", wraps=os, fstat=mock.Mock(return_value=initial)),
        pytest.raises(ValueError, match=r"^$"),
    ):
        fs.read_configuration(path)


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
    with mock.patch.object(
        fs, "os", wraps=os, scandir=fault.entries, stat=fault.inspect
    ):
        result, status = command.discover(
            str(tmp_path),
            config=str(config),
            source=lambda path: fs.enumerate_inputs(path, opener=fault.opener),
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
    with mock.patch.object(fs, "os", wraps=os, scandir=listing):
        observed = fs.enumerate_inputs(tmp_path)
    assert observed == (("uv.lock",), (d.Gap("unreadable"),)), "Root evidence lost"
