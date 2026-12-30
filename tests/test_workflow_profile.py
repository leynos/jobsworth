"""Exercise local workflow attribution without fetching or executing actions."""

import dataclasses as dc
import hashlib

import hypothesis as hp
import pytest
from hypothesis import strategies as st
from pytest_bdd import given, scenario, then, when

from jobsworth import check_coverage as checks
from jobsworth import configuration_profile as profile
from jobsworth import file_identity, outcomes, policy, toml_adapter
from jobsworth.workflow_profile import reconcile_workflows

_ROOT = ".github/workflows"
_CI = f"{_ROOT}/ci.yml"
_REUSABLE = f"{_ROOT}/shared.yaml"
_RULE = "checkov:CKV_GHA_1"
_JOB = b"jobs:\n  local:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ':'\n"
_CONFIG = """
schema_version = 1
repository = "github.com/example/product"
local_exceptions = "jobsworth.exceptions.toml"

[authority]
mode = "local-only"

[[targets]]
id = "workflows"
path = ".github/workflows"
inputs = [".github/workflows/ci.yml", ".github/workflows/shared.yaml"]
profile = "github-actions-v1"
required_capabilities = ["workflow-configuration"]
"""


def _source(path: str, content: bytes) -> profile.SourceFile:
    """Supply independently digested bytes.

    Returns
    -------
    SourceFile
        An admitted file, for example the entire local reusable definition.
    """
    digest = "sha256:" + hashlib.sha256(content).hexdigest()
    return profile.SourceFile(path, content, digest, admitted=True)


def _request() -> profile.ProfileInput:
    """Build the design target from configuration and independent observations.

    Returns
    -------
    ProfileInput
        One failed ordinary check and one passed reusable workflow check.
    """
    document = toml_adapter.decode_document(_CONFIG)
    assert isinstance(document, policy.Configuration), "Expected configuration"
    files = (
        _source(_CI, b"on: push\n" + _JOB),
        _source(_REUSABLE, b"on: workflow_call\n" + _JOB),
    )
    records = (
        checks.CheckRecord(checks.CheckPair(_CI, _RULE), "failed", "/failed/0"),
        checks.CheckRecord(checks.CheckPair(_REUSABLE, _RULE), "passed", "/passed/0"),
    )
    return profile.ProfileInput(document.targets[0], (_RULE,), files, records)


@scenario("features/workflow_profile.feature", "A rejected reusable definition")
def test_rejected_definition() -> None:
    """Pair execution cannot discharge the independent schema obligation."""


@given("a passing reusable check with rejected schema", target_fixture="request_data")
def rejected_definition() -> profile.ProfileInput:
    """Retain passing evidence while withdrawing schema admission.

    Returns
    -------
    ProfileInput
        A rejected second file alongside an admitted first file.
    """
    data = _request()
    first, second = data.files
    return dc.replace(data, files=(first, dc.replace(second, admitted=False)))


@when("both local definitions are reconciled", target_fixture="result")
def observe_workflows(request_data: profile.ProfileInput) -> profile.ProfileResult:
    """Apply the workflow contract.

    Returns
    -------
    ProfileResult
        The combined result, including gaps for rejected definitions.
    """
    return reconcile_workflows(request_data)


@then("coverage is incomplete but the ordinary failure remains attributable")
def assert_attribution(
    request_data: profile.ProfileInput, result: profile.ProfileResult
) -> None:
    """Keep the original report pointers and the unrelated exact identity."""
    assert result.checks.coverage.status is outcomes.Exit.CLEAR, "Both checks executed"
    assert not result.complete, "Schema rejection disappeared"
    assert result.checks.records == request_data.records, "Lost original records"
    assert any(gap.path == _REUSABLE for gap in result.gaps), "Missing schema gap"
    (finding,) = result.findings
    assert finding.record == request_data.records[0], "Failure pointer changed"
    assert finding.identity == policy.Match(
        "file", _RULE, path=_CI, content_digest=request_data.files[0].digest
    ), "Lost ordinary identity"


@pytest.mark.parametrize(
    "change",
    ["profile", "capability", "root", "silent", "duplicate", "skip", "parse"],
)
def test_incomplete(change: str) -> None:
    """Change one obligation at a time without weakening the inventory."""
    data = _request()
    first, second = data.records
    passed = dc.replace(first, outcome="passed", pointer="/passed/1")
    target = data.target
    changes = {
        "profile": dc.replace(data, target=dc.replace(target, profile="ansible-v1")),
        "capability": dc.replace(
            data, target=dc.replace(target, required_capabilities=("configuration",))
        ),
        "root": dc.replace(data, target=dc.replace(target, path=".github")),
        "silent": dc.replace(data, records=(passed,)),
        "duplicate": dc.replace(data, records=(first, second, second)),
        "skip": dc.replace(
            data, records=(first, dc.replace(second, outcome="skipped"))
        ),
        "parse": dc.replace(
            data, records=(first, dc.replace(second, outcome="parsing_error"))
        ),
    }
    candidate = changes[change]
    result = reconcile_workflows(candidate)
    assert not result.complete, "Lost required workflow evidence"
    assert result.checks.records == candidate.records, "Observation was filtered"


def test_capture_binding() -> None:
    """A single appended newline invalidates the original workflow digest."""
    data = _request()
    content = data.files[0].content
    assert content is not None, "Missing control bytes"
    _assert_changed_capture(data, content + b"\n")


@hp.given(changed=st.binary(max_size=2048))
@hp.example(changed=b"")
@hp.example(changed=b"\x00\xff")
def test_generated_capture(changed: bytes) -> None:
    """Vary raw bytes independently of the supplied schema attestation."""
    data = _request()
    hp.assume(changed != data.files[0].content)
    _assert_changed_capture(data, changed)


def _assert_changed_capture(data: profile.ProfileInput, changed: bytes) -> None:
    """Distinguish stale evidence from a fresh capture of changed bytes."""
    original = reconcile_workflows(data)
    assert original.complete, "Ordinary and reusable files must be admitted"
    first, second = data.files
    invalid = reconcile_workflows(
        dc.replace(data, files=(dc.replace(first, content=changed), second))
    )
    assert not invalid.complete, "Stale digest accepted"
    assert invalid.findings[0].identity is None, "Attributed stale bytes"
    updated = reconcile_workflows(
        dc.replace(data, files=(_source(_CI, changed), second))
    )
    assert updated.complete, "New complete capture rejected"
    identity = original.findings[0].identity
    assert identity is not None, "Expected original identity"
    evidence = file_identity.FileEvidence(_RULE, _CI, changed)
    comparison = file_identity.compare_file(identity, evidence)
    assert comparison is file_identity.FileComparison.DIFFERENT, "Old identity survived"
    fresh = updated.findings[0].identity
    assert fresh is not None, "Lost changed workflow identity"
    assert fresh != identity, "New identity unchanged"
    assert fresh.content_digest == _source(_CI, changed).digest, "Wrong fresh digest"


def _single_definition(
    root: str, path: str, state: str, *, is_reusable: bool = True
) -> profile.ProfileResult:
    """Align the file declaration, capture and observation.

    Returns
    -------
    ProfileResult
        An unexpected directory, for example, isolates the ownership check.
    """
    data = _request()
    target = dc.replace(data.target, path=root, inputs=(path,))
    source = dc.replace(data.files[1 if is_reusable else 0], path=path)
    record = checks.CheckRecord(checks.CheckPair(path, _RULE), state, "/results/0")
    return reconcile_workflows(
        profile.ProfileInput(target, (_RULE,), (source,), (record,))
    )


@hp.given(
    name=st.sampled_from([
        "shared.yml",
        "shared.yaml",
        "nested/shared.yaml",
        "shared.YML",
        "shared.Yaml",
        "pnpm-lock.yaml",
        "shared.json",
        ".yaml",
        "../shared.yaml",
    ]),
    state=st.sampled_from(["passed", "failed", "skipped", "parsing_error"]),
)
def test_ownership(name: str, state: str) -> None:
    """Vary ownership and execution independently with all coordinates aligned."""
    result = _single_definition(_ROOT, f"{_ROOT}/{name}", state)
    expected = name in {"shared.yml", "shared.yaml"} and state in {"passed", "failed"}
    assert result.complete is expected, "Unexpected workflow admission"


@hp.given(directory=st.from_regex(r"[a-z]{1,15}", fullmatch=True))
def test_wrong_directory(directory: str) -> None:
    """Matching declarations and records outside the fixed root cannot qualify."""
    path = f"{directory}/ci.yml"
    result = _single_definition(directory, path, "passed")
    assert not result.complete, "Accepted a caller-selected workflow directory"
    assert profile.ProfileGap("wrong_owner", path) in result.gaps, "Lost ownership gap"


def test_rejected_failure_has_no_identity() -> None:
    """An explicit failure cannot establish identity for a rejected definition."""
    data = rejected_definition()
    first, second = data.records
    failed = dc.replace(second, outcome="failed", pointer="/failed/1")
    result = reconcile_workflows(dc.replace(data, records=(first, failed)))
    assert not result.complete, "A failure cannot restore schema admission"
    assert profile.Finding(failed, None) in result.findings, "Unsafe attribution"


@hp.given(
    stem=st.from_regex(r"[a-z]{1,14}", fullmatch=True),
    suffix=st.sampled_from([".yml", ".yaml"]),
)
@hp.example(stem="ordinary", suffix=".yaml")
def test_equivalent_spellings(stem: str, suffix: str) -> None:
    """Only the exact direct path attributes an ordinary workflow failure."""
    data = _request()
    name = stem + suffix
    canonical = f"{_ROOT}/{name}"
    ordinary = data.files[0]
    for prefix in ("", "./", "/", "nested/../"):
        path = f"{_ROOT}/{prefix}{name}"
        result = _single_definition(_ROOT, path, "failed", is_reusable=False)
        expected = path == canonical
        assert result.complete is expected, "Path spelling changed admission"
        (finding,) = result.findings
        assert (finding.identity is not None) is expected, "Alias gained identity"
        if expected:
            assert finding.identity == policy.Match(
                "file", _RULE, path=canonical, content_digest=ordinary.digest
            ), "Ordinary workflow identity changed"
        else:
            assert profile.ProfileGap("wrong_owner", path) in result.gaps, (
                "Alias admitted"
            )
