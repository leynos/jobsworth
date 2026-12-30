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
from jobsworth.policy import (
    Authority,
    Configuration,
    Match,
    PolicyViolationError,
    Target,
)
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
    if mode == "live":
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
        ('id = "root"', 'id = ""', "id", "expected_nonempty_text"),
        ('id = "root"', 'id = "bad id"', "id", "invalid_field"),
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


def _assert_ledger_error(document: str, location: str, code: str) -> None:
    """Expect one exact failure, for example an invalid withdrawal component."""
    (error,) = check_documents([document])
    assert (error.document, error.location, error.code) == (0, location, code), (
        "Wrong ledger diagnostic"
    )


@pytest.mark.parametrize(
    ("field", "replacement", "code"),
    [
        (field, replacement, "invalid_timestamp")
        for field in ("reviewed_at", "expires_at")
        for replacement in ("2026-13-01T00:00:00Z", "2026-01-01T00:00:00")
    ]
    + [
        (field, replacement, code)
        for field in ("issue", "rationale", "removal_criteria")
        for replacement, code in (
            ("", "expected_nonempty_text"),
            (r"x\u0001y", "invalid_text"),
        )
    ],
)
def test_ledger_metadata(field: str, replacement: str, code: str) -> None:
    """Reject an isolated bad value without confusing its sibling fields."""
    changed = _replace_ledger_value(field, f'"{replacement}"')
    _assert_ledger_error(changed, f"/exceptions/0/{field}", code)


@pytest.mark.parametrize(
    ("reference", "code"),
    [
        ("central:", "expected_nonempty_text"),
        (":FIX", "expected_nonempty_text"),
        ("bad id:FIX", "invalid_field"),
        ("central:bad id", "invalid_field"),
    ],
)
def test_qualified_components(reference: str, code: str) -> None:
    """Both components of a withdrawal require valid identifiers."""
    changed = LEDGER.replace(
        "[[exceptions]]", f'withdrawals = ["{reference}"]\n[[exceptions]]', 1
    )
    _assert_ledger_error(changed, "/withdrawals", code)


@pytest.mark.parametrize(
    ("document", "location", "code"),
    [
        (
            LEDGER.partition("[[exceptions]]")[0] + 'exceptions = "x"\n',
            "/exceptions",
            "expected_array",
        ),
        (
            LEDGER.partition("[exceptions.scope]")[0]
            + 'scope = "local"\n[exceptions.match]'
            + LEDGER.partition("[exceptions.match]")[2],
            "/exceptions/0/scope",
            "expected_table",
        ),
    ],
)
def test_ledger_shapes(document: str, location: str, code: str) -> None:
    """A malformed container must identify the exact structural boundary."""
    _assert_ledger_error(document, location, code)


def _replace_ledger_value(field: str, value: str) -> str:
    """Replace exactly one complete TOML field in the shared valid witness.

    Returns
    -------
    str
        A single-field mutation, for example an unsupported subject type.
    """
    (original,) = (
        line for line in LEDGER.splitlines() if line.startswith(f"{field} = ")
    )
    return LEDGER.replace(original, f"{field} = {value}", 1)


@pytest.mark.parametrize(
    ("field", "location"),
    [
        ("document_type", "/document_type"),
        ("type", "/exceptions/0/match/subject/type"),
        ("kind", "/exceptions/0/scope/kind"),
        ("state", "/exceptions/0/state"),
        ("category", "/exceptions/0/category"),
    ],
)
@pytest.mark.parametrize(
    ("value", "code"),
    [
        ('"bogus"', "unsupported_value"),
        ('""', "expected_nonempty_text"),
        ("123", "expected_nonempty_text"),
    ],
)
def test_ledger_discriminators(
    field: str, location: str, value: str, code: str
) -> None:
    """Closed choices distinguish unknown strings from missing usable text."""
    _assert_ledger_error(_replace_ledger_value(field, value), location, code)


@pytest.mark.parametrize("path", ["../x", "/abs", "src//x", r"a\b"])
def test_scope_path_rejection(path: str) -> None:
    """Reject each noncanonical scope path at its own document location."""
    document = LEDGER.replace('target_paths = ["."]', f"target_paths = ['{path}']")
    (error,) = check_documents([document])
    assert (error.code, error.location) == (
        "invalid_path",
        "/exceptions/0/scope/target_paths",
    ), "Scope path must be canonical"


@pytest.mark.parametrize(
    ("field", "value", "location", "code"),
    [
        ("id", "", "id", "expected_nonempty_text"),
        ("id", "bad id", "id", "invalid_field"),
        ("identifier", "checkov:bad-id", "match/identifier", "invalid_field"),
        ("identifier", "checkov:bad id", "match/identifier", "invalid_field"),
        *[
            (
                "content_digest",
                f"sha256:{d}",
                "match/subject/content_digest",
                "invalid_field",
            )
            for d in ("A" * 64, "a" * 63, "a" * 65)
        ],
    ],
)
def test_ledger_identity(field: str, value: str, location: str, code: str) -> None:
    """Reject malformed identities at the exact field in the grant."""
    document = _replace_ledger_value(field, f'"{value}"')
    _assert_ledger_error(document, f"/exceptions/0/{location}", code)


@pytest.mark.parametrize("length", [39, 40, 41, 63, 64, 65])
@pytest.mark.parametrize("letter", ["a", "A", "g"])
def test_pinned_commit_width(length: int, letter: str) -> None:
    """Only full lowercase hexadecimal Git object identifiers can pin authority."""
    authority = (
        'mode = "pinned"\nrepository = "example/policy"\n'
        f'ref = "{letter * length}"\npath = "policy.toml"'
    )
    errors = check_documents([CONFIG.replace('mode = "local-only"', authority)])
    valid = letter == "a" and length in {40, 64}
    expected = [] if valid else [("invalid_commit", "/authority/ref")]
    assert [(e.code, e.location) for e in errors] == expected, "Pinned ref width"


def test_unknown_authority_mode() -> None:
    """Complete remote selectors must not authorize a new trust mode."""
    remote = (
        'mode = "bogus"\nrepository = "example/policy"\n'
        'ref = "main"\npath = "policy.toml"'
    )
    (error,) = check_documents([CONFIG.replace('mode = "local-only"', remote)])
    assert (error.code, error.location) == ("unsupported_value", "/authority/mode"), (
        "Reject the mode before interpreting its selectors"
    )


@pytest.mark.parametrize(
    ("mode", "code", "field"),
    [("bogus", "unsupported_value", "mode"), ("pinned", "invalid_commit", "ref")],
)
def test_invalid_remote_authority(mode: str, code: str, field: str) -> None:
    """Only live mode may accept this complete branch-based authority."""
    with pytest.raises(PolicyViolationError) as direct:
        Authority(mode, "example/policy", "main", "policy.toml")
    assert (direct.value.code, direct.value.field) == (code, (field,)), (
        "Reject unknown modes and mutable pins at their respective fields"
    )


def test_unknown_match_subject() -> None:
    """Reject unsupported subjects even outside the TOML adapter."""
    with pytest.raises(PolicyViolationError) as direct:
        Match("bogus", "CVE-1")
    assert (direct.value.code, direct.value.field) == (
        "unsupported_value",
        ("subject_type",),
    ), "Reject the subject discriminator"


@pytest.mark.parametrize(
    ("document", "header", "location"),
    [
        (CONFIG, "", "/"),
        (LEDGER, "", "/"),
        (CONFIG, "[[targets]]", "/targets/0"),
        (LEDGER, "[[exceptions]]", "/exceptions/0"),
    ],
)
def test_closed_policy_tables(document: str, header: str, location: str) -> None:
    """Each root and record must reject extensions at its own boundary."""
    changed = document.replace(header, f"{header}\nextra = true\n", 1)
    (error,) = check_documents([changed])
    assert (error.code, error.location) == ("unknown_field", location), (
        "Report the containing table without reproducing untrusted field names"
    )
