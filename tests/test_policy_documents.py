"""Policy admission witnesses and rejection boundaries."""

import json
import string
from pathlib import Path
from unittest import mock

import hypothesis
import pytest
import pytest_bdd as bdd
from hypothesis import strategies as st

from jobsworth import cli
from jobsworth.cli import check
from jobsworth.policy import check_documents

CONFIG = """schema_version = 1
repository = "github.com/example/project"
local_exceptions = "exceptions.toml"
[authority]
mode = "local-only"
[[targets]]
id = "root"
path = "."
inputs = ["Cargo.lock"]
profile = "cargo-locked-v1"
required_capabilities = ["dependency-vulnerabilities"]
"""


def test_minimal_configuration_is_admitted() -> None:
    """An explicit target provides a nonempty validation witness."""
    assert not check_documents([CONFIG]), "Valid policy must pass"


@pytest.mark.parametrize(
    "document", ["schema_version = true", "secret = 'hidden'", "x = 1\nx = 2"]
)
def test_malformed_documents_fail_without_echoing_values(document: str) -> None:
    """Untrusted input must produce bounded static diagnostics."""
    diagnostics = check_documents([document])
    assert diagnostics, "Expected safe diagnostics"
    assert "hidden" not in repr(diagnostics), "Policy contract mismatch"
    assert "secret" not in repr(diagnostics), "Policy contract mismatch"


LEDGER = """schema_version = 1
document_type = "local-exceptions"
namespace = "local"
[[exceptions]]
id = "EXAMPLE"
state = "draft"
category = "misconfiguration"
owner = "team:example"
reviewed_by = "team:example"
issue = "https://example.invalid/1"
rationale = "Synthetic contract witness"
removal_criteria = "Remove with corrected file"
created_at = "2026-01-01T00:00:00Z"
reviewed_at = "2026-01-01T00:00:00+00:00"
expires_at = "2026-02-01T00:00:00.000001Z"
[exceptions.scope]
kind = "local"
target_paths = ["."]
profiles = ["github-actions-v1"]
[exceptions.match]
identifier = "checkov:CKV_GHA_2"
[exceptions.match.subject]
type = "file"
path = ".github/workflows/ci.yml"
content_digest = "sha256:DIGEST"
"""
LEDGER = LEDGER.replace("DIGEST", "0" * 64)


@pytest.mark.parametrize("state", ["draft", "active", "withdrawn"])
def test_all_stored_states_are_structurally_valid(state: str) -> None:
    """Admission does not conflate structure with temporal authorization."""
    assert not check_documents([
        LEDGER.replace('state = "draft"', f'state = "{state}"')
    ]), "Valid policy must pass"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("2026-01-01T00:00:00Z", "2026-01-01T00:00:00+01:60"),
        ("2026-01-01T00:00:00Z", "2026-01-01T00:00:00+24:00"),
        ("checkov:CKV_GHA_2", "checkov:"),
        ('category = "misconfiguration"', 'category = "vulnerability"'),
        ('path = ".github/workflows/ci.yml"', 'path = "."'),
        ("team:example", "team:\\u0001example"),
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
    assert not check_documents([LEDGER]), "Valid policy must pass"
    assert check_documents([LEDGER.replace(old, new)]), "Invalid policy must fail"


def test_duplicate_qualified_identifiers_are_rejected() -> None:
    """Separate files cannot introduce two grants under the same identity."""
    record = LEDGER[LEDGER.index("[[exceptions]]") :]
    duplicate = check_documents([LEDGER + record])
    assert duplicate[0].code == "duplicate_id", "IDs within a ledger must be unique"
    assert check_documents([LEDGER, LEDGER])[0].code == "duplicate_id", (
        "Policy contract mismatch"
    )
    assert not check_documents([
        LEDGER,
        LEDGER.replace('namespace = "local"', 'namespace = "other"'),
    ]), "Valid policy must pass"


@pytest.mark.parametrize(
    "scope",
    [
        'kind = "global"',
        'kind = "repository"\nrepositories = ["github.com/example/project"]',
        'kind = "group"\ngroups = ["products"]',
    ],
)
def test_central_scopes_have_valid_witnesses(scope: str) -> None:
    """Every central selector variant can be admitted without fetching groups."""
    document = LEDGER.replace("local-exceptions", "central-exceptions").replace(
        'kind = "local"', scope
    )
    assert not check_documents([document]), "Valid policy must pass"


@pytest.mark.parametrize("versions", ["[]", '["*"]'])
def test_package_selectors_require_source_and_exact_versions(versions: str) -> None:
    """Package grants retain source evidence and nonempty exact version lists."""
    document = (
        LEDGER[: LEDGER.index("[exceptions.match.subject]")].replace(
            'category = "misconfiguration"', 'category = "vulnerability"'
        )
        + """[exceptions.match.subject]
type = "package"
ecosystem = "cargo"
name = "example"
source = "registry+https://example.invalid/index"
versions = ["1.0.0"]
"""
    )
    assert not check_documents([document]), "Valid policy must pass"
    assert check_documents([
        document.replace('versions = ["1.0.0"]', f"versions = {versions}")
    ]), "Invalid policy must fail"
    assert check_documents([
        document.replace(
            'source = "registry+https://example.invalid/index"', 'source = ""'
        )
    ]), "Invalid policy must fail"


@bdd.scenario("features/policy_check.feature", "Invalid fields cannot enter policy")
def test_invalid_policy_cli() -> None:
    """The public command reports schema rejection without exposing content."""


@bdd.given("a ledger with an unknown field", target_fixture="invalid_ledger")
def invalid_ledger(tmp_path: Path) -> Path:
    """Write a document whose key and value must stay out of diagnostics.

    Returns
    -------
    Path
        The invalid policy file for the command.
    """
    path = tmp_path / "ledger.toml"
    path.write_text(LEDGER + '\nprivate_key = "private_value"\n', encoding="utf-8")
    return path


@bdd.when("policy check validates the ledger", target_fixture="command_exit")
def policy_check_exit(
    invalid_ledger: Path, capsys: pytest.CaptureFixture[str]
) -> tuple[int, str]:
    """Capture the invalid-policy status through the public command.

    Returns
    -------
    tuple[int, str]
        Exit status and captured JSON output.
    """
    with pytest.raises(SystemExit) as error:
        check(str(invalid_ledger))
    assert isinstance(error.value.code, int), "Invalid policy must fail"
    return error.value.code, capsys.readouterr().out


@bdd.then("the exit status is three")
def invalid_policy_status(command_exit: tuple[int, str]) -> None:
    """Assert the invalid-policy exit taxonomy."""
    assert command_exit[0] == 3, "Policy contract mismatch"


@bdd.then("diagnostics identify the field location without its value")
def safe_policy_diagnostic(command_exit: tuple[int, str]) -> None:
    """Check schema-owned locations and static reasons at the CLI boundary."""
    output = command_exit[1]
    assert all(secret not in output for secret in ("private_key", "private_value")), (
        "Invalid policy must fail"
    )
    result = json.loads(output)
    assert result["diagnostics"] == [
        {
            "document": 0,
            "code": "unknown_field",
            "location": "/exceptions/0/match/subject",
        }
    ], "Policy contract mismatch"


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
    assert error.value.code == 3, "Policy contract mismatch"
    assert json.loads(capsys.readouterr().out)["diagnostics"][0]["code"] == (
        "unreadable_document" if filename else "missing_document"
    ), "Policy contract mismatch"


@hypothesis.given(st.text(alphabet=string.ascii_lowercase, min_size=1, max_size=30))
def test_unknown_fields_are_closed_at_nested_boundaries(suffix: str) -> None:
    """Generated unknown keys must fail independently of their spelling."""
    document = LEDGER + f'\nunknown_{suffix} = "untrusted_value"\n'
    diagnostics = check_documents([document])
    assert diagnostics[0].code == "unknown_field", "Policy contract mismatch"
    assert diagnostics[0].location == "/exceptions/0/match/subject", (
        "Policy contract mismatch"
    )


def test_offset_hours_are_admitted_without_normalization() -> None:
    """Largest representable hours remain supported while hour 24 fails."""
    assert not check_documents([
        LEDGER.replace("2026-01-01T00:00:00Z", "2026-01-01T00:00:00+23:59")
    ]), "Valid policy must pass"


@pytest.mark.parametrize(
    "replacement",
    ["*", "github.com/./project", "github.com/owner/..", "github.com/owner/*"],
)
def test_repository_component_mutations(replacement: str) -> None:
    """Repository selectors exclude path components and wildcard identities."""
    document = LEDGER.replace("local-exceptions", "central-exceptions").replace(
        'kind = "local"', f'kind = "repository"\nrepositories = ["{replacement}"]'
    )
    assert check_documents([document]), "Invalid policy must fail"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('local_exceptions = "exceptions.toml"', 'local_exceptions = "."'),
        ('inputs = ["Cargo.lock"]', 'inputs = ["."]'),
        ('[authority]\nmode = "local-only"', ""),
        (
            'mode = "local-only"',
            (
                'mode = "pinned"\nrepository = "example/policy"\n'
                'ref = "main"\npath = "policy.toml"'
            ),
        ),
    ],
)
def test_configuration_authority_and_file_boundaries(old: str, new: str) -> None:
    """One-field mutations cannot relax explicit authority or file identity."""
    assert check_documents([CONFIG.replace(old, new)]), "Invalid policy must fail"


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
    assert "private_error" not in capsys.readouterr().out, "Do not leak error values"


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
