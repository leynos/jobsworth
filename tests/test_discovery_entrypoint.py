"""Verify the installed policy and discovery commands in isolated environments.

Check the policy diagnostics and discovery inventory protocol through the
wheel entry point. Import the standalone discovery domain separately to
prove that reconciliation does not load command or filesystem adapters.
"""

import json
from pathlib import Path

import pytest
from test_policy_entrypoint import _run
from test_policy_entrypoint import installed_jobsworth as installed_jobsworth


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
    expected = _envelope(observed, diagnostics)
    assert json.loads(result.stdout or "") == expected, "unexpected discovery envelope"


def test_standalone_discovery_domain(installed_jobsworth: Path, tmp_path: Path) -> None:
    """Load the pure reconciler before any command or file adapter."""
    script = (
        "import sys\n"
        "from jobsworth import discovery\n"
        "for name in ('discovery_files', 'discover_command', 'toml_adapter'):\n"
        "    if 'jobsworth.' + name in sys.modules: raise RuntimeError(name)\n"
        "from jobsworth import inventory_binding\n"
        "for name in ('explanation_json', 'inventory_keys', 'inventory_outcomes'):\n"
        "    if 'jobsworth.' + name in sys.modules: raise RuntimeError(name)\n"
        "print(discovery.reconcile((), ()).diagnostics[0].code)"
    )
    python = str(installed_jobsworth.with_name("python"))
    result = _run([python, "-I", "-c", script], tmp_path)
    assert result.exit_code == 0, "domain imported an adapter"
    assert (result.stdout or "").strip() == "empty_inventory", "empty input passed"


def test_discovery_filename(installed_jobsworth: Path, tmp_path: Path) -> None:
    """A policy filename cannot change the active command's diagnostic format."""
    (tmp_path / "discover").write_text("private-option", encoding="utf-8")
    result = _run([str(installed_jobsworth), "policy", "check", "discover"], tmp_path)
    assert result.exit_code == 3, "Malformed policy file"
    payload = json.loads(result.stdout or "")
    assert payload["valid"] is False, "Keep policy envelope"
    assert "observed" not in payload, "No inventory command selected"
    assert "private-option" not in str(payload), "Hide document values"


@pytest.mark.parametrize(
    "failure",
    [SystemExit("private-option"), RuntimeError("private-option"), KeyboardInterrupt()],
)
def test_discovery_before_binding(
    failure: BaseException, capsys: pytest.CaptureFixture[str]
) -> None:
    """A pre-binding failure must use the registered discovery envelope."""
    from unittest import mock

    from jobsworth import cli

    with mock.patch.object(type(cli.app), "parse_args", side_effect=failure):
        status = cli.run(["discover", "private-path"])
    captured = capsys.readouterr()
    assert not captured.err, "Do not expose private parser input"
    if isinstance(failure, KeyboardInterrupt):
        assert status == 130, "Preserve interruption"
        assert not captured.out, "No invented report"
    else:
        assert status == 4, "Unexpected dispatch failure"
        expected = _envelope([], [{"code": "internal_error", "path": ""}])
        assert json.loads(captured.out) == expected, "Fixed discovery envelope"


def _envelope(
    observed: list[str], diagnostics: list[dict[str, str]]
) -> dict[str, object]:
    """Describe the inventory contract independently of the command.

    Returns
    -------
    dict[str, object]
        For example, even an empty inventory carries unverified coverage.
    """
    return {
        "schema_version": 1,
        "coverage": "unverified",
        "observed": observed,
        "diagnostics": diagnostics,
    }


@pytest.mark.parametrize(
    "failure", [SystemExit("private-canary"), RuntimeError("private-canary")]
)
def test_nested_policy_failure(
    failure: BaseException, capsys: pytest.CaptureFixture[str]
) -> None:
    """Nested policy review keeps its private stderr even before binding."""
    from unittest import mock

    from jobsworth import cli

    with mock.patch.object(type(cli.app), "parse_args", side_effect=failure):
        status = cli.run(["policy", "explain", "--config", "discover"])
    captured = capsys.readouterr()
    assert status == 4, "Unexpected failure during policy review"
    assert not captured.out, "Discovery JSON must not replace private stderr"
    assert captured.err == "internal_error\n", "No argument or exception data"
