"""Verify structural policy admission and safe rejection of malformed input.

Unit tables and generated unknown fields exercise the TOML adapter. The
pytest-bdd feature dispatches through Cyclopts to verify CLI JSON and status.
Domain properties and installed-wheel regressions live in companion modules.
"""

import json
import string
from pathlib import Path
from unittest import mock

import hypothesis
import pytest
import pytest_bdd as bdd
from hypothesis import strategies as st
from pytest_bdd import parsers

from jobsworth import cli
from jobsworth.cli import check
from jobsworth.toml_adapter import check_documents

FIXTURES = Path(__file__).parent / "fixtures"
CONFIG = (FIXTURES / "policy-config.toml").read_text(encoding="utf-8")
LEDGER = (FIXTURES / "policy-ledger.toml").read_text(encoding="utf-8")

PACKAGE_SUBJECT = """[exceptions.match.subject]
type = "package"
ecosystem = "cargo"
name = "example"
source = "registry+https://example.invalid/index"
versions = ["1.0.0"]
"""

CENTRAL = LEDGER.replace("local-exceptions", "central-exceptions")


@pytest.mark.parametrize(
    ("document", "location", "code"),
    [
        ("schema_version = true", "/schema_version", "unsupported_schema"),
        ("secret = 'hidden'", "/schema_version", "unsupported_schema"),
        ("x = 1\nx = 2", "/", "invalid_toml"),
        (
            CONFIG.replace(
                'local_exceptions = "exceptions.toml"', 'local_exceptions = "."'
            ),
            "/local_exceptions",
            "invalid_path",
        ),
        (
            CONFIG.replace('inputs = ["Cargo.lock"]', 'inputs = ["."]'),
            "/targets/0/inputs",
            "invalid_path",
        ),
        (CONFIG.replace('[authority]\nmode = "local-only"', ""), "/", "missing_field"),
        (
            CONFIG.replace(
                'mode = "local-only"',
                'mode = "pinned"\nrepository = "example/policy"\n'
                'ref = "main"\npath = "policy.toml"',
            ),
            "/authority/ref",
            "invalid_commit",
        ),
    ]
    + [
        (
            CENTRAL.replace(
                'kind = "local"',
                f'kind = "repository"\nrepositories = ["{repository}"]',
            ),
            "/exceptions/0/scope/repositories",
            "invalid_repository",
        )
        for repository in (
            "*",
            "github.com/./project",
            "github.com/owner/..",
            "github.com/owner/*",
        )
    ],
)
def test_rejection_diagnostics(document: str, location: str, code: str) -> None:
    """Malformed syntax, identities and configuration retain exact safe reasons."""
    errors = check_documents([document])
    assert [(e.document, e.location, e.code) for e in errors] == [
        (0, location, code)
    ], "Wrong diagnostic"
    assert all(value not in repr(errors) for value in ("hidden", "secret")), (
        "Leaked value"
    )


@pytest.mark.parametrize(
    "document",
    [CONFIG]
    + [
        LEDGER.replace('state = "draft"', f'state = "{state}"')
        for state in ("draft", "active", "withdrawn")
    ]
    + [
        CENTRAL.replace('kind = "local"', scope)
        for scope in (
            'kind = "global"',
            'kind = "repository"\nrepositories = ["github.com/example/project"]',
            'kind = "group"\ngroups = ["products"]',
        )
    ],
)
def test_valid_document_witnesses(document: str) -> None:
    """Every document and authority-scope family has an admitted witness."""
    assert not check_documents([document]), "Must admit witness"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("2026-01-01T00:00:00Z", "2026-01-01T00:00:00+01:60"),
        ("2026-01-01T00:00:00Z", "2026-01-01T00:00:00+24:00"),
        ("checkov:CKV_GHA_2", "checkov:"),
        ('category = "misconfiguration"', 'category = "vulnerability"'),
        ('path = ".github/workflows/ci.yml"', 'path = "."'),
        ("team:example", "team:\\u0001example"),
        ("team:example", "team:\\u0085example"),
        ("schema_version = 1", "schema_version = true"),
        ('owner = "team:example"', "owner = true"),
        ('path = ".github/workflows/ci.yml"', 'path = "./ci.yml"'),
        ('namespace = "local"', 'namespace = "invalid:namespace"'),
        ('state = "draft"', 'state = "expired"'),
        ('kind = "local"', 'kind = "global"'),
        ('target_paths = ["."]', "target_paths = []"),
        ('profiles = ["github-actions-v1"]', "profiles = []"),
        ("2026-01-01T00:00:00Z", "2026-01-01T00:00:00"),
        ("2026-01-01T00:00:00Z", "2026-01-01T00:00:60Z"),
        ("2026-01-01T00:00:00Z", "2026-01-01T00:00:00.0000001Z"),
        ("2026-01-01T00:00:00Z", "0001-01-01T00:00:00+01:00"),
        ('path = ".github/workflows/ci.yml"', 'path = "../ci.yml"'),
        ("sha256:" + "0" * 64, "sha256:wrong"),
        ('identifier = "checkov:CKV_GHA_2"', 'identifier = "CKV_GHA_2"'),
        ('owner = "team:example"', 'owner = ""'),
        ("[exceptions.match]", '[exceptions.match]\nunknown = "private"'),
        ("[exceptions.scope]", '[exceptions.scope]\nunknown = "private"'),
        (
            "[exceptions.match.subject]",
            '[exceptions.match.subject]\nunknown = "private"',
        ),
    ],
)
def test_one_field_mutations_are_rejected(old: str, new: str) -> None:
    """Each mutation invalidates a known admissible witness."""
    assert not check_documents([LEDGER]), "Must admit witness"
    assert check_documents([LEDGER.replace(old, new)]), "Must reject mutation"


def test_duplicate_qualified_identifiers_are_rejected() -> None:
    """Separate files cannot introduce two grants under the same identity."""
    record = LEDGER[LEDGER.index("[[exceptions]]") :]
    duplicate = check_documents([LEDGER + record])
    assert duplicate[0].code == "duplicate_id", "IDs within a ledger must be unique"
    assert check_documents([LEDGER, LEDGER])[0].code == "duplicate_id", (
        "Wrong diagnostic"
    )
    assert not check_documents([
        LEDGER,
        LEDGER.replace('namespace = "local"', 'namespace = "other"'),
    ]), "Must admit witness"


@pytest.mark.parametrize(
    "ecosystem", ["cargo", "python", "pypi", "npm", "pnpm", "bun", "go"]
)
@pytest.mark.parametrize("versions", ["[]", '["*"]', '["1.x"]', '["1.X"]'])
def test_package_selectors_require_source_and_exact_versions(
    versions: str, ecosystem: str
) -> None:
    """Package grants retain source evidence and nonempty exact version lists."""
    document = (
        LEDGER[: LEDGER.index("[exceptions.match.subject]")].replace(
            'category = "misconfiguration"', 'category = "vulnerability"'
        )
        + PACKAGE_SUBJECT
    )
    document = document.replace('ecosystem = "cargo"', f'ecosystem = "{ecosystem}"')
    assert not check_documents([document]), "Must admit witness"
    unknown = document.replace(
        f'ecosystem = "{ecosystem}"', 'ecosystem = "unsupported"'
    )
    assert check_documents([unknown])[0].code == "unsupported_ecosystem", (
        "Unknown ecosystem"
    )
    prerelease = "1.2.3rc1" if ecosystem in {"python", "pypi"} else "1.2.3-x"
    if ecosystem == "go":
        prerelease = "v" + prerelease
    assert not check_documents([document.replace("1.0.0", prerelease)]), "Prerelease"
    assert check_documents([
        document.replace('versions = ["1.0.0"]', f"versions = {versions}")
    ]), "Must reject mutation"
    assert check_documents([
        document.replace(
            'source = "registry+https://example.invalid/index"', 'source = ""'
        )
    ]), "Must reject mutation"


@bdd.scenario("features/policy_check.feature", "Policy structure determines admission")
def test_invalid_policy_cli() -> None:
    """The public command reports schema rejection without exposing content."""


@bdd.given(parsers.parse("a {kind} policy"), target_fixture="policy_path")
def policy_path(tmp_path: Path, kind: str) -> Path:
    """Write a document whose key and value must stay out of diagnostics.

    Returns
    -------
    Path
        The invalid policy file for the command.
    """
    path = tmp_path / "ledger.toml"
    text = CONFIG if kind == "valid" else LEDGER + '\nprivate_key = "private_value"\n'
    path.write_text(text, encoding="utf-8")
    return path


@bdd.when("policy check validates the ledger", target_fixture="command_exit")
def policy_check_exit(
    policy_path: Path, capsys: pytest.CaptureFixture[str]
) -> tuple[int, str]:
    """Capture the invalid-policy status through the public command.

    Returns
    -------
    tuple[int, str]
        Exit status and captured JSON output.
    """
    with pytest.raises(SystemExit) as error:
        cli.app(["policy", "check", str(policy_path)])
    assert isinstance(error.value.code, int), "Must reject mutation"
    return error.value.code, capsys.readouterr().out


@bdd.then(parsers.parse("the exit status is {status:d}"))
def invalid_policy_status(command_exit: tuple[int, str], status: int) -> None:
    """Assert the invalid-policy exit taxonomy."""
    assert command_exit[0] == status, "Wrong diagnostic"


@bdd.then(parsers.parse("the result is {verdict}"))
def safe_policy_diagnostic(command_exit: tuple[int, str], verdict: str) -> None:
    """Check schema-owned locations and static reasons at the CLI boundary."""
    output = command_exit[1]
    assert all(secret not in output for secret in ("private_key", "private_value")), (
        "Must reject mutation"
    )
    result = json.loads(output)
    diagnostics = []
    if verdict == "invalid":
        diagnostics.append({
            "document": 0,
            "code": "unknown_field",
            "location": "/exceptions/0/match/subject",
        })
    expected = {
        "schema_version": 1,
        "valid": verdict == "valid",
        "diagnostics": diagnostics,
    }
    assert result == expected, "Wrong envelope"


@pytest.mark.parametrize("filename", ["", "missing.toml", "invalid.toml"])
def test_empty_check_invocation_reports_invalid_policy(
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
    filename: str,
) -> None:
    """Missing and unreadable policy inputs cannot become an empty pass."""
    if filename == "invalid.toml":
        (tmp_path / filename).write_bytes(b"\xff")
    with pytest.raises(SystemExit) as error:
        check(*([str(tmp_path / filename)] if filename else []))
    assert error.value.code == 3, "Wrong diagnostic"
    assert json.loads(capsys.readouterr().out)["diagnostics"][0]["code"] == (
        "unreadable_document" if filename else "missing_document"
    ), "Wrong diagnostic"


@hypothesis.given(st.text(alphabet=string.ascii_lowercase, min_size=1, max_size=30))
def test_unknown_fields_are_closed_at_nested_boundaries(suffix: str) -> None:
    """Generated unknown keys must fail independently of their spelling."""
    document = LEDGER + f'\nunknown_{suffix} = "untrusted_value"\n'
    diagnostics = check_documents([document])
    assert diagnostics[0].code == "unknown_field", "Wrong diagnostic"
    assert diagnostics[0].location == "/exceptions/0/match/subject", "Wrong diagnostic"


def test_offset_hours_are_admitted_without_normalization() -> None:
    """Largest representable hours remain supported while hour 24 fails."""
    assert not check_documents([
        LEDGER.replace("2026-01-01T00:00:00Z", "2026-01-01T00:00:00+23:59")
    ]), "Must admit witness"


@pytest.mark.parametrize(
    ("failure", "status"), [(ValueError, 4), (KeyboardInterrupt, 130)]
)
def test_internal_failure_is_sanitized(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failure: type[BaseException],
    status: int,
) -> None:
    """Unexpected command failures preserve the exit taxonomy without values."""
    monkeypatch.setattr(cli, "app", mock.Mock(side_effect=failure("private_error")))
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == status, "Failures must preserve exit priority"
    output = capsys.readouterr().out
    if status == 130:
        assert not output, "Unexpected interruption output"
    else:
        expected = {
            "schema_version": 1,
            "valid": False,
            "diagnostics": [{"document": 0, "location": "/", "code": "internal_error"}],
        }
        assert json.loads(output) == expected, "Wrong failure envelope"


@pytest.mark.parametrize(
    ("kind", "reference", "expected"),
    [
        ("local", "central:FIX-1", []),
        ("local", "unqualified", ["invalid_field"]),
        ("global", "central:FIX-1", ["invalid_scope"]),
    ],
)
def test_withdrawal_scope_and_qualified_references(
    kind: str,
    reference: str,
    expected: list[str],
) -> None:
    """Only local ledgers admit exact qualified withdrawal references."""
    document = LEDGER.replace('kind = "local"', f'kind = "{kind}"')
    if kind == "global":
        document = document.replace("local-exceptions", "central-exceptions")
    document = document.replace(
        "[[exceptions]]", f'withdrawals = ["{reference}"]\n[[exceptions]]', 1
    )
    codes = [diagnostic.code for diagnostic in check_documents([document])]
    assert codes == expected, "Withdrawal scope and qualified ID must be checked"


def test_oversized_integer_is_invalid_policy() -> None:
    """The TOML integer conversion limit is a safe parser rejection."""
    errors = check_documents(["schema_version = " + "9" * 5000])
    assert [error.code for error in errors] == ["invalid_toml"], (
        "Parser limits must reject policy"
    )
