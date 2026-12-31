"""Exercise the audit command from native evidence to its exit status."""

import datetime as dt
import json
import typing as typ

import pytest
from fixtures.trivy_witness import FORK, REGISTRY, finding, report, result
from pytest_bdd import given, scenario, then, when

from jobsworth import cli
from jobsworth.explanation_json import digest
from tests.audit_bench import CLEAN, EXPIRY, ROWS, AuditBench, reasons
from tests.tool_support import edit, interruptible

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path

type Capture = pytest.CaptureFixture[str]

_TICK = dt.timedelta(microseconds=1)


@pytest.fixture
def bench(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AuditBench:
    """Supply an audit whose only finding is accepted.

    Returns
    -------
    AuditBench
        A passing arrangement that each test changes once.
    """
    return AuditBench(tmp_path, monkeypatch)


def _tree(root: Path) -> dict[str, bytes]:
    """Read every file below a directory.

    Returns
    -------
    dict[str, bytes]
        Contents by path.
    """
    return {str(path): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def _explain(
    bench: AuditBench, item: dict[str, typ.Any], capsys: Capture
) -> dict[str, typ.Any]:
    """Replay a printed decision through the real command.

    Returns
    -------
    dict[str, Any]
        The verified explanation.
    """
    status = cli.run([
        "explain",
        item["occurrence"],
        f"--record={item['record']}",
        f"--store={bench.root / 'evidence'}",
        f"--source-root={bench.source}",
    ])
    printed = capsys.readouterr()
    assert (status, printed.err) == (0, ""), "a printed decision cannot be replayed"
    return json.loads(printed.out)


def test_accepted_audit(bench: AuditBench, capsys: Capture) -> None:
    """An exact exception clears the gate, and all of its evidence is kept."""
    before = _tree(bench.source)
    summary = bench.audit(capsys)
    assert reasons(summary) == (0, []), "an accepted finding blocked"
    assert bench.readings == [True], "the clock was not read once, after the scan"
    assert _tree(bench.source) == before, "the source tree was changed"
    (target,) = summary["targets"]
    (item,) = target["findings"]
    assert (item["accepted"], item["source"]) == (True, REGISTRY), "wrong decision"
    assert item["usage"] == "selected", "the package was not matched to the graph"
    stored = {digest(data): data for data in _tree(bench.root / "evidence").values()}
    assert {*target["objects"].values(), item["record"]} <= {*stored}, (
        "a named object was not stored"
    )
    native = (bench.root / "report").read_bytes()
    assert stored[target["objects"]["report"]] == native, "the report was changed"
    coverage = json.loads(stored[target["objects"]["coverage"]])
    lock = (bench.source / "Cargo.lock").read_bytes()
    assert coverage["inputs"]["Cargo.lock"] == digest(lock), "wrong lock identity"
    assert (coverage["packages"], coverage["findings"]) == (2, 1), "wrong counts"


def test_clean_audit(bench: AuditBench, capsys: Capture) -> None:
    """Complete evidence without findings needs no exception."""
    bench.trivy(CLEAN)
    summary = bench.audit(capsys)
    assert reasons(summary) == (0, []), "a clean workspace was not clear"
    assert not summary["targets"][0]["findings"], "a finding was invented"


def test_mixed_findings(bench: AuditBench, capsys: Capture) -> None:
    """Accepting one finding cannot hide another in the same package."""
    bench.trivy(report(result(ROWS, finding(), finding("CVE-2099-1"))))
    summary = bench.audit(capsys)
    accepted = [item["accepted"] for item in summary["targets"][0]["findings"]]
    assert (summary["status"], accepted) == (1, [True, False]), "a finding was hidden"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("CVE-2021-25900", "CVE-2021-25901"),
        ('name = "smallvec"', 'name = "smallvec2"'),
        (REGISTRY, FORK),
        ('versions = ["1.6.0"]', 'versions = ["1.6.1"]'),
        ('target_paths = ["."]', 'target_paths = ["nested"]'),
        ('profiles = ["cargo-locked-v1"]', 'profiles = ["python-locked-v1"]'),
        ('state = "active"', 'state = "draft"'),
    ],
)
def test_other_grant(bench: AuditBench, capsys: Capture, old: str, new: str) -> None:
    """A grant that differs in one respect does not accept the finding."""
    edit(bench.ledger, old, new)
    summary = bench.audit(capsys)
    assert summary["status"] == 1, "another occurrence's grant was used"
    (item,) = summary["targets"][0]["findings"]
    assert not item["accepted"], "the finding was accepted"
    assert not _explain(bench, item, capsys)["accepted"], "the record disagrees"


def test_source_twin(bench: AuditBench, capsys: Capture) -> None:
    """A second source of the same version makes the grant unusable."""
    twin = f'[[package]]\nname = "smallvec"\nversion = "1.6.0"\nsource = "{FORK}"\n\n'
    witness = '[[package]]\nname = "witness"'
    edit(bench.source / "Cargo.lock", witness, twin + witness)
    bench.trivy(report(result((ROWS[0], *ROWS), finding())))
    summary = bench.audit(capsys)
    assert reasons(summary) == (2, ["missing_source", "unaccepted"]), (
        "an ambiguous source passed"
    )
    (item,) = summary["targets"][0]["findings"]
    assert (item["accepted"], item["source"]) == (False, None), "a source was guessed"


def _manifest(bench: AuditBench) -> Path:
    """Locate the workspace manifest.

    Returns
    -------
    Path
        A declared input of the witness target.
    """
    return bench.source / "Cargo.toml"


def _undone(bench: AuditBench) -> str:
    """Edit the manifest, then restore its bytes.

    Returns
    -------
    str
        Shell commands for the stand-in Cargo.
    """
    return f'echo >>"{_manifest(bench)}"; truncate -s -1 "{_manifest(bench)}"'


def _expose_store(bench: AuditBench) -> None:
    """Let other users read the evidence directory."""
    (bench.root / "evidence").chmod(0o755)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda bench: bench.trivy(after="exit 1"), "trivy_failed"),
        (
            lambda bench: bench.trivy(report(result(ROWS[:1], finding()))),
            "incomplete_inventory",
        ),
        (lambda bench: bench.cargo("exit 1"), "cargo_failed"),
        (lambda bench: bench.cargo(f'echo >>"{_manifest(bench)}"'), "source_changed"),
        (lambda bench: bench.cargo(_undone(bench)), "source_changed"),
        (lambda bench: bench.cargo(f'rm "{_manifest(bench)}"'), "source_changed"),
        (lambda bench: _manifest(bench).unlink(), "source_unreadable"),
        (_expose_store, "evidence_unretained"),
        (
            lambda bench: edit(
                bench.configuration, '["Cargo.toml"', '["build.rs", "Cargo.toml"'
            ),
            "unexecuted_input",
        ),
        (
            lambda bench: edit(
                bench.configuration, 'vulnerabilities"', 'vulnerabilities", "licences"'
            ),
            "unsupported_capability",
        ),
        (
            lambda bench: edit(
                bench.configuration, "cargo-locked-v1", "python-locked-v1"
            ),
            "unsupported_profile",
        ),
    ],
)
def test_incomplete_audit(
    bench: AuditBench,
    capsys: Capture,
    change: cabc.Callable[[AuditBench], None],
    reason: str,
) -> None:
    """One fault prevents a clear status, although the finding is accepted."""
    change(bench)
    status, named = reasons(bench.audit(capsys))
    assert status == 2, "incomplete evidence was accepted"
    assert reason in named, "the fault was not named"


@pytest.mark.parametrize("mode", ["live", "pinned"])
def test_other_authority(bench: AuditBench, capsys: Capture, mode: str) -> None:
    """Central authority is refused before any tool starts."""
    ref = "main" if mode == "live" else "a" * 40
    central = f'mode = "{mode}"\nrepository = "x/y"\nref = "{ref}"\npath = "p.toml"'
    edit(bench.configuration, 'mode = "local-only"', central)
    assert reasons(bench.audit(capsys)) == (3, ["unsupported_authority"]), (
        "central authority was replaced by local policy"
    )
    assert not bench.has_run, "a tool ran without admitted policy"


@pytest.mark.parametrize("change", ["missing", "empty", "nul", "unknown"])
def test_invalid_request(bench: AuditBench, capsys: Capture, change: str) -> None:
    """A malformed request is refused without echoing it."""
    arguments = bench.arguments()
    arguments = {
        "missing": arguments[:-2],
        "empty": [*arguments[:-1], ""],
        "nul": [*arguments[:-1], "SECRET\0"],
        "unknown": [*arguments, "--now=SECRET"],
    }[change]
    status = cli.run(arguments)
    assert (status, *capsys.readouterr()) == (3, "", "invalid_request\n"), (
        "a malformed request was not refused privately"
    )
    assert not bench.has_run, "a tool ran for a malformed request"


def test_retained_partial_evidence(bench: AuditBench, capsys: Capture) -> None:
    """Evidence that was collected before a source change is kept."""
    bench.cargo(f'rm "{_manifest(bench)}"')
    target = bench.audit(capsys)["targets"][0]
    assert {"report", "metadata"} <= {*target["objects"]}, "native evidence was lost"
    assert _explain(bench, target["findings"][0], capsys)["accepted"], (
        "the decision was lost"
    )


def test_nested_workspace(bench: AuditBench, capsys: Capture) -> None:
    """Cargo's home must be outside the source tree, not only the workspace."""
    bench.nest()
    assert reasons(bench.audit(capsys)) == (0, []), "a nested workspace was refused"
    bench.home = bench.source / "vendor"
    bench.home.mkdir()
    status, named = reasons(bench.audit(capsys))
    assert status == 2, "Cargo could read the project's settings"
    assert "cargo_home_in_source" in named, "the fault was not named"


def test_interrupted_audit(bench: AuditBench, capsys: Capture) -> None:
    """An interrupt stops the running tool and prints no result."""
    bench.cargo(f'sleep 0.2\nkill -INT "$PPID"\nsleep 5\ntouch "{bench.root}/survived"')
    with interruptible():
        status = cli.run(bench.arguments())
    assert (status, *capsys.readouterr()) == (130, "", ""), (
        "an interrupted audit gave a result"
    )
    assert not (bench.root / "survived").exists(), "Cargo ran to completion"


def test_internal_fault(
    bench: AuditBench, monkeypatch: pytest.MonkeyPatch, capsys: Capture
) -> None:
    """An unexpected fault has its own status and discloses nothing."""

    def fail() -> dt.datetime:
        """Fail with a private path in the message.

        Raises
        ------
        RuntimeError
            Always.
        """
        raise RuntimeError(str(bench.root))

    monkeypatch.setattr("jobsworth.audit_command.utc_now", fail)
    assert (cli.run(bench.arguments()), *capsys.readouterr()) == (
        4,
        "",
        "internal_error\n",
    ), "a fault was disclosed or took another status"


@scenario(
    "features/audit.feature",
    "An accepted finding stops the gate again when its grant expires",
)
def test_expiry() -> None:
    """Bind the published expiry scenario to the real command."""


@given("a workspace whose only finding has a reviewed local exception")
def reviewed(bench: AuditBench) -> None:
    """Confirm that the witness exception expires at the expected instant."""
    assert f'expires_at = "{EXPIRY:%Y-%m-%dT%H:%M:%SZ}"' in bench.ledger.read_text(
        encoding="utf-8"
    ), "the witness has another expiry"


@when(
    "it is audited just before, exactly at and just after the expiry",
    target_fixture="summaries",
)
def audited(bench: AuditBench, capsys: Capture) -> list[dict[str, typ.Any]]:
    """Audit three times, one microsecond apart.

    Returns
    -------
    list[dict[str, Any]]
        All summaries in order.
    """
    summaries = []
    for instant in (EXPIRY - _TICK, EXPIRY, EXPIRY + _TICK):
        bench.set_clock(instant)
        summaries.append(bench.audit(capsys))
    return summaries


@then("only the first audit is clear")
def blocked(summaries: list[dict[str, typ.Any]]) -> None:
    """Treat the expiry instant itself as already too late."""
    assert [item["status"] for item in summaries] == [0, 1, 1], "wrong expiry boundary"


@then("every decision can still be explained")
def explained(
    bench: AuditBench, summaries: list[dict[str, typ.Any]], capsys: Capture
) -> None:
    """Require each record to keep the decision made at its own instant."""
    items = [summary["targets"][0]["findings"][0] for summary in summaries]
    replayed = [_explain(bench, item, capsys)["accepted"] for item in items]
    assert replayed == [True, False, False], "a later audit changed an earlier decision"
