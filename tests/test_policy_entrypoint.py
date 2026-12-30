"""Verify the installed policy and discovery commands in isolated environments.

Check the policy diagnostics and discovery inventory protocol through the
wheel entry point. Import the standalone discovery domain separately to
prove that reconciliation does not load command or filesystem adapters.
"""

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
    lody = str(Path.home() / ".lody")
    environment["PATH"] = os.pathsep.join(
        entry
        for entry in environment.get("PATH", "").split(os.pathsep)
        if entry != lody and not entry.startswith(lody + os.sep)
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
        if expected_status == 3:
            assert "unknown_field" in json.dumps(payload), "Expected diagnostic"
            output = (result.stdout or "") + (result.stderr or "")
            assert "private_key" not in output, "Diagnostic must hide input keys"
            assert "private_value" not in output, "Diagnostic must hide values"


@pytest.mark.parametrize("status", [0, 2, 3, 4])
def test_installed_discovery(
    installed_jobsworth: Path, tmp_path: Path, status: int
) -> None:
    """Installed discovery must preserve the inventory protocol even on failure."""
    config = tmp_path / "private-config"
    fixture = Path(__file__).parent / "fixtures" / "discovery-cargo.toml"
    config.write_bytes(fixture.read_bytes())
    for name in ("Cargo.toml", "Cargo.lock"):
        (tmp_path / name).touch()
    arguments = [str(installed_jobsworth), "discover", ".", "--config", str(config)]
    observed = ["Cargo.lock", "Cargo.toml"]
    diagnostics = []
    match status:
        case 2:
            (tmp_path / "uv.lock").touch()
            observed.append("uv.lock")
            diagnostics.append({"code": "unexpected", "path": "uv.lock"})
        case 3:
            config.write_text("private-option")
            observed = []
            diagnostics.append({"code": "invalid_configuration", "path": ""})
        case 4:
            # Inject only in the isolated interpreter, without production test switches.
            arguments = [
                str(installed_jobsworth.with_name("python")),
                "-I",
                "-c",
                (
                    "from jobsworth import cli, discovery_files\n"
                    "from unittest.mock import patch\n"
                    "with patch.object(discovery_files, 'enumerate_inputs', "
                    "side_effect=RuntimeError('private-option')): cli.main()"
                ),
                *arguments[1:],
            ]
            observed = []
            diagnostics.append({"code": "internal_error", "path": ""})
    result = _run(arguments, tmp_path)
    assert result.exit_code == status, "unexpected discovery status"
    assert not result.stderr, "unexpected discovery stderr"
    expected = {
        "schema_version": 1,
        "coverage": "unverified",
        "observed": observed,
        "diagnostics": diagnostics,
    }
    assert json.loads(result.stdout or "") == expected, "unexpected discovery envelope"


def test_standalone_discovery_domain(installed_jobsworth: Path, tmp_path: Path) -> None:
    """Load the pure reconciler before any command or file adapter."""
    script = (
        "import sys\n"
        "from jobsworth import discovery\n"
        "for name in ('discovery_files', 'discover_command', 'toml_adapter'):\n"
        "    if 'jobsworth.' + name in sys.modules: raise RuntimeError(name)\n"
        "print(discovery.reconcile((), ()).diagnostics[0].code)"
    )
    python = str(installed_jobsworth.with_name("python"))
    result = _run([python, "-I", "-c", script], tmp_path)
    assert result.exit_code == 0, "domain imported an adapter"
    assert (result.stdout or "").strip() == "empty_inventory", "empty input passed"
