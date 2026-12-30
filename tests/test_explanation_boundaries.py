"""Protect recorded-decision boundaries against incomplete or misleading evidence.

Exercise the strict explanation codec, the command's exact descriptor limits
and explicit CLI routing with the evaluator witness from cli_support.
"""

import json
import typing as typ
from unittest import mock

import pytest
from cli_support import recorded_decision
from test_policy_entrypoint import REPORT

from jobsworth import cli, explain_command
from jobsworth.explanation import EvidenceError, explain_record
from jobsworth.explanation_json import decode_json, digest, occurrence_id

if typ.TYPE_CHECKING:
    from pathlib import Path


def _assert_invalid_record(record: dict[str, typ.Any]) -> None:
    """Reject the changed sidecar while keeping the original report intact."""
    with pytest.raises(EvidenceError):
        explain_record(record["occurrence"], json.dumps(record).encode(), REPORT)


@pytest.mark.parametrize("field", ["qualified_id", "owner", "removal_criteria"])
@pytest.mark.parametrize("blank", ["", " \t"])
def test_accountable_metadata(field: str, blank: str) -> None:
    """A single record prevents ordering failures from concealing blank IDs."""
    record = json.loads(recorded_decision())
    grant = record["grants"][0]
    grant[field] = blank
    record["grants"] = [grant]
    _assert_invalid_record(record)


def test_lone_surrogate_key() -> None:
    """A valid pointer cannot conceal an unrelated malformed object key."""
    report = rb'{"x":0,"\ud800":1}'
    pointer = "/x"
    checksum = digest(report)
    identifier = occurrence_id(checksum, pointer)
    record = json.loads(recorded_decision())
    record.update(pointer=pointer, report_digest=checksum, occurrence=identifier)
    with pytest.raises((EvidenceError, UnicodeError)):
        explain_record(identifier, json.dumps(record).encode(), report)


@pytest.mark.parametrize("size", [1024 * 1024, 32 * 1024 * 1024])
def test_exact_limit(tmp_path: Path, size: int) -> None:
    """Both declared input limits admit exactly the bound and reject one more."""
    path = tmp_path / "record"
    with path.open("wb") as stream:
        stream.truncate(size)
    assert len(explain_command._read(str(path), size)) == size, (
        "Include the exact limit"
    )
    with path.open("ab") as stream:
        stream.write(b"x")
    with pytest.raises(EvidenceError):
        explain_command._read(str(path), size)


def test_explicit_dispatch(capsys: pytest.CaptureFixture[str]) -> None:
    """Explicit arguments determine both diagnostic policy and exit status."""
    assert cli.run(["explain", "--private-value"]) == 3, "Reject unknown arguments"
    assert capsys.readouterr() == ("", "invalid_request\n"), "Protect private arguments"
    policy_status = cli.run(["policy", "check"])
    assert policy_status == 3, "Reject an empty policy request"
    output = capsys.readouterr()
    assert not output.err, "Preserve the policy stream"
    assert json.loads(output.out)["valid"] is False, "Preserve the policy envelope"


def test_surrogate_sidecar_key() -> None:
    """Fail during decoding before closed-schema enforcement can mask the error."""
    raw = recorded_decision().replace(b'"grants":', rb'"\ud800":')
    with pytest.raises(UnicodeError, match="surrogates"):
        decode_json(raw)


@pytest.mark.parametrize(("code", "expected"), [(None, 0), ("private-error", 4)])
def test_exit_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], code: str | None, expected: int
) -> None:
    """A non-numeric exit must never become success or expose private prose."""
    path = tmp_path / "input"
    path.write_bytes(b"")
    with mock.patch.object(
        explain_command, "explain_record", side_effect=SystemExit(code)
    ):
        status = cli.run([
            "explain",
            "id",
            "--sidecar",
            str(path),
            "--report",
            str(path),
        ])
    assert status == expected, "Map process exit consistently"
    expected_error = "internal_error\n" if expected else ""
    assert capsys.readouterr() == ("", expected_error), "Keep the error stream private"


@pytest.mark.parametrize(
    "instant", ["2026-01-01T00:00:00", "2026-01-01T01:00:00+01:00"]
)
def test_evaluation_requires_utc(instant: str) -> None:
    """Only explicit UTC qualifies, even for an equivalent offset instant."""
    record = json.loads(recorded_decision())
    record["evaluated_at"] = instant
    _assert_invalid_record(record)


@pytest.mark.parametrize(("extra_report", "extra_record"), [(0, 0), (0, 1), (1, 0)])
def test_configured_limits(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    extra_report: int,
    extra_record: int,
) -> None:
    """Valid JSON whitespace isolates the command limits from parser failures."""
    report = tmp_path / "report"
    sidecar = tmp_path / "decision"
    raw = REPORT.ljust(32 * 1024 * 1024 + extra_report)
    report.write_bytes(raw)
    record = json.loads(recorded_decision())
    checksum = digest(raw)
    identifier = occurrence_id(checksum, record["pointer"])
    record.update(report_digest=checksum, occurrence=identifier)
    sidecar.write_bytes(json.dumps(record).encode().ljust(1024 * 1024 + extra_record))
    arguments = [
        "explain",
        identifier,
        "--sidecar",
        str(sidecar),
        "--report",
        str(report),
    ]
    status = cli.run(arguments)
    output = capsys.readouterr()
    if extra_report or extra_record:
        assert status == 2, "Oversize evidence must fail incomplete"
        assert output == ("", "incomplete_evidence\n"), "Protect input details"
    else:
        assert status == 0, "Both inclusive limits must pass"
        assert not output.err, "Successful replay must be quiet"
        assert json.loads(output.out)["occurrence"] == identifier, "Verify both inputs"


def test_replay_is_read_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Replaying the supplied bytes leaves the working directory untouched."""
    monkeypatch.chdir(tmp_path)
    raw = recorded_decision()
    identifier = json.loads(raw)["occurrence"]
    assert explain_record(identifier, raw, REPORT), "Expected a rendered record"
    assert not list(tmp_path.iterdir()), "Replay persisted data"


def test_supplied_reader(capsys: pytest.CaptureFixture[str]) -> None:
    """The command requests the decision before the exact original bytes."""
    raw = recorded_decision()
    identifier = json.loads(raw)["occurrence"]
    reader = mock.Mock(side_effect=[raw, REPORT])
    explain_command.explain(
        identifier, sidecar="decision", report="report", reader=reader
    )
    assert reader.call_args_list == [
        mock.call("decision", 1048576),
        mock.call("report", 33554432),
    ], "Wrong read order or bound"
    assert json.loads(capsys.readouterr().out)["occurrence"] == identifier, (
        "Wrong record"
    )


def test_public_option_diagnostic(capsys: pytest.CaptureFixture[str]) -> None:
    """An option named like a command must retain the selected public policy."""
    status = cli.run(["policy", "check", "--explain"])
    output = capsys.readouterr()
    assert status == 1, "Public option errors retain the parser exit"
    assert "--explain" in output.err, "Public command lost its option diagnostic"
    assert not output.out, "Invalid syntax produced a decision"
