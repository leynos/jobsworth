"""Run the published Bun preview against temporary lock and manifest pairs.

The integration test and bun.feature share the exact Python fence and runner.
Only the supplied documents change between the two inventory calls.
"""

import json
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest
from pytest_bdd import given as precondition
from pytest_bdd import scenario, then

_GUIDE = Path(__file__).resolve().parents[1] / "docs" / "users-guide.md"
_MARKER = "<!-- tested-example: bun-inventory -->"
_FENCE = "```python"


def _example(document: str) -> str:
    """Extract the single marked Python example from the Bun preview.

    Returns
    -------
    str
        The published source, including its final newline.
    """
    section = document.partition("## Bun text inventory preview\n")[2]
    lines = section.partition("\n## ")[0].splitlines()
    assert lines.count(_MARKER) == 1, "missing or repeated example identifier"
    start = lines.index(_MARKER) + 1
    fences = [i for i, line in enumerate(lines) if line.startswith("```")]
    assert len(fences) == 2, "unmarked or unterminated fence"
    opening, closing = fences
    assert opening == start, "unmarked Python fence"
    assert lines[opening] == _FENCE, "expected Python example"
    assert lines[closing] == "```", "unterminated example"
    return "\n".join(lines[opening + 1 : closing]) + "\n"


@pytest.mark.parametrize(
    "replacement",
    ["", _MARKER + "\n" + _MARKER, _MARKER + "\n", _MARKER + "\n```"],
)
def test_invalid_example(replacement: str) -> None:
    """Reject missing, repeated, displaced and extra fence markers."""
    guide = _GUIDE.read_text(encoding="utf-8")
    with pytest.raises(AssertionError):
        _example(guide.replace(_MARKER, replacement))


def _preview(tmp_path: Path, group: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run the user guide on an absent package, e.g. an omitted optional root."""
    root = {"name": "preview", group: {"absent": "1.0.0"}}
    lock = {
        "configVersion": 1,
        "lockfileVersion": 1,
        "workspaces": {"": root},
        "packages": {},
    }
    script = tmp_path / "example.py"
    script.write_text(_example(_GUIDE.read_text(encoding="utf-8")), encoding="utf-8")
    (tmp_path / "bun.lock").write_text(json.dumps(lock), encoding="utf-8")
    (tmp_path / "package.json").write_text(json.dumps(root), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    spec = spec_from_file_location("bun_guide_example", script)
    assert spec is not None, "example has no module specification"
    assert spec.loader is not None, "example has no source loader"
    spec.loader.exec_module(module_from_spec(spec))


def test_optional_preview(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An omitted optional root can have no slots and no missing edge."""
    _preview(tmp_path, "optionalDependencies", monkeypatch)
    assert capsys.readouterr().out == "0 () ()\n", "optional root reported missing"


@scenario("features/bun.feature", "Inspecting a lock with a missing direct dependency")
def test_required_preview() -> None:
    """Keep the documented missing-root diagnostic observable."""


@precondition(
    "a Bun lock without its required package", target_fixture="missing_package"
)
def missing_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> str:
    """Run the same example with a required direct dependency.

    Returns
    -------
    str
        The printed inventory for the incomplete lock.
    """
    _preview(tmp_path, "dependencies", monkeypatch)
    return capsys.readouterr().out


@then("the published inventory example reports the missing root")
def check_preview(missing_package: str) -> None:
    """Preserve both the gap and the owner of the edge."""
    expected = "0 ('missing-edge',) (('', 'absent'),)\n"
    assert missing_package == expected, "missing root hidden"
