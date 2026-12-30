"""Verify file and command boundaries.

Test missing reader capabilities and provide the installed entry point runner
for policy review scenarios.
"""

import os
import sys
import typing as typ
from importlib.metadata import distribution

import pytest

from jobsworth import policy_loader
from jobsworth.policy_files import read_policy_file

if typ.TYPE_CHECKING:
    from pathlib import Path

    from jobsworth.cache_files import ProofCache


@pytest.mark.parametrize("relative", ["", ".", "../outside", "/absolute"])
def test_relative_only(tmp_path: Path, relative: str) -> None:
    """Reject missing names and non-relative input before any file access."""
    with pytest.raises(OSError, match=r"^$") as exc:
        read_policy_file(tmp_path, relative)
    assert exc.value.filename is None, "Refuse the path before opening it"


def test_file_limit(tmp_path: Path) -> None:
    """Measure bytes before decoding and include the exact boundary."""
    nested = tmp_path / "policies" / "local"
    nested.mkdir(parents=True)
    file = nested / "grants.toml"
    content = "é" * (512 * 1024)
    file.write_bytes(content.encode())
    relative = file.relative_to(tmp_path).as_posix()
    assert read_policy_file(tmp_path, relative) == content, "Read exactly one MiB"
    file.write_bytes(content.encode() + b" ")
    with pytest.raises(OSError, match=r"^$"):
        read_policy_file(tmp_path, relative)


def test_fifo(tmp_path: Path) -> None:
    """A FIFO cannot substitute for an empty regular ledger."""
    pipe = tmp_path / "policy.toml"
    os.mkfifo(pipe)
    with pytest.raises(OSError, match=r"^$"):
        read_policy_file(tmp_path, pipe.name)


def test_unavailable_flags(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Missing platform capabilities permit import but prohibit unsafe reads."""
    import importlib
    import os

    from jobsworth import policy_files

    ledger = tmp_path / "ledger"
    ledger.write_text("example")
    try:
        with monkeypatch.context() as patch:
            patch.delattr(os, "O_NONBLOCK", raising=False)
            importlib.reload(policy_files)
            with pytest.raises(OSError, match="safe policy reads unavailable"):
                policy_files.read_policy_file(tmp_path, ledger.name)
    finally:
        importlib.reload(policy_files)
    restored = policy_files.read_policy_file(tmp_path, ledger.name)
    assert restored == "example", "The simulated platform leaked into later tests"


def test_unavailable_directory_support(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Missing descriptor support must not downgrade to ordinary opening."""
    import os

    from jobsworth import policy_files

    monkeypatch.setattr(os, "supports_dir_fd", set())
    with pytest.raises(OSError, match="safe policy reads unavailable"):
        policy_files.read_policy_file(tmp_path, "ledger")


def run_installed_policy(
    monkeypatch: pytest.MonkeyPatch, config: Path, at: str, extra: tuple[str, ...]
) -> int:
    """Invoke the installed console script callable with a real argument vector.

    Returns
    -------
    int
        Exit code, for example three for malformed policy.
    """
    scripts = distribution("jobsworth").entry_points
    (entry,) = scripts.select(group="console_scripts", name="jobsworth")
    argv = [
        "jobsworth",
        "policy",
        "explain",
        "--config",
        str(config),
        "--root",
        ".",
        "--profile",
        "cargo-locked-v1",
        "--at",
        at,
        *extra,
    ]
    monkeypatch.setattr(sys, "argv", argv)
    status = 0
    try:
        entry.load()()
    except SystemExit as error:
        status = int(str(error.code))
    return status


def tracked_reader(reads: list[str]) -> policy_loader.PolicyReader:
    """Track local policy reads and prohibit cache construction.

    Returns
    -------
    policy_loader.PolicyReader
        A reader backed by the real policy files.
    """

    def trace(parent: Path, relative: str) -> str:
        """Observe actual reads without replacing the filesystem.

        Returns
        -------
        str
            Decoded policy document.
        """
        reads.append(relative)
        return read_policy_file(parent, relative)

    def forbidden(_path: Path) -> ProofCache:
        """Fail on any attempt to instantiate a cache."""
        pytest.fail("Offline and live requests must not consult the cache")

    return policy_loader.PolicyReader(trace, forbidden)


def file_state(directory: Path) -> dict[Path, tuple[int, int, bytes]]:
    """Capture the private configuration tree before or after a review.

    Returns
    -------
    dict[Path, tuple[int, int, bytes]]
        Entry names, inodes, modification times and original bytes.
    """
    state = {}
    for path in directory.rglob("*"):
        info = path.stat()
        data = path.read_bytes() if path.is_file() else b""
        state[path] = (info.st_ino, info.st_mtime_ns, data)
    return state


def test_startup_without_uid(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    """Missing owner checks must not prevent unrelated command dispatch."""
    import importlib
    from unittest import mock

    with mock.patch.dict(sys.modules):
        for name in tuple(sys.modules):
            if name == "jobsworth" or name.startswith("jobsworth."):
                del sys.modules[name]
        monkeypatch.delattr(os, "getuid", raising=False)
        command = importlib.import_module("jobsworth.cli")
        assert command.run(["--help"]) == 0, "Help must remain available"
        assert "Usage:" in capsys.readouterr().out, "Expected command help"
        assert command.run(["policy", "check"]) == 3, "Missing document"
        assert "missing_document" in capsys.readouterr().out, "Expected policy error"
        adapter = importlib.import_module("jobsworth.policy_explain_command")
        with pytest.raises(OSError, match=r"^$"):
            adapter.open_proof_cache(tmp_path)
