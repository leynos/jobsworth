"""Wire-level witnesses and exact rejection diagnostics for the TOML adapter.

These cases exercise CLI dispatch and admitted configuration shapes.
Generated domain invariants live in the property module.
"""

import json
import typing as typ

if typ.TYPE_CHECKING:
    from pathlib import Path

import pytest
from test_policy_documents import CONFIG, LEDGER, PACKAGE_SUBJECT

from jobsworth.cli import app
from jobsworth.toml_adapter import check_documents


@pytest.mark.parametrize("mode", ["live", "pinned"])
def test_authority_modes_admit_valid_witnesses(mode: str) -> None:
    """Both remote trust modes have satisfiable structural preconditions."""
    ref = "a" * 40 if mode == "pinned" else "main"
    authority = (
        f'mode = "{mode}"\nrepository = "example/policy"\n'
        f'ref = "{ref}"\npath = "policy.toml"'
    )
    assert not check_documents([CONFIG.replace('mode = "local-only"', authority)]), (
        "Must admit"
    )


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        ('kind = "repository"', "invalid_scope"),
        ('kind = "group"\ngroups = []', "empty_selector"),
    ],
)
def test_incomplete_central_selectors(scope: str, expected: str) -> None:
    """Incomplete central selectors cannot become global acceptance."""
    document = LEDGER.replace("local-exceptions", "central-exceptions")
    (error,) = check_documents([document.replace('kind = "local"', scope)])
    pointer = "/exceptions/0/scope" + (
        "/groups" if expected == "empty_selector" else ""
    )
    assert (error.code, error.location) == (expected, pointer), "Wrong diagnostic"


def test_duplicate_target_ids_are_rejected() -> None:
    """Display metadata remains unambiguous in an accepted inventory."""
    (error,) = check_documents([CONFIG + CONFIG[CONFIG.index("[[targets]]") :]])
    assert (error.code, error.location) == ("duplicate_id", "/targets/1/id"), "Wrong ID"


def test_cli_success_dispatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Cyclopts dispatch preserves successful admission and versioned JSON."""
    path = tmp_path / "valid.toml"
    path.write_text(CONFIG, encoding="utf-8")
    with pytest.raises(SystemExit) as result:
        app(["policy", "check", str(path)])
    assert result.value.code == 0, "Must succeed"
    expected = {"schema_version": 1, "valid": True, "diagnostics": []}
    assert json.loads(capsys.readouterr().out) == expected, "Wrong envelope"


def test_package_category_must_be_vulnerability() -> None:
    """The complementary package/category contradiction is rejected exactly."""
    document = LEDGER[: LEDGER.index("[exceptions.match.subject]")] + PACKAGE_SUBJECT
    (error,) = check_documents([document])
    assert (error.code, error.location) == (
        "invalid_field",
        "/exceptions/0/category",
    ), "Wrong category"
