"""Wire-level witnesses and exact rejection diagnostics for the TOML adapter.

These cases exercise CLI dispatch, scope admission and direct constructors.
Generated identity and field invariants live in the property module.
"""

import json
import typing as typ

if typ.TYPE_CHECKING:
    from pathlib import Path

import pytest
from test_policy_documents import CONFIG, LEDGER, LEDGER_DATA, PACKAGE_SUBJECT

from jobsworth.cli import app
from jobsworth.policy import Authority, Configuration, PolicyViolationError, Target
from jobsworth.toml_adapter import check_documents


@pytest.mark.parametrize("mode", ["live", "pinned"])
def test_authority_modes_admit_valid_witnesses(mode: str) -> None:
    """Remote authority mode admission is explicit and exact."""
    ref = "a" * 40 if mode == "pinned" else "main"
    authority = (
        f'mode = "{mode}"\nrepository = "example/policy"\n'
        f'ref = "{ref}"\npath = "policy.toml"'
    )
    assert not check_documents([CONFIG.replace('mode = "local-only"', authority)]), (
        "Must admit"
    )
    selectors: dict[str, str | None] = {
        "repository": "example/policy",
        "ref": ref,
        "path": "policy.toml",
    }
    assert Authority(mode, **selectors).mode == mode, "Valid authority"
    for missing in selectors:
        with pytest.raises(PolicyViolationError) as error:
            Authority(mode, **(selectors | {missing: None}))
        assert (error.value.code, error.value.field) == ("missing_field", ()), (
            "Missing selectors"
        )
    if mode == "pinned":
        with pytest.raises(PolicyViolationError) as error:
            Authority(mode, "example/policy", "main", "policy.toml")
        assert (error.value.code, error.value.field) == ("invalid_commit", ("ref",)), (
            "Mutable ref"
        )
    else:
        for field in selectors:
            with pytest.raises(PolicyViolationError) as error:
                Authority("local-only", **{field: "x"})
            assert (error.value.code, error.value.field) == ("unknown_field", ()), (
                "Forbidden selectors"
            )
        document = CONFIG.replace(
            'mode = "local-only"', 'mode = "local-only"\nrepository = "example/policy"'
        )
        (error,) = check_documents([document])
        assert (error.code, error.location) == ("unknown_field", "/authority"), (
            "Forbidden authority"
        )


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        ('kind = "repository"', "invalid_scope"),
        ('kind = "group"\ngroups = []', "empty_selector"),
    ],
)
def test_incomplete_central_selectors(scope: str, expected: str) -> None:
    """Central and local scope selectors cannot broaden grants."""
    document = LEDGER.replace("local-exceptions", "central-exceptions")
    (error,) = check_documents([document.replace('kind = "local"', scope)])
    pointer = "/exceptions/0/scope" + (
        "/groups" if expected == "empty_selector" else ""
    )
    assert (error.code, error.location) == (expected, pointer), "Wrong diagnostic"
    if expected == "empty_selector":
        invalid_scope = ("invalid_scope", "/exceptions/0/scope")
        for document_type, old, new in LEDGER_DATA["scope_cases"]:
            document = LEDGER.replace("local-exceptions", document_type).replace(
                old, new
            )
            (scope_error,) = check_documents([document])
            assert (scope_error.code, scope_error.location) == invalid_scope, (
                "Wrong scope"
            )


def test_duplicate_target_ids_are_rejected() -> None:
    """Accepted inventories keep target identities unique."""
    (error,) = check_documents([CONFIG + CONFIG[CONFIG.index("[[targets]]") :]])
    assert (error.code, error.location) == ("duplicate_id", "/targets/1/id"), "Wrong ID"
    authority = Authority("local-only")
    target = Target(
        "root", ".", ("Cargo.lock",), "cargo-locked-v1", ("dependency-vulnerabilities",)
    )
    config = ("github.com/example/project", "exceptions.toml", authority)
    assert Configuration(*config, (target,)).targets == (target,), "Valid inventory"
    for targets, code, field in (
        ((), "empty_selector", ("targets",)),
        ((target, target), "duplicate_id", ("targets", 1, "identifier")),
    ):
        with pytest.raises(PolicyViolationError) as error:
            Configuration(*config, targets)
        assert (error.value.code, error.value.field) == (code, field), "Wrong inventory"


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


@pytest.mark.parametrize(
    ("before", "after", "field", "code"),
    [
        *[
            ('path = "."', f"path = '{path}'", "path", "invalid_path")
            for path in ("../x", "/abs", "src//x", r"a\b")
        ],
        ('"cargo-locked-v1"', '""', "profile", "expected_nonempty_text"),
        ('["Cargo.lock"]', "[]", "inputs", "empty_selector"),
        (
            '["dependency-vulnerabilities"]',
            "[]",
            "required_capabilities",
            "empty_selector",
        ),
    ],
)
def test_invalid_target_field(before: str, after: str, field: str, code: str) -> None:
    """One malformed field must identify the exact target and reason."""
    assert CONFIG.count(before) == 1, "Mutation must isolate one field"
    (error,) = check_documents([CONFIG.replace(before, after)])
    assert (error.document, error.location, error.code) == (
        0,
        f"/targets/0/{field}",
        code,
    ), "Wrong target diagnostic"


@pytest.mark.parametrize("mode", ["live", "pinned"])
@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("path", "../policy.toml", "invalid_path"),
        ("path", "/policy.toml", "invalid_path"),
        ("repository", " example/policy", "expected_nonempty_text"),
        ("repository", "example/policy ", "expected_nonempty_text"),
    ],
)
def test_invalid_authority_field(mode: str, field: str, value: str, code: str) -> None:
    """A malformed central selector must identify the authority field."""
    selectors = {
        "mode": mode,
        "repository": "example/policy",
        "ref": "a" * 40 if mode == "pinned" else "main",
        "path": "policy.toml",
        field: value,
    }
    block = "\n".join(f'{key} = "{text}"' for key, text in selectors.items())
    (error,) = check_documents([CONFIG.replace('mode = "local-only"', block)])
    assert (error.document, error.location, error.code) == (
        0,
        f"/authority/{field}",
        code,
    ), "Wrong authority diagnostic"
