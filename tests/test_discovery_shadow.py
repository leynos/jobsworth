"""Replay the private discovery workflow against contradictory checkouts.

The contract tests bind checkout identities and command paths to the actual
workflow. Process tests use the installed CLI and no network or credentials.
"""

import os
import shlex
import sys
import tempfile
import typing as typ
from pathlib import Path

import hypothesis.strategies as st
import pytest
import yaml
from cuprum import ExecutionContext, Program, ProgramCatalogue, scoped, sh
from cuprum.context import EnvMode
from hypothesis import given, settings

_WORKFLOW = Path(__file__).parents[1] / ".github/workflows/discovery-shadow.yml"
_INSTALL = "uv sync --frozen --no-dev --no-editable --no-cache"
_UV = "astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951"
_PYTHON = "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0"
_CHECKOUT = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
_TOOL = "d8f94cf98ccac5edc7a561697307e4b5cced5335"
_CONFIG = """schema_version = 1
repository = "github.com/example/product"
local_exceptions = "jobsworth.exceptions.toml"

[authority]
mode = "local-only"

[[targets]]
id = "rust-root"
path = "."
inputs = ["Cargo.toml", "Cargo.lock"]
profile = "cargo-locked-v1"
required_capabilities = ["dependency-vulnerabilities"]
"""
_ADDITION = """
[[targets]]
id = "go-root"
path = "."
inputs = ["go.mod"]
profile = "go-mod-v1"
required_capabilities = ["dependency-vulnerabilities"]
"""
_LEDGER = """schema_version = 1
document_type = "local-exceptions"
namespace = "local"
exceptions = []
"""


def _definition() -> dict[str, typ.Any]:
    """Load the call contract, for example to replay its final step.

    Returns
    -------
        The parsed YAML workflow.
    """
    return yaml.safe_load(_WORKFLOW.read_text(encoding="utf-8"))


def test_checkout_contract() -> None:
    """Bind the runner to immutable, separate trees and minimal permissions."""
    definition = _definition()
    assert definition["on"] == {"workflow_call": None}, "Calls only"
    assert definition["permissions"] == {"contents": "read"}, "Read only"
    job = definition["jobs"]["inventory"]
    assert job["if"] == "github.event_name == 'pull_request'", "PR only"
    tool, python, uv, install, base, head, replay = job["steps"]
    for step, path, ref in (
        (tool, "tool", _TOOL),
        (base, "base", "${{ github.event.pull_request.base.sha }}"),
        (head, "proposed", "${{ github.event.pull_request.head.sha }}"),
    ):
        assert step["uses"] == _CHECKOUT, "Use the vetted checkout action"
        expected = {
            "path": path,
            "ref": ref,
            "persist-credentials": False,
            "lfs": False,
            "submodules": False,
        }
        if path == "tool":
            expected["repository"] = "leynos/jobsworth"
        assert step["with"] == expected, "Isolate each checkout"
    assert python["uses"] == _PYTHON, "Pin Python setup"
    assert python["with"] == {"python-version": "3.14.7"}, "Pin CPython"
    assert uv["uses"] == _UV, "Pin uv setup"
    assert uv["with"] == {"version": "0.13.2", "enable-cache": False}, "Pin uv"
    assert install["working-directory"] == "tool", "Install trusted code"
    assert install["run"] == _INSTALL, "Install only the frozen runtime"
    assert replay["shell"] == "bash", "Replay requires Bash"


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """Provide one fresh workspace for each fixed scenario.

    Returns
    -------
        Separate tool, base and proposed directories.
    """
    return _workspace(tmp_path)


def _workspace(tmp_path: Path) -> Path:
    """Construct independent trees and a proposed command sentinel.

    Returns
    -------
        The isolated runner workspace.
    """
    for name in ("base", "proposed"):
        tree = tmp_path / name
        tree.mkdir()
        (tree / "jobsworth.toml").write_text(_CONFIG, encoding="utf-8")
        (tree / "jobsworth.exceptions.toml").write_text(_LEDGER, encoding="utf-8")
    proposed = tmp_path / "proposed"
    for filename in ("Cargo.toml", "Cargo.lock"):
        (proposed / filename).touch()
    decoy = proposed / "jobsworth"
    marker = shlex.quote(str(tmp_path / "executed"))
    decoy.write_text(f"#!/bin/sh\ntouch {marker}\nexit 99\n", encoding="utf-8")
    decoy.chmod(0o700)
    tool = tmp_path / "tool/.venv"
    tool.parent.mkdir()
    tool.symlink_to(Path(sys.executable).parents[1], target_is_directory=True)
    return tmp_path


def _status(root: Path, *, substitute: bool = False) -> int:
    """Replay the workflow, for example expecting two on a new input.

    Returns
    -------
        The exit code of the literal workflow command.
    """
    script = _definition()["jobs"]["inventory"]["steps"][-1]["run"]
    if substitute:
        script = script.replace("base/jobsworth.toml", "proposed/jobsworth.toml")
    bash = Program("/bin/bash")
    catalogue = ProgramCatalogue.from_programs(bash, name="discovery-shadow")
    context = ExecutionContext(
        cwd=root, env={"PATH": os.defpath}, env_mode=EnvMode.REPLACE
    )
    with scoped(catalogue=catalogue):
        result = sh.make(bash)("-eo", "pipefail", "-c", script).run_sync(
            context=context, timeout=30
        )
    messages = {
        0: "Inventory agrees (exit 0)",
        2: "Inventory incomplete (exit 2)",
        3: "Invalid configuration or policy (exit 3)",
        4: "Internal error (exit 4)",
        130: "Interrupted (exit 130)",
    }
    expected = messages.get(result.exit_code, "Unexpected command failure")
    assert (result.stdout, result.stderr) == (expected + "\n", ""), (
        "Only the fixed status may be public"
    )
    assert not (root / "executed").exists(), "The proposed executable must never run"
    return result.exit_code


def test_proposal_cannot_admit_new_input(checkout: Path) -> None:
    """Changing authority is the only way this new file can be admitted."""
    head = checkout / "proposed"
    (head / "jobsworth.exceptions.toml").write_text("private!", encoding="utf-8")
    assert _status(checkout) == 0, "Head policy cannot invalidate base syntax"
    (head / "go.mod").touch()
    (head / "jobsworth.toml").write_text(_CONFIG + _ADDITION, encoding="utf-8")
    assert _status(checkout) == 2, "Base inventory must reject the new module"
    assert _status(checkout, substitute=True) == 0, "Head must pass"
    (checkout / "base/jobsworth.exceptions.toml").write_text(
        "private!", encoding="utf-8"
    )
    assert _status(checkout) == 3, "Invalid base policy takes precedence"


@pytest.mark.parametrize("filename", ["jobsworth.toml", "jobsworth.exceptions.toml"])
def test_missing_or_linked_authority(checkout: Path, filename: str) -> None:
    """The proposed tree cannot supply either missing authority document."""
    document = checkout / "base" / filename
    document.unlink()
    assert _status(checkout) == 3, "Missing base authority must fail"
    document.symlink_to(checkout / "proposed" / filename)
    assert _status(checkout) == 3, "Linked base authority must fail"


def test_malformed_base_config_precedes_inventory_mismatch(checkout: Path) -> None:
    """An invalid base configuration must outrank new proposed inputs."""
    (checkout / "proposed/go.mod").touch()
    assert _status(checkout) == 2, "Prove the inventory mismatch independently"
    (checkout / "base/jobsworth.toml").write_text("private!", encoding="utf-8")
    assert _status(checkout) == 3, "Reject malformed configuration before discovery"


@settings(max_examples=8, deadline=65_000)
@given(
    inputs=st.frozensets(st.sampled_from(("Cargo.toml", "Cargo.lock", "go.mod"))),
    documents=st.tuples(st.binary(max_size=64), st.binary(max_size=64)),
    invalid=st.sampled_from(("jobsworth.toml", "jobsworth.exceptions.toml")),
    suffix=st.binary(max_size=64),
)
def test_authority_precedence(
    inputs: frozenset[str], documents: tuple[bytes, bytes], invalid: str, suffix: bytes
) -> None:
    """Use a fresh tree per example and the workflow replay's 30-second timeout."""
    with tempfile.TemporaryDirectory() as directory:
        root = _workspace(Path(directory))
        proposed = root / "proposed"
        expected = {"Cargo.toml", "Cargo.lock"}
        for name in expected - inputs:
            (proposed / name).unlink()
        for name in inputs - expected:
            (proposed / name).touch()
        (proposed / "jobsworth.toml").write_bytes(documents[0])
        (proposed / "jobsworth.exceptions.toml").write_bytes(documents[1])
        assert _status(root) == (0 if inputs == expected else 2), (
            "Only recognized inventory differences matter"
        )
        (root / "base" / invalid).write_bytes(b"\x00" + suffix)
        assert _status(root) == 3, "Malformed base TOML must take precedence"


def test_masked_proposed_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The marker must catch execution even if a shell discards its status."""
    root = tmp_path / "caller's workspace"
    root.mkdir()
    _workspace(root)
    assert _status(root) == 0, "The original workflow must pass"
    definition = _definition()
    step = definition["jobs"]["inventory"]["steps"][-1]
    step["run"] = "proposed/jobsworth --version || true\n" + step["run"]
    monkeypatch.setattr(sys.modules[__name__], "_definition", lambda: definition)
    with pytest.raises(AssertionError, match="The proposed executable must never run"):
        _status(root)
    assert (root / "executed").is_file(), "Missing independent execution marker"


@pytest.mark.parametrize(
    ("command", "status"),
    [
        ("policy", 3),
        ("policy", 130),
        ("discover", 2),
        ("discover", 4),
        ("discover", 130),
        ("discover", 42),
        ("discover", 0),
    ],
)
def test_private_streams(checkout: Path, command: str, status: int) -> None:
    """A noisy tool can affect the exit status but cannot supply log text."""
    environment = checkout / "tool/.venv"
    assert environment.is_symlink(), "Expected an isolated fixture link"
    environment.unlink()
    binary = environment / "bin/jobsworth"
    binary.parent.mkdir(parents=True)
    binary.write_text(
        "#!/bin/bash\n"
        "echo private-output\n"
        "echo private-error >&2\n"
        "if [[ -e /proc/self/fd/3 ]]; then exit 99; fi\n"
        f'if [[ "$1" == "{command}" ]]; then exit {status}; fi\n'
        "exit 0\n",
        encoding="utf-8",
    )
    binary.chmod(0o700)
    assert _status(checkout) == status, "The original command status was lost"
