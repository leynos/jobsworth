"""Verify retained replay through the registered private command.

Reuse the historical decision and report witnesses and an independent
provenance fixture. Check the real parser, filesystem and both output streams.
"""

import json
import pathlib
import shlex
import string
import typing as typ
from unittest import mock

import pytest
from pytest_bdd import given, scenario, then, when
from test_explain import DIGEST, POINTER, REPORT, record
from test_report_store import provenance
from test_retained_decision import _KINDS

from jobsworth import explain_command
from jobsworth.cli import run
from jobsworth.explanation_json import digest, occurrence_id
from jobsworth.report_files import ReportFiles
from jobsworth.report_store import ReportStore, RetentionError, retain
from jobsworth.retained_decision import publish_record
from tests.guide_examples import example

if typ.TYPE_CHECKING:
    from pathlib import Path

_ID = occurrence_id(DIGEST, POINTER)
_KEY = digest(b"SECRET")
_RETAINED = ("--record", _KEY, "--store", "SECRET", "--source-root", ".")
_LEGACY = ("--sidecar", "SECRET", "--report", "SECRET")
_PRIVATE = b"SECRET"


@pytest.mark.parametrize(
    "arguments",
    [
        _RETAINED,
        ("", *_RETAINED),
        ("SECRET", *_RETAINED),
        (_ID, "--record", "SECRET", *_RETAINED[2:]),
        (_ID, "--record", _KEY.upper(), *_RETAINED[2:]),
        (_ID, *_RETAINED, *_LEGACY),
        (_ID, *_RETAINED, "--sidecar", ""),
        (_ID, *_RETAINED, "--report", ""),
        (_ID, *_LEGACY, "--record", ""),
        (_ID, *_LEGACY, "--store", ""),
        (_ID, *_LEGACY, "--source-root", ""),
        (_ID, *_RETAINED, "--SECRET"),
        (_ID, *_RETAINED, "--store-factory", "SECRET"),
        (_ID, *_RETAINED, "--record", _KEY),
        (_ID, *_RETAINED[:3], "bad\0path", *_RETAINED[4:]),
        (_ID, *_RETAINED[:-1], "bad\0path"),
        (_ID, *_RETAINED[:-1]),
    ],
)
def test_invalid_mode(
    arguments: tuple[str, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    """Reject malformed or mixed modes before either storage route is opened."""
    _assert_invalid(arguments, capsys)


def _assert_private_failure(
    result: object, capsys: pytest.CaptureFixture[str], expected: int, reason: str = ""
) -> None:
    """Check status and both streams together so no private details escape."""
    diagnostic = f"incomplete_evidence {reason}" if expected == 2 else "invalid_request"
    assert (result, *capsys.readouterr()) == (
        expected,
        "",
        diagnostic + "\n",
    ), "Unexpected status or private output"


def _assert_invalid(
    arguments: tuple[str, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    """Check both streams and the absence of file operations."""
    factory = mock.Mock()
    status = run(["explain", *arguments], store_factory=factory)
    factory.assert_not_called()
    _assert_private_failure(status, capsys, 3)


@pytest.mark.parametrize("index", [1, 3, 5])
@pytest.mark.parametrize("empty", [False, True])
def test_required_option(
    index: int, capsys: pytest.CaptureFixture[str], *, empty: bool
) -> None:
    """Omission and an explicit empty value both leave incomplete arguments."""
    args = list(_RETAINED)
    if empty:
        args[index] = ""
    else:
        del args[index - 1 : index + 1]
    _assert_invalid((_ID, *args), capsys)


def test_missing_store(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    """A complete request cannot turn missing storage into a usage error."""
    args = ["explain", _ID, *_RETAINED]
    args[5] = str(tmp_path / "SECRET")
    _assert_private_failure(run(args), capsys, 2, "missing")


def _directory(arguments: list[str], flag: str) -> pathlib.Path:
    """Locate a private directory by option name for a negative control.

    Returns
    -------
    pathlib.Path
        The exact path supplied to the command.
    """
    return pathlib.Path(arguments[arguments.index(flag) + 1])


def _published(**values: str) -> list[str]:
    """Expand the shell variables in the guide's retained replay command.

    Returns
    -------
    list[str]
        Arguments after the program name.
    """
    command = string.Template(example("explain-retained")).substitute(values)
    program, *arguments = shlex.split(command)
    assert program == "jobsworth", "The guide must run the installed command"
    return arguments


@pytest.fixture
def retained_args(tmp_path: Path) -> list[str]:
    """Publish private evidence and expand the guide's replay command for it.

    Returns
    -------
    list[str]
        Arguments for the registered private command.
    """
    source = tmp_path / "source"
    source.mkdir()
    root = tmp_path / "SECRET-store"
    root.mkdir()
    root.chmod(0o700)
    files = ReportFiles(root, source)
    facts = provenance()
    receipt = retain(files, REPORT, facts)
    sidecar = record(evaluated_at=facts.evaluated_at.isoformat())
    key = publish_record(
        files,
        _ID,
        receipt,
        sidecar=sidecar,
        coverage=b"SECRET coverage",
        diagnostics=b"SECRET diagnostics",
    )
    (source / "decision").write_bytes(sidecar)
    (source / "original").write_bytes(REPORT)
    return _published(OCCURRENCE=_ID, RECORD=key, STORE=str(root), SOURCE=str(source))


@scenario(
    "features/retained_command.feature",
    "Explain a rejected occurrence without exposing supporting documents",
)
def test_retained_command() -> None:
    """A trusted index must preserve the original rejection."""


@given(
    "a retained decision with private supporting documents", target_fixture="original"
)
def original(
    tmp_path: "Path",
    retained_args: list[str],
    capsysbinary: pytest.CaptureFixture[bytes],
) -> bytes:
    """Run the legacy mode over the same files.

    Returns
    -------
    bytes
        The existing private historical output.
    """
    source = tmp_path / "source"
    status = run([
        *retained_args[:2],
        "--sidecar",
        str(source / "decision"),
        "--report",
        str(source / "original"),
    ])
    output = capsysbinary.readouterr()
    assert (status, output.err) == (0, b""), "Invalid historical witness"
    assert json.loads(output.out)["accepted"] is False, "Rejection witness vacuous"
    return output.out


@when("I explain it by trusted record digest", target_fixture="retained_output")
def retained_output(
    retained_args: list[str], capsysbinary: pytest.CaptureFixture[bytes]
) -> bytes:
    """Replay through the real private dispatcher.

    Returns
    -------
    bytes
        The verified rendering.
    """
    status = run(retained_args)
    output = capsysbinary.readouterr()
    assert (status, output.err) == (0, b""), "Retained decision could not be verified"
    return output.out


@then("the private output matches the original rejected decision byte for byte")
def check_output(original: bytes, retained_output: bytes) -> None:
    """Protect storage coordinates and supplementary data."""
    assert retained_output == original, "Replayed decision changed"
    assert b"SECRET" not in retained_output, "Private material leaked"


@pytest.mark.parametrize("kind", _KINDS)
def test_non_private_member(
    retained_args: list[str], capsys: pytest.CaptureFixture[str], kind: str
) -> None:
    """Reject a readable object even when the store itself stays private."""
    root = _directory(retained_args, "--store")
    (member,) = root.glob(f"{kind}-*")
    member.chmod(0o644)
    _assert_private_failure(run(retained_args), capsys, 2, "unsafe")


@pytest.mark.parametrize("kind", _KINDS)
@pytest.mark.parametrize("missing", [False, True])
def test_broken_object(
    retained_args: list[str],
    capsys: pytest.CaptureFixture[str],
    *,
    missing: bool,
    kind: str,
) -> None:
    """Require every member even with valid original files still present."""
    root = _directory(retained_args, "--store")
    (path,) = root.glob(f"{kind}-*")
    if missing:
        path.unlink()
    else:
        path.write_bytes(path.read_bytes() + b"SECRET")
    _assert_private_failure(
        run(retained_args), capsys, 2, "missing" if missing else "damaged"
    )


@pytest.mark.parametrize(
    ("error", "status", "diagnostic"),
    [
        (KeyboardInterrupt("SECRET"), 130, ""),
        (RuntimeError("SECRET"), 4, "internal_error\n"),
        (OSError("SECRET"), 2, "incomplete_evidence unreadable\n"),
        (RetentionError("missing"), 2, "incomplete_evidence missing\n"),
        (RetentionError("unreadable"), 2, "incomplete_evidence unreadable\n"),
        (RetentionError("evaluation-time"), 2, "incomplete_evidence binding\n"),
        (RetentionError("object-size"), 2, "incomplete_evidence damaged\n"),
        (RetentionError("unsafe-object"), 2, "incomplete_evidence unsafe\n"),
        (RetentionError("unsafe-root"), 2, "incomplete_evidence unsafe\n"),
        (RetentionError("record-encoding"), 2, "incomplete_evidence invalid-record\n"),
        (RetentionError("SECRET"), 2, "incomplete_evidence invalid-record\n"),
        (RetentionError(["SECRET"]), 2, "incomplete_evidence invalid-record\n"),
        (
            RetentionError("object-size", "SECRET"),
            2,
            "incomplete_evidence invalid-record\n",
        ),
        (RetentionError(), 2, "incomplete_evidence invalid-record\n"),
    ],
)
def test_retained_failure(
    error: BaseException,
    status: int,
    diagnostic: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The private dispatcher handles interruptions and unexpected failures."""
    store = mock.create_autospec(ReportStore, instance=True, spec_set=True)
    store.configure_mock(**{"get.side_effect": error})
    factory = mock.Mock(return_value=store)
    result = run(["explain", _ID, *_RETAINED], store_factory=factory)
    factory.assert_called_once_with(pathlib.Path("SECRET"), pathlib.Path())
    store.get.assert_called_once_with("record", _KEY)
    store.put.assert_not_called()
    assert (result, *capsys.readouterr()) == (status, "", diagnostic), "Private failure"


def test_unknown_python_option(capsys: pytest.CaptureFixture[str]) -> None:
    """Runtime callers can bypass the parser and the static keyword contract."""
    options = {
        "record": _KEY,
        "store": "SECRET",
        "source_root": ".",
        "unexpected": "SECRET",
    }
    factory = mock.Mock()
    with pytest.raises(SystemExit) as exc:
        explain_command.explain(
            _ID,
            store_factory=factory,
            **typ.cast("explain_command.ExplainOptions", options),
        )
    factory.assert_not_called()
    _assert_private_failure(exc.value.code, capsys, 3)


def test_other_occurrence(
    retained_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Distinguish a valid coordinate for a different occurrence from lost bytes."""
    retained_args[1] = occurrence_id(DIGEST, "/SECRET")
    _assert_private_failure(run(retained_args), capsys, 2, "binding")


def test_unsafe_store(
    retained_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """An existing but non-private root must not reveal its path or contents."""
    root = _directory(retained_args, "--store")
    root.chmod(0o750)
    _assert_private_failure(run(retained_args), capsys, 2, "unsafe")


def test_malformed_record(
    retained_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Distinguish authentic malformed bytes from a failed digest check."""
    root = _directory(retained_args, "--store")
    source = _directory(retained_args, "--source-root")
    payload = b'{"SECRET": true}'
    key = digest(payload)
    ReportFiles(root, source).put("record", key, payload)
    retained_args[retained_args.index("--record") + 1] = key
    _assert_private_failure(run(retained_args), capsys, 2, "invalid-record")


def test_direct_replay(
    retained_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Direct Python callers can still use the default private store."""
    reader = mock.Mock()
    explain_command.explain(
        _ID,
        reader=reader,
        record=retained_args[retained_args.index("--record") + 1],
        store=str(_directory(retained_args, "--store")),
        source_root=str(_directory(retained_args, "--source-root")),
    )
    reader.assert_not_called()
    output = capsys.readouterr()
    assert not output.err, "Direct call emitted a diagnostic"
    assert json.loads(output.out)["occurrence"] == _ID, "Incorrect replay"
