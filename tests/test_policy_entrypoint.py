"""Verify installed policy commands and guide examples.

Build and install a wheel, run the published authority example against a
disposable commit and dry-run the repository Make recipe to verify the
workflow opt-in without executing a workflow.
"""

import json
import os
import shlex
import shutil
import sys
import typing as typ
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import pytest_bdd as bdd
from cuprum import ExecutionContext, Program, ProgramCatalogue, sh
from cuprum.context.env_overlay import EnvMode

from tests.authority_support import git
from tests.cli_support import IDENTIFIER, POINTER, REPORT, recorded_decision
from tests.guide_examples import example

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
        and key
        not in {
            "BASH_ENV",
            "MAKEFLAGS",
            "MAKELEVEL",
            "MFLAGS",
            "MAKEFILES",
            "WITH_ACT",
            "RUN_ACT_VALIDATION",
        }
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


def test_installed_cargo_domain(installed_jobsworth: Path, tmp_path: Path) -> None:
    """Import the installed domain before loading any adapter or test fixtures."""
    probe = """
import sys
import sysconfig

sys.path.insert(0, sysconfig.get_path("purelib"))
import jobsworth.cargo_domain as domain

forbidden = {
    "jobsworth.cargo_json", "jobsworth.cargo_graph", "json", "hashlib", "pathlib"
}
loaded = forbidden.intersection(sys.modules)
if loaded:
    raise SystemExit(f"Unexpected domain imports: {sorted(loaded)}")

import jobsworth.cargo_graph as adapter

for name in ("CargoGraph", "CargoPackage", "CargoSelection", "Capture"):
    if getattr(adapter, name) is not getattr(domain, name):
        raise SystemExit(f"Different public class: {name}")
"""
    python = installed_jobsworth.with_name("python")
    result = _run([str(python), "-I", "-S", "-c", probe], tmp_path)
    assert result.exit_code == 0, f"Installed Cargo boundary failed: {result.stderr}"


def test_published_authority(installed_jobsworth: Path, committed_policy: Path) -> None:
    """The shipped Python program prints the fixture commit using the wheel."""
    git(committed_policy, "branch", "-M", "main")
    script = committed_policy / "example.py"
    script.write_text(example("local-authority"), encoding="utf-8")
    python = installed_jobsworth.with_name("python")
    result = _run([str(python), "-I", str(script)], committed_policy)
    assert result.exit_code == 0, result.stderr
    expected = git(committed_policy, "rev-parse", "HEAD")
    assert result.stdout == f"{expected}\n", "Print only the resolved revision"


bdd.scenarios("features/guide.feature")


@bdd.when("I pass the published arguments to Make", target_fixture="make_output")
def run_published_make() -> tuple[bool, bool]:
    """Expand the real recipe without launching pytest or workflow containers.

    Returns
    -------
    tuple[bool, bool]
        Whether pytest receives the opt-in with and without the published flag.
    """
    arguments = example("local-workflow").split()
    assert arguments == ["make", "test", "WITH_ACT=1"], "Unexpected Make invocation"
    repository = Path(__file__).resolve().parents[1]

    def opted_in(command: list[str]) -> bool:
        """Inspect the single pytest invocation, excluding tool availability checks.

        Returns
        -------
        bool
            True when Make sets the workflow environment flag for pytest.
        """
        result = _run([*command, "--dry-run"], repository)
        assert result.exit_code == 0, result.stderr
        recipes = (result.stdout or "").splitlines()
        [pytest_command] = [line for line in recipes if " run -- pytest " in line]
        prefix, _, _ = pytest_command.partition(" run -- pytest ")
        return "RUN_ACT_VALIDATION=1" in prefix.split()

    return opted_in(arguments), opted_in(arguments[:-1])


@bdd.then("the test target receives the workflow opt-in")
def verify_make_flag(make_output: tuple[bool, bool]) -> None:
    """Verify that only the published opt-in enables the workflow."""
    assert make_output == (True, False), "Expected conditional workflow validation"


@pytest.mark.parametrize(
    ("request_kind", "expected"),
    [("valid", 0), ("changed", 2), ("wrong_id", 2), ("missing", 3), ("unknown", 3)],
)
def test_installed_explanation(
    installed_jobsworth: Path, tmp_path: Path, request_kind: str, expected: int
) -> None:
    """Run the published command, checking its streams outside the source tree."""
    report = tmp_path / "original.json"
    sidecar = tmp_path / "decision.json"
    sidecar.write_bytes(recorded_decision())
    report.write_bytes(REPORT + (b" " if request_kind == "changed" else b""))
    identifier = "wrong" if request_kind == "wrong_id" else IDENTIFIER
    published = example("explain-decision").replace("$OCCURRENCE", identifier)
    program, *options = shlex.split(published)
    assert program == "jobsworth", "The guide must run the installed command"
    arguments = {
        "missing": ["explain"],
        "unknown": ["explain", "--secret-canary"],
    }.get(request_kind, options)
    result = _run([str(installed_jobsworth), *arguments], tmp_path)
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
