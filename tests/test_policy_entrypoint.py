"""Verify policy entry points and the end-to-end recorded decision exchange."""

import dataclasses
import datetime as dt
import itertools
import json
import os
import shutil
import sys
import typing as typ
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from cuprum import ExecutionContext, Program, ProgramCatalogue, sh
from cuprum.context.env_overlay import EnvMode
from hypothesis import given as generated
from hypothesis import strategies as st
from pytest_bdd import given, scenario, then, when

from jobsworth.explanation import encode_decision, explain_record
from jobsworth.explanation_json import EvidenceError, digest
from jobsworth.package_evaluation import evaluate_package
from jobsworth.policy import Scope
from tests.cli_support import IDENTIFIER, OCCURRENCE, POINTER, REPORT, recorded_decision
from tests.composition_support import make_ledger
from tests.package_examples import CENTRAL, GRANT, NOW, POLICY

if typ.TYPE_CHECKING:
    import collections.abc as cabc

    from cuprum import CommandResult
from test_policy_documents import CONFIG


def _environment() -> dict[str, str]:
    """Return settings for a clean installed-wheel subprocess.

    Returns
    -------
    dict[str, str]
        Environment without ambient Python or Git overrides.
    """
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("GIT_", "GH_", "GITHUB_", "PYTHON"))
        and key != "BASH_ENV"
    }
    lody = Path.home() / ".lody"
    environment["PATH"] = os.pathsep.join(
        entry
        for entry in environment.get("PATH", "").split(os.pathsep)
        if not Path(entry).is_relative_to(lody)
    )
    return environment


def _run(command: list[str], cwd: Path) -> CommandResult:
    """Run bounded argv, for example the installed command with ``--help``.

    Returns
    -------
    CommandResult
        Captured status and output from the isolated invocation.
    """
    program = Program(command[0])
    catalogue = ProgramCatalogue.from_programs(program, name="wheel-qualification")
    return sh.make(program, catalogue=catalogue)(*command[1:]).run_sync(
        context=ExecutionContext(
            cwd=cwd, env=_environment(), env_mode=EnvMode.REPLACE, timeout=180
        )
    )


@pytest.fixture(scope="module")
def installed_jobsworth() -> cabc.Iterator[Path]:
    """Build a wheel with explicit locked dependency provisioning.

    Yields
    ------
    Path
        The fresh environment's installed console script.
    """
    repository = Path(__file__).resolve().parents[1]
    build_directory = repository / "build"
    build_directory.mkdir(exist_ok=True)
    uv = shutil.which("uv", path=_environment()["PATH"])
    assert uv is not None, "uv must be available to qualify the installed wheel"
    with TemporaryDirectory(dir=build_directory, prefix="policy-entrypoint-") as temp:
        root = Path(temp)
        result = _run(
            [uv, "build", "--offline", "--wheel", "--out-dir", str(root)],
            repository,
        )
        assert result.exit_code == 0, f"Wheel build failed: {result.stderr}"
        wheels = list(root.glob("*.whl"))
        assert len(wheels) == 1, "Expected one built Jobsworth wheel"
        constraints = root / "runtime-constraints.txt"
        venv = root / "venv"
        installer = ["pip", "install", "--python", str(venv / "bin" / "python")]
        commands = (
            [
                "export",
                "--locked",
                "--offline",
                "--no-dev",
                "--no-emit-project",
                "-o",
                str(constraints),
            ],
            ["venv", "--offline", "--python", sys.executable, str(venv)],
            [*installer, "--require-hashes", "-r", str(constraints)],
            [*installer, "--offline", "--no-deps", str(wheels[0])],
            ["pip", "check", "--python", str(venv / "bin" / "python")],
        )
        for arguments in commands:
            result = _run(
                [uv, "--cache-dir", str(root / "cache"), *arguments], repository
            )
            assert result.exit_code == 0, f"Wheel setup failed: {result.stderr}"
        yield venv / "bin" / "jobsworth"


@pytest.mark.parametrize(
    "case",
    [
        (("--help",), None, 0),
        (("policy", "check", "policy.toml"), CONFIG, 0),
        (
            ("policy", "check", "policy.toml"),
            'private_key = "private_value"\n' + CONFIG,
            3,
        ),
    ],
)
def test_installed_policy_cli(
    installed_jobsworth: Path,
    tmp_path: Path,
    case: tuple[tuple[str, ...], str | None, int],
) -> None:
    """The installed command handles help, valid policy and safe rejection."""
    arguments, document, expected_status = case
    if document is not None:
        (tmp_path / "policy.toml").write_text(document, encoding="utf-8")
    result = _run([str(installed_jobsworth), *arguments], tmp_path)
    assert result.exit_code == expected_status, "Installed CLI exit status mismatch"
    if document is not None:
        payload = json.loads(result.stdout or "")
        assert payload["valid"] is (expected_status == 0), "Policy validity mismatch"
        if expected_status == 0:
            assert payload["diagnostics"] == [], "Valid policy must have no errors"
        if expected_status == 3:
            assert "unknown_field" in json.dumps(payload), "Expected diagnostic"
            output = (result.stdout or "") + (result.stderr or "")
            assert "private_key" not in output, "Diagnostic must hide input keys"
            assert "private_value" not in output, "Diagnostic must hide values"
    else:
        assert "Usage: jobsworth" in (result.stdout or ""), "Missing command usage"


@pytest.mark.parametrize(
    ("request_kind", "expected"),
    [("valid", 0), ("changed", 2), ("wrong_id", 2), ("missing", 3), ("unknown", 3)],
)
def test_installed_explanation(
    installed_jobsworth: Path, tmp_path: Path, request_kind: str, expected: int
) -> None:
    """Verify installed parsing, streams and decisions outside the source tree."""
    report = tmp_path / "private-report"
    sidecar = tmp_path / "private-decision"
    sidecar.write_bytes(recorded_decision())
    report.write_bytes(REPORT + (b" " if request_kind == "changed" else b""))
    identifier = "wrong" if request_kind == "wrong_id" else IDENTIFIER
    options = [identifier, "--sidecar", sidecar.name, "--report", report.name]
    arguments = {"missing": [], "unknown": ["--secret-canary"]}.get(
        request_kind, options
    )
    result = _run([str(installed_jobsworth), "explain", *arguments], tmp_path)
    assert result.exit_code == expected, "Unexpected installed explanation status"
    if expected:
        reason = "incomplete_evidence" if expected == 2 else "invalid_request"
        assert not result.stdout, "Failure produced an explanation"
        assert (result.stderr or "").strip() == reason, "Unexpected private diagnostic"
        return
    assert not result.stderr, "Successful replay produced diagnostics"
    value = json.loads(result.stdout or "")
    assert value["occurrence"] == identifier, "Wrong recorded location"
    assert value["accepted"], "Recorded acceptance changed"
    assert value["complete"], "Completeness changed"
    assert value["pointer"] == POINTER, "Pointer changed"
    assert [entry["reasons"] for entry in value["grants"]] == [[], ["draft"]], (
        "Grant reasons lost"
    )
    assert "confidential" not in (result.stdout or ""), "Report content leaked"


@scenario("features/explain.feature", "Preserve independent reasons")
def test_explain_overlap() -> None:
    """A rejected grant cannot disappear behind a match."""


@given("a recorded acceptance and rejection", target_fixture="sidecar")
def overlap_fixture() -> bytes:
    """Record two grants from the actual evaluator.

    Returns
    -------
    bytes
        A deterministic serialized decision.
    """
    return recorded_decision()


@when("I explain the recorded occurrence", target_fixture="rendered")
def render_decision(sidecar: bytes) -> bytes:
    """Render the original recording.

    Returns
    -------
    bytes
        The private explanation, without the raw report.
    """
    return explain_record(IDENTIFIER, sidecar, REPORT)


@then("both grants and the original evidence coordinates remain visible")
def verify_record(rendered: bytes, snapshot: object) -> None:
    """Check selected semantic fields separately from the format snapshot."""
    output = json.loads(rendered)
    assert output["accepted"] is True, "Overlap lost acceptance"
    assert output["complete"] is True, "Complete record marked incomplete"
    assert output["report_digest"] == digest(REPORT), "Report digest changed"
    assert output["pointer"] == POINTER, "Original location changed"
    assert b"confidential" not in rendered, "Private value leaked"
    match, rejection = output["grants"]
    assert match["qualified_id"] == "central:FIX", "Wrong matching ID"
    assert not match["reasons"], "Match has rejection reasons"
    assert rejection["qualified_id"] == "central:OTHER", "Wrong rejected ID"
    assert rejection["reasons"], "No draft rejection"
    for entry in output["grants"]:
        assert entry["owner"] == GRANT.owner, "Owner changed"
        assert entry["expires_at"] == GRANT.expires_at, "Expiry changed"
        assert entry["removal_criteria"] == GRANT.removal_criteria, (
            "Removal criteria changed"
        )
    assert output["grants"] == snapshot, "Grant projection changed"


def test_missing_coordinates() -> None:
    """No ID can be minted for an absent pointer."""
    missing = dataclasses.replace(OCCURRENCE, pointer=None)
    with pytest.raises(EvidenceError):
        encode_decision(evaluate_package(missing, POLICY, NOW))


@pytest.mark.parametrize("field", ["source", "repository", "target_path", "profile"])
def test_missing_identity(field: str) -> None:
    """Incomplete historical decisions remain visible and ineligible."""
    missing = dataclasses.replace(OCCURRENCE, **{field: None})
    sidecar = encode_decision(evaluate_package(missing, POLICY, NOW))
    output = json.loads(explain_record(IDENTIFIER, sidecar, REPORT))
    assert output["complete"] is False, "Missing identity appears complete"
    assert output["accepted"] is False, "Missing identity accepted"
    assert "missing_" + field in output["evidence_gaps"], "Missing identity gap lost"


@pytest.mark.parametrize("change", ["duplicate", "expiry", "shape", "reason"])
def test_invalid_grants(change: str) -> None:
    """A valid earlier match cannot hide malformed later records."""
    value = json.loads(overlap_fixture())
    grants = value["grants"]
    match change:
        case "duplicate":
            grants.append(grants[0])
        case "expiry":
            grants[-1]["expires_at"] = "2026-02-01"
        case "shape":
            grants[-1]["typo"] = True
        case _:
            grants[-1]["reasons"] = [5]
    with pytest.raises(EvidenceError):
        explain_record(IDENTIFIER, json.dumps(value).encode(), REPORT)


def test_record_at_expiry() -> None:
    """A historical record preserves expiry independently of today's date."""
    instant = dt.datetime.fromisoformat(GRANT.expires_at)
    decision = evaluate_package(OCCURRENCE, POLICY, instant)
    raw = explain_record(IDENTIFIER, encode_decision(decision), REPORT)
    output = json.loads(raw)
    assert output["accepted"] is False, "Expiry boundary accepted"
    assert "expired" in output["grants"][0]["reasons"], "Expiry reason lost"


def test_mixed_scope_details() -> None:
    """Trace unknown authority separately from an excluded target."""
    local_scope = Scope("local", ("nested",), ("cargo-locked-v1",))
    grant = dataclasses.replace(GRANT, scope=local_scope)
    local = make_ledger((grant,), namespace="local", is_local=True)
    inputs = dataclasses.replace(POLICY, local=(local,), local_repository=None)
    sidecar = encode_decision(evaluate_package(OCCURRENCE, inputs, NOW))
    output = json.loads(explain_record(IDENTIFIER, sidecar, REPORT))
    assert output["accepted"], "Central match lost"
    assert not output["complete"], "Unknown authority was hidden"
    assert output["evidence_gaps"] == ["scope_unknown"], "Wrong coverage gap"
    rejected = output["grants"][1]
    assert rejected["reasons"] == ["scope_unmatched"], "Wrong scope status"
    assert rejected["scope_reasons"] == ["repository:unknown", "target:unmatched"], (
        "Scope dimensions lost"
    )


@generated(
    states=st.lists(st.sampled_from(("active", "draft", "withdrawn")), max_size=10),
    source=st.sampled_from((OCCURRENCE.source, None)),
    instant=st.sampled_from((NOW, dt.datetime.fromisoformat(GRANT.expires_at))),
)
def test_complete_projection(
    states: list[str], source: str | None, instant: dt.datetime
) -> None:
    """Compare every field against the ordered domain trace before serialization."""
    grants = tuple(
        dataclasses.replace(
            GRANT,
            identifier=f"G{i}",
            state=state,
            owner=f"team-{i}",
            removal_criteria=f"condition {i}",
        )
        for i, state in reversed(list(enumerate(states)))
    )
    central = (dataclasses.replace(CENTRAL, grants=grants),) if grants else ()
    policy = dataclasses.replace(POLICY, central=central)
    decision = evaluate_package(
        dataclasses.replace(OCCURRENCE, source=source), policy, instant
    )
    encoded = encode_decision(decision)
    expected = {
        "schema_version": 1,
        "occurrence": IDENTIFIER,
        "pointer": POINTER,
        "report_digest": digest(REPORT),
        "evaluated_at": decision.evaluated_at.isoformat(),
        "unmatched_withdrawals": list(decision.unmatched_withdrawals),
        "evidence_gaps": list(decision.evidence_gaps),
        "grants": [
            {
                "qualified_id": item.entry.qualified_id,
                "owner": item.entry.grant.owner,
                "expires_at": item.entry.grant.expires_at,
                "removal_criteria": item.entry.grant.removal_criteria,
                "reasons": list(item.reasons),
                "scope_reasons": list(item.entry.scope.reasons),
            }
            for item in decision.assessments
        ],
    }
    assert len(decision.assessments) == len(states), "Fixture lost generated grants"
    assert json.loads(encoded) == expected, "Serialized trace differs from evaluation"
    rendered = explain_record(IDENTIFIER, encoded, REPORT)
    assert json.loads(rendered) == {
        **expected,
        "accepted": decision.is_accepted,
        "complete": decision.is_complete,
    }, "Rendered trace or derived status changed"


def test_inconsistent_scope_projection() -> None:
    """An excluded target cannot be recorded as an unqualified match."""
    data = json.loads(overlap_fixture())
    data["grants"][0]["scope_reasons"] = ["target:unmatched"]
    with pytest.raises(EvidenceError):
        explain_record(IDENTIFIER, json.dumps(data).encode(), REPORT)


@generated(st.lists(st.integers(0, 20), max_size=12))
def test_identifier_order(numbers: list[int]) -> None:
    """Accept exactly the strictly increasing identifier sequences."""
    identifiers = [f"central:G{n}" for n in numbers]
    data = json.loads(overlap_fixture())
    template = data["grants"][0]
    data["grants"] = [template | {"qualified_id": key} for key in identifiers]
    raw = json.dumps(data).encode()
    if any(left >= right for left, right in itertools.pairwise(identifiers)):
        with pytest.raises(EvidenceError):
            explain_record(IDENTIFIER, raw, REPORT)
    else:
        rendered = json.loads(explain_record(IDENTIFIER, raw, REPORT))
        assert rendered["grants"] == data["grants"], "valid identifier order changed"
