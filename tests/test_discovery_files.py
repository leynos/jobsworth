"""Exercise discovery_files limits and discover_command integration.

Check descriptor safety, entry and path budgets, and the status and JSON
reported when a project cannot be reconciled.
"""

import json
import os
import pathlib

import pytest
import pytest_bdd as bdd

from jobsworth import discover_command as cli
from jobsworth import discovery as d
from jobsworth import discovery_files as fs

CONFIG = (
    pathlib.Path(__file__).parent / "fixtures" / "discovery-cargo.toml"
).read_bytes()

bdd.scenarios("features/discovery.feature")


@bdd.given("a declared Cargo project")
def project(tmp_path: pathlib.Path) -> None:
    """Make an accepted file pair."""
    (tmp_path / "jobsworth.toml").write_bytes(CONFIG)
    (tmp_path / "Cargo.toml").touch()
    (tmp_path / "Cargo.lock").touch()


@bdd.when("an unclaimed lock appears")
def extra(tmp_path: pathlib.Path) -> None:
    """Add an unclaimed input."""
    (tmp_path / "uv.lock").touch()


@bdd.then("inventory is incomplete and coverage is unverified")
def incomplete(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Validate the command status and exact discrepancy."""
    payload = incomplete_inventory(tmp_path, capsys)
    actual = payload["diagnostics"]
    assert actual == [{"code": "unexpected", "path": "uv.lock"}], "wrong gap"


def test_transition(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A previously agreeing inventory must change when a lock appears."""
    project(tmp_path)
    exact_inventory(tmp_path, capsys)
    extra(tmp_path)
    incomplete(tmp_path, capsys)


@pytest.mark.parametrize("kind", ["malformed", "ledger", "legacy", "absent"])
def test_invalid_config(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str], kind: str
) -> None:
    """Invalid configuration wins without reflecting arbitrary input."""
    path = tmp_path / "secret"
    match kind:
        case "malformed":
            path.write_text("invalid")
        case "ledger":
            path.write_text(
                'schema_version=1\ndocument_type="local-exceptions"\n'
                'namespace="local"\nexceptions=[]'
            )
        case "legacy":
            fixture = pathlib.Path(__file__).parent / "fixtures" / "policy-ledger.toml"
            path.write_bytes(fixture.read_bytes())
    with pytest.raises(SystemExit) as exc:
        cli.run_discovery(".", config=str(path))
    assert exc.value.code == 3, "wrong invalid status"
    output = capsys.readouterr()
    assert "secret" not in output.out, "disclosed path"
    assert not output.err, "unexpected configuration stderr"
    _assert_invalid_configuration(output.out)


def _assert_invalid_configuration(stdout: str) -> None:
    """Require the same failure envelope for invalid roots and policies."""
    expected = {
        "schema_version": 1,
        "observed": [],
        "coverage": "unverified",
        "diagnostics": [{"code": "invalid_configuration", "path": ""}],
    }
    assert json.loads(stdout) == expected, "wrong configuration envelope"


def test_no_follow(tmp_path: pathlib.Path) -> None:
    """Do not follow links or read special project files."""
    (tmp_path / "alias").symlink_to(tmp_path)
    os.mkfifo(tmp_path / "pipe")
    (tmp_path / "unsafe\n").touch()
    (tmp_path / ".git").touch()
    expected = (
        (),
        (
            d.Gap("unsafe_entry", "alias"),
            d.Gap("unsafe_entry", "pipe"),
            d.Gap("unsafe_name"),
        ),
    )
    assert fs.enumerate_inputs(tmp_path) == expected, "untrusted entries mishandled"
    actual = fs.enumerate_inputs(tmp_path / "alias")
    assert actual == ((), (d.Gap("unreadable"),)), "followed root"
    with pytest.raises(NotADirectoryError):
        fs.read_configuration(tmp_path / "alias" / "secret")
    with pytest.raises(ValueError, match=r"^$"):
        fs.read_configuration(tmp_path / "pipe")


def test_config_bound(tmp_path: pathlib.Path) -> None:
    """One byte changes admission."""
    path = tmp_path / "config"
    path.write_bytes(CONFIG.ljust(1 << 20))
    assert len(fs.read_configuration(path)) == 1 << 20, "exact cap rejected"
    path.write_bytes(CONFIG.ljust((1 << 20) + 1))
    with pytest.raises(ValueError, match=r"^$"):
        fs.read_configuration(path)


def test_depth(tmp_path: pathlib.Path) -> None:
    """At the limit, regular files are still visible."""
    relative = pathlib.Path(*(["d"] * 32))
    last = tmp_path / relative
    last.mkdir(parents=True)
    (last / "file").touch()
    actual = fs.enumerate_inputs(tmp_path)
    assert actual == ((str(relative / "file"),), ()), "depth limit too strict"
    (last / "child").mkdir()
    actual = fs.enumerate_inputs(tmp_path)[1]
    assert actual == (d.Gap("depth_limit", str(relative / "child")),), (
        "depth limit bypassed"
    )


@pytest.mark.parametrize(
    ("name", "count"),
    [("a", 20000), ("é" * 64, 8192)],
    ids=["entry-count", "encoded-byte-budget"],
)
def test_traversal_bound(tmp_path: pathlib.Path, name: str, count: int) -> None:
    """Fill one resource exactly, then exceed it with one more ASCII byte."""
    import contextlib

    (tmp_path / name).touch()
    with os.scandir(tmp_path) as real:
        directory = [next(real)] * count
    access = fs.FileAccess(scandir=lambda _: contextlib.nullcontext(directory))
    paths, gaps = fs.enumerate_inputs(tmp_path, access=access)
    assert not gaps, "Exact cap reported incomplete"
    assert len(paths) == count, "Exact boundary truncated"
    (tmp_path / "a").touch()
    with os.scandir(tmp_path) as real:
        directory.append(next(item for item in real if item.name == "a"))
    actual = fs.enumerate_inputs(tmp_path, access=access)
    assert actual == ((), (d.Gap("inventory_limit"),)), "Overflow prefix escaped"


@pytest.mark.parametrize("case", [("invalid_request", 3), ("internal_error", 4)])
def test_discovery_errors(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    case: tuple[str, int],
) -> None:
    """Parser and unexpected failures keep private values out of the envelope."""
    import sys
    from unittest import mock

    from jobsworth import cli as command

    code, status = case
    project(tmp_path)
    args = (
        [str(tmp_path), "--config", str(tmp_path / "jobsworth.toml")]
        if status == 4
        else ["--private-option"]
    )
    monkeypatch.setattr(sys, "argv", ["jobsworth", "discover", *args])
    with (
        mock.patch.object(
            fs, "enumerate_inputs", side_effect=RuntimeError("private-canary")
        ) as boundary,
        pytest.raises(SystemExit) as exc,
    ):
        command.main()
    assert boundary.called == (status == 4), "Unexpected dispatch boundary"
    assert exc.value.code == status, "Discovery failure status changed"
    output = capsys.readouterr()
    assert not output.err, "Private failure appeared on standard error"
    expected = {
        "schema_version": 1,
        "observed": [],
        "coverage": "unverified",
        "diagnostics": [{"code": code, "path": ""}],
    }
    assert json.loads(output.out) == expected, "Wrong inventory error envelope"


def test_root_metadata_and_nested_boundary(tmp_path: pathlib.Path) -> None:
    """A nested repository is different from administrative metadata."""
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "Cargo.lock").touch()
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / ".git").touch()
    paths, gaps = fs.enumerate_inputs(tmp_path)
    assert not paths, "administrative contents exposed"
    expected = (d.Gap("unsafe_entry", "nested/.git"),)
    assert gaps == expected, "nested repository overlooked"


@pytest.mark.parametrize("kind", ["link", "pipe"])
def test_unsafe_root_metadata(tmp_path: pathlib.Path, kind: str) -> None:
    """The root Git exclusion requires a regular file or directory."""
    path = tmp_path / ".git"
    if kind == "link":
        path.symlink_to(tmp_path)
    else:
        os.mkfifo(path)
    assert fs.enumerate_inputs(tmp_path) == ((), (d.Gap("unsafe_entry", ".git"),)), (
        "Special metadata hidden"
    )


def test_denied_regular_input(tmp_path: pathlib.Path) -> None:
    """Stat success cannot vouch for a regular file's readability."""
    project(tmp_path)
    original = os.open

    def deny(path: str, flags: int, *, dir_fd: int | None = None) -> int:
        """Simulate a denied descriptor without changing actual file permissions.

        Returns
        -------
        int
            An open file descriptor for all other paths.

        Raises
        ------
        PermissionError
            On the designated lock.
        """
        if path == "Cargo.lock":
            raise PermissionError
        return original(path, flags, dir_fd=dir_fd)

    assert (
        d.Gap("unreadable", "Cargo.lock")
        in fs.enumerate_inputs(tmp_path, opener=deny)[1]
    ), "Denied lock admitted"


@bdd.then("discovery reports both files without claiming execution")
def exact_inventory(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Preserve the coverage limit on the successful path."""
    cli.run_discovery(str(tmp_path), config=str(tmp_path / "jobsworth.toml"))
    assert json.loads(capsys.readouterr().out) == {
        "schema_version": 1,
        "coverage": "unverified",
        "observed": ["Cargo.lock", "Cargo.toml"],
        "diagnostics": [],
    }, "incorrect exact inventory"


def test_read_only_queries(tmp_path: pathlib.Path) -> None:
    """Check all descriptor opens for both queries, including directory descent."""
    from unittest import mock

    project(tmp_path)
    opener = mock.Mock(wraps=os.open)
    assert (
        fs.read_configuration(tmp_path / "jobsworth.toml", opener=opener)
        == CONFIG.decode()
    ), "configuration changed"
    config_calls = opener.call_count
    paths, gaps = fs.enumerate_inputs(tmp_path, opener=opener)
    assert "Cargo.lock" in paths, "readable inventory dropped"
    assert not gaps, "readable inventory rejected"
    assert 0 < config_calls < opener.call_count, "one query bypassed opener"
    writes = os.O_ACCMODE | os.O_CREAT | os.O_TRUNC | os.O_APPEND
    for call in opener.call_args_list:
        assert not call.args[1] & writes, "mutation requested"


def test_backslash_entry(tmp_path: pathlib.Path) -> None:
    """Reject ambiguous separators without exposing the directory entry."""
    (tmp_path / r"sub\Cargo.lock").touch()
    assert fs.enumerate_inputs(tmp_path) == ((), (d.Gap("unsafe_name"),)), (
        "unsafe entry was ignored or disclosed"
    )


def test_empty_root(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Prevent accidental enumeration of the process working directory."""
    from unittest import mock

    project(tmp_path)
    config = str(tmp_path / "jobsworth.toml")
    source = mock.Mock(side_effect=AssertionError("unexpected enumeration"))
    _, status = cli.discover("", config=config, source=source)
    assert status == 3, "missing root admitted"
    source.assert_not_called()
    with pytest.raises(SystemExit) as exc:
        cli.run_discovery("", config=config)
    assert exc.value.code == 3, "wrong empty-root status"
    _assert_invalid_configuration(capsys.readouterr().out)


def test_traversal_only_gap(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An unrelated FIFO must invalidate an otherwise exact inventory."""
    project(tmp_path)
    exact_inventory(tmp_path, capsys)
    os.mkfifo(tmp_path / "unrelated")
    expected = {
        "schema_version": 1,
        "coverage": "unverified",
        "observed": ["Cargo.lock", "Cargo.toml"],
        "diagnostics": [{"code": "unsafe_entry", "path": "unrelated"}],
    }
    actual = incomplete_inventory(tmp_path, capsys)
    assert actual == expected, "Traversal failure must survive reconciliation"


def incomplete_inventory(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> dict[str, object]:
    """Run discovery and require an incomplete result.

    Returns
    -------
    dict[str, object]
        For example, an unexpected lock leaves coverage unverified.
    """
    with pytest.raises(SystemExit) as exc:
        cli.run_discovery(str(tmp_path), config=str(tmp_path / "jobsworth.toml"))
    assert exc.value.code == 2, "wrong inventory status"
    payload = json.loads(capsys.readouterr().out)
    assert payload["coverage"] == "unverified", "inventory is not execution"
    return payload


def _snapshot(root: pathlib.Path) -> dict[str, tuple[int, int, bytes]]:
    """Capture names, modes, sizes and file bytes without volatile timestamps.

    Returns
    -------
    dict
        Relative paths including the root and configuration document.
    """
    snapshot = {}
    for path in (root, *root.rglob("*")):
        info = path.stat()
        data = path.read_bytes() if path.is_file() else b""
        snapshot[str(path.relative_to(root))] = info.st_mode, info.st_size, data
    return snapshot


@pytest.mark.parametrize("unexpected", [False, True])
def test_query_snapshot(tmp_path: pathlib.Path, *, unexpected: bool) -> None:
    """Success and disagreement must preserve every file and directory."""
    project(tmp_path)
    nested = tmp_path / "nested"
    nested.mkdir(mode=0o700)
    (nested / "notes").write_bytes(b"private")
    (tmp_path / "Cargo.toml").write_bytes(b"[workspace]")
    if unexpected:
        extra(tmp_path)
    before = _snapshot(tmp_path)
    _, status = cli.discover(str(tmp_path), config=str(tmp_path / "jobsworth.toml"))
    assert status == (2 if unexpected else 0), "Wrong inventory result"
    assert _snapshot(tmp_path) == before, "Discovery modified its inputs"
