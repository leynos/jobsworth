"""Exercise the historical decision protocol independently of its producer.

Drive explanation and explanation_json through malformed records, pointers,
digest changes and overlapping outcomes. Check explain_command descriptor
failures, parser routing and private diagnostics through the CLI boundary.
"""

import hashlib
import json
import os
import sys
import typing as typ
from unittest import mock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth import explain_command
from jobsworth.explain_command import explain
from jobsworth.explanation import explain_record
from jobsworth.explanation_json import (
    EvidenceError,
    decode_json,
    digest,
    occurrence_id,
)
from jobsworth.explanation_pointer import verify_pointer
from jobsworth.package_evaluation import (
    GrantOutcome,
    any_grant_matches,
    evidence_complete,
)
from tests.cli_support import assert_exit_status

if typ.TYPE_CHECKING:
    import pathlib

REPORT = b'{"a/b":{"~":[null,"private-canary"]}}'
POINTER = "/a~1b/~0/0"
DIGEST = "sha256:" + hashlib.sha256(REPORT).hexdigest()


def record(**changes: object) -> bytes:
    """Build a producer-independent fixture for protocol boundary checks.

    Returns
    -------
    bytes
        A JSON record with optional mutations.
    """
    fields = {
        "schema_version": 1,
        "occurrence": occurrence_id(DIGEST, POINTER),
        "report_digest": DIGEST,
        "pointer": POINTER,
        "evaluated_at": "2026-01-01T00:00:00+00:00",
        "evidence_gaps": [],
        "unmatched_withdrawals": [],
        "grants": [],
    }
    return json.dumps({**fields, **changes}).encode()


def test_changed_report() -> None:
    """Changing unrelated report bytes invalidates the historical reference."""
    with pytest.raises(EvidenceError):
        explain_record(occurrence_id(DIGEST, POINTER), record(), REPORT + b" ")


@pytest.mark.parametrize(
    "pointer",
    [
        "/a~1b/~0/00",
        "/missing",
        "",
        "/~2",
        "/a~1b/~0/-",
        "/a~1b/~0/2",
        "/a~1b/~0/0/key",
    ],
)
def test_missing_pointer(pointer: str) -> None:
    """An authenticated report still needs an exact resolvable pointer."""
    identifier = occurrence_id(DIGEST, pointer)
    with pytest.raises(EvidenceError):
        explain_record(
            identifier, record(pointer=pointer, occurrence=identifier), REPORT
        )


@pytest.mark.parametrize(
    "raw",
    [
        b'{"a":1,"a":2}',
        b'{"x":{"a":1,"a":1}}',
        b'{"x":NaN}',
        b'{"x":Infinity}',
        b'{"x":1e9999}',
        rb'{"x":"\ud800"}',
        b'{"x":"\xff"}',
    ],
)
def test_invalid_report(raw: bytes) -> None:
    """Even matching hashes cannot admit malformed JSON."""
    raw_digest = digest(raw)
    identifier = occurrence_id(raw_digest, "/x")
    with pytest.raises((EvidenceError, UnicodeError)):
        explain_record(
            identifier,
            record(pointer="/x", occurrence=identifier, report_digest=raw_digest),
            raw,
        )


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("schema_version", True),
        ("schema_version", 2),
        ("unexpected", 0),
        ("report_digest", "changed"),
        ("occurrence", "other"),
        ("evaluated_at", "2026-01-02"),
        ("pointer", 3),
        ("pointer", " "),
        ("grants", {}),
        ("grants", [None]),
        ("grants", [{}]),
        ("evidence_gaps", [None]),
        ("unmatched_withdrawals", [False]),
    ],
)
def test_invalid_sidecar(key: str, value: object) -> None:
    """Substituting the wrong schema or record must fail closed."""
    with pytest.raises(EvidenceError):
        explain_record(occurrence_id(DIGEST, POINTER), record(**{key: value}), REPORT)


def test_no_grants() -> None:
    """Null resolves, no grants match and the private report stays private."""
    raw = explain_record(occurrence_id(DIGEST, POINTER), record(), REPORT)
    assert b"private-canary" not in raw, "Report value leaked"
    assert json.loads(raw) == {
        **json.loads(record()),
        "accepted": False,
        "complete": True,
    }, "Unexpected empty-policy rendering"


@given(st.text(max_size=60))
def test_pointer_round_trip(key: str) -> None:
    """Object keys retain their literal meaning across pointer escaping."""
    pointer = "/" + key.replace("~", "~0").replace("/", "~1")
    raw = json.dumps({key: [42]}).encode()
    report_digest = digest(raw)
    identifier = occurrence_id(report_digest, pointer)
    sidecar = record(
        report_digest=report_digest, pointer=pointer, occurrence=identifier
    )
    result = explain_record(identifier, sidecar, raw)
    assert json.loads(result)["pointer"] == pointer, "Key did not round-trip"
    assert explain_record(identifier, sidecar, raw) == result, "Replay changed bytes"


@pytest.mark.parametrize(
    "mode", ["missing", "fifo", "symlink", "directory", "large", "changed", "different"]
)
def test_read_failure(
    tmp_path: pathlib.Path, mode: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Refuse inconsistent and unsafe inputs without emitting their values."""
    source = tmp_path / "secret-path"
    sidecar = tmp_path / "record"
    sidecar.write_bytes(record())
    identifier = occurrence_id(DIGEST, POINTER)
    match mode:
        case "fifo":
            os.mkfifo(source)
        case "symlink":
            target = tmp_path / "valid-report"
            target.write_bytes(REPORT)
            source.symlink_to(target)
        case "directory":
            source.mkdir()
        case "large":
            with source.open("wb") as stream:
                stream.truncate(33 * 1024 * 1024)
        case "changed":
            source.write_bytes(REPORT + b" ")
        case "different":
            source.write_bytes(REPORT)
            identifier = "secret-canary"
    with pytest.raises(SystemExit) as caught:
        explain(identifier, sidecar=str(sidecar), report=str(source))
    assert caught.value.code == 2, "Unsafe evidence did not fail incomplete"
    assert capsys.readouterr() == ("", "incomplete_evidence\n"), (
        "Evidence diagnostic leaked data"
    )


@pytest.mark.parametrize(
    "arguments",
    [[], ["--private-canary"], ["id", "--report"], ["id", "--reader", "fake"]],
)
def test_cli_usage(
    arguments: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Invalid options and omitted values share one sanitized usage boundary."""
    monkeypatch.setattr(sys, "argv", ["jobsworth", "explain", *arguments])
    assert_exit_status(3)
    output = capsys.readouterr()
    assert not output.out, "Invalid requests yielded an explanation"
    assert output.err == "invalid_request\n", "Usage diagnostic reflected input"


def test_render(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A verified rejection renders successfully."""
    source = tmp_path / "report"
    source.write_bytes(REPORT)
    sidecar = tmp_path / "record"
    sidecar.write_bytes(record())
    explain(occurrence_id(DIGEST, POINTER), sidecar=str(sidecar), report=str(source))
    output = capsys.readouterr()
    assert not output.err, "Unexpected error on valid input"
    assert json.loads(output.out)["accepted"] is False, "Empty policy accepted"


def test_rehashed_replacement() -> None:
    """A writer updating both digests still cannot reuse the original ID."""
    changed = REPORT + b" "
    replacement = digest(changed)
    updated = record(
        report_digest=replacement, occurrence=occurrence_id(replacement, POINTER)
    )
    with pytest.raises(EvidenceError):
        explain_record(occurrence_id(DIGEST, POINTER), updated, changed)


def test_same_report_different_pointer() -> None:
    """Two resolvable pointers in one report cannot share an occurrence."""
    changed = "/a~1b/~0/1"
    with pytest.raises(EvidenceError):
        explain_record(occurrence_id(DIGEST, POINTER), record(pointer=changed), REPORT)


@pytest.mark.parametrize("case", [(RuntimeError, 4), (KeyboardInterrupt, 130)])
def test_explain_failure_streams(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: pathlib.Path,
    case: tuple[type[BaseException], int],
) -> None:
    """Reserve stdout for verified explanations even on unexpected failure."""
    failure, status = case
    path = tmp_path / "private-id"
    path.write_bytes(REPORT)
    args = [
        "jobsworth",
        "explain",
        "private-id",
        "--report",
        str(path),
        "--sidecar",
        str(path),
    ]
    monkeypatch.setattr(sys, "argv", args)
    with mock.patch.object(
        explain_command, "explain_record", side_effect=failure("canary")
    ) as boundary:
        assert_exit_status(status)
    boundary.assert_called_once_with("private-id", REPORT, REPORT)
    output = capsys.readouterr()
    assert not output.out, "Unexpected failure polluted the explanation stream"
    expected = "internal_error\n" if status == 4 else ""
    assert output.err == expected, "Unexpected diagnostic or private value"


@pytest.mark.parametrize("changed", [False, True])
def test_main_explanation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    *,
    changed: bool,
) -> None:
    """The real parser verifies both paths before returning a decision."""
    report = tmp_path / "secret-path"
    report.write_bytes(REPORT + (b" " if changed else b""))
    sidecar = tmp_path / "sidecar"
    sidecar.write_bytes(record())
    identifier = occurrence_id(DIGEST, POINTER)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "jobsworth",
            "explain",
            identifier,
            "--report",
            str(report),
            "--sidecar",
            str(sidecar),
        ],
    )
    if changed:
        assert_exit_status(2)
        assert capsys.readouterr() == ("", "incomplete_evidence\n"), (
            "Unsafe evidence failure"
        )
    else:
        assert_exit_status(0)
        output = capsys.readouterr()
        assert not output.err, "Valid explanation wrote diagnostics"
        assert json.loads(output.out)["accepted"] is False, "Rejection lost"
        assert json.loads(output.out)["occurrence"] == identifier, (
            "Wrong record selected"
        )


@given(st.data(), st.lists(st.booleans(), max_size=12), st.text(max_size=20))
def test_nested_duplicate(data: st.DataObject, layers: list[bool], name: str) -> None:
    """Reject duplicate object members at varied positions and depths."""
    siblings = data.draw(st.lists(st.text(max_size=12), unique=True, max_size=8))
    keys = [key for key in siblings if key != name]
    keys.insert(data.draw(st.integers(0, len(keys))), name)
    valid = dict.fromkeys(keys, 0)
    keys.insert(data.draw(st.integers(0, len(keys))), name)
    raw = "{" + ",".join(json.dumps(key) + ":0" for key in keys) + "}"
    control = json.dumps(valid)
    for array in layers:
        prefix, suffix = ("[null,", "]") if array else ('{"nested":', "}")
        raw = prefix + raw + suffix
        control = prefix + control + suffix
    assert decode_json(control.encode()) == json.loads(control), "valid nesting lost"
    with pytest.raises(EvidenceError):
        decode_json(raw.encode())


@given(st.data(), st.integers(1, 100))
def test_array_indices(data: st.DataObject, size: int) -> None:
    """Only canonical, in-range decimal indices reach the selected child."""
    index = data.draw(st.integers(0, size - 1))
    raw = json.dumps([{str(i): i} for i in range(size)]).encode()
    child = verify_pointer(raw, f"/{index}/{index}")
    assert child == index, "Resolved the wrong array member"
    for invalid in (
        f"0{index}",
        f"-{index}",
        f"+{index}",
        str(size),
        str(size * 100),
        "\u0661",
        "9" * 5000,
    ):
        with pytest.raises(EvidenceError):
            verify_pointer(raw, f"/{invalid}")


@given(
    st.data(),
    st.lists(st.tuples(st.booleans(), st.booleans()), max_size=20),
    st.lists(st.text(min_size=1, max_size=12), max_size=6),
)
def test_grant_predicates(
    data: st.DataObject, facts: list[tuple[bool, bool]], gaps: list[str]
) -> None:
    """A rejection never cancels a match or repairs an evidence gap."""
    outcomes = tuple(
        GrantOutcome(scope_matched=scope, reasons=("expired",) if rejected else ())
        for scope, rejected in facts
    )
    expected = any(scope and not rejected for scope, rejected in facts)
    assert any_grant_matches(outcomes) is expected, "overlap mismatch"
    permuted = tuple(data.draw(st.permutations(outcomes)))
    assert any_grant_matches(permuted) is expected, "order dependence"
    match = GrantOutcome(scope_matched=True, reasons=())
    refusal = GrantOutcome(scope_matched=True, reasons=("withdrawn",))
    assert any_grant_matches((*outcomes, match, refusal)), "rejection cancelled match"
    assert evidence_complete(tuple(gaps)) is (len(gaps) == 0), "incorrect completeness"


def test_fifo_rejected_before_stream_open(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Empty reads from a nonblocking pipe must never reach the decoder."""
    fifo = tmp_path / "private-pipe"
    os.mkfifo(fifo)
    with pytest.raises(EvidenceError):
        explain_command._read(str(fifo), 1024)
    reader = mock.Mock(side_effect=EvidenceError)
    with pytest.raises(SystemExit) as caught:
        explain_command.explain("id", sidecar=str(fifo), report="unused", reader=reader)
    reader.assert_called_once_with(str(fifo), 1024 * 1024)
    assert caught.value.code == 2, "A pipe cannot supply complete evidence"
    assert not capsys.readouterr().out, "A pipe cannot produce an explanation"
