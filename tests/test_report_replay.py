"""Replay a retained report through the public explanation command."""

import json
import os
import stat
from pathlib import Path

import pytest
from pytest_bdd import given as given_step
from pytest_bdd import scenario, then, when

from jobsworth.cli import run
from jobsworth.explanation_json import occurrence_id
from jobsworth.report_files import ReportFiles
from jobsworth.report_store import RetentionError, recover, retain
from tests.test_explain import DIGEST, POINTER, REPORT, record
from tests.test_report_store import provenance

type Capture = tuple[ReportFiles, str, Path]


def _explain(report: Path) -> int:
    """Run the same CLI invocation against each copy.

    Returns
    -------
    int
        The public status for the selected report.
    """
    return run([
        "explain",
        occurrence_id(DIGEST, POINTER),
        "--sidecar",
        str(report.parent.parent / "decision.json"),
        "--report",
        str(report),
    ])


@scenario("features/report_replay.feature", "Replay requires exact bytes")
def test_retained_explanation() -> None:
    """A later replay must authenticate the same report."""


@given_step("a verified explanation of the original report", target_fixture="original")
def original_report(
    tmp_path: Path,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> bytes:
    """Capture the command output before retention.

    Returns
    -------
    bytes
        The verified explanation.
    """
    report = tmp_path / "source" / "report"
    report.parent.mkdir()
    report.write_bytes(REPORT)
    (tmp_path / "decision.json").write_bytes(record())
    identifier = occurrence_id(DIGEST, POINTER)
    assert _explain(report) == 0, "Original report failed"
    output = capsysbinary.readouterr()
    assert not output.err, "The original report should verify"
    assert json.loads(output.out)["occurrence"] == identifier, "Wrong occurrence"
    return output.out


@when("the report is retained outside the source tree", target_fixture="capture")
def save_report(tmp_path: Path) -> Capture:
    """Switch the CLI input to the retained report.

    Returns
    -------
    Capture
        Store, trusted receipt key and retained file.
    """
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    source = tmp_path / "source"
    store = ReportFiles(root, source)
    key = retain(store, (source / "report").read_bytes(), provenance())
    report = root / ("report-" + DIGEST.removeprefix("sha256:"))
    return store, key, report


@then("the stored report reproduces the explanation byte for byte")
def verify_replay(
    capture: Capture, original: bytes, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    """Compare the verified bytes, provenance and exact CLI streams."""
    store, key, report = capture
    assert recover(store, key) == (REPORT, provenance()), "Wrong capture"
    assert _explain(report) == 0, "Retained report failed"
    assert capsysbinary.readouterr() == (original, b""), "Replay changed"


@then("changing one byte invalidates recovery and explanation")
def reject_change(capture: Capture, capsysbinary: pytest.CaptureFixture[bytes]) -> None:
    """Trailing whitespace preserves JSON meaning while changing its digest."""
    store, key, report = capture
    report.write_bytes(REPORT + b" ")
    with pytest.raises(RetentionError):
        recover(store, key)
    assert _explain(report) == 2, "Changed report accepted"
    output, diagnostic = capsysbinary.readouterr()
    assert not output, "A changed report produced an explanation"
    assert diagnostic == b"incomplete_evidence\n", "Unsafe replay diagnostic"


@pytest.mark.parametrize("failure", [1, 2])
def test_sync_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: int
) -> None:
    """Only the final directory sync failure can leave a complete receipt."""
    root = tmp_path / "objects"
    root.mkdir(mode=0o700)
    source = tmp_path / "source"
    source.mkdir()
    store = ReportFiles(root, source)
    sync = os.fsync
    attempts: list[int] = []

    def interrupt(fd: int) -> None:
        """Fail exactly one directory sync.

        Raises
        ------
        OSError
            At the selected publication boundary.
        """
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            attempts.append(fd)
            if len(attempts) == failure:
                raise OSError("sync")
        sync(fd)

    monkeypatch.setattr(os, "fsync", interrupt)
    with pytest.raises(OSError, match="sync"):
        retain(store, REPORT, provenance())
    objects = {path.name: path.stat().st_ino for path in root.iterdir()}
    assert len(objects) == failure, "Publication crossed a failed sync"
    assert store.get("report", DIGEST) == REPORT, "The report must precede its receipt"
    key = retain(store, REPORT, provenance())
    assert len(attempts) == failure + 2, "Retries must sync both links"
    assert recover(store, key) == (REPORT, provenance()), "Expected full recovery"
    for name, inode in objects.items():
        assert (root / name).stat().st_ino == inode, "Retry replaced an object"
