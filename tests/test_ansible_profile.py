"""Verify explicit Ansible playbook coverage and file attribution.

The oracle computes digests from original bytes independently of file_identity.
All checks here consume supplied records and leave native execution untested.
"""

import dataclasses
import hashlib
import typing as typ

import pytest
import pytest_bdd as bdd
from hypothesis import given
from hypothesis import strategies as st

from jobsworth import ansible_profile, file_identity, outcomes, policy, toml_adapter
from jobsworth import check_coverage as checks
from jobsworth import configuration_profile as profile

bdd.scenarios("features/ansible_profile.feature")

SITE = "ops/site.yml"
OTHER = "ops/other.yaml"
RULE = "checkov:CKV_A"
PAIR = checks.CheckPair(SITE, RULE)
FAIL = checks.CheckRecord(PAIR, "failed", "/failed/0")
TARGET = policy.Target("site", "ops", (SITE,), "ansible-v1", ("configuration",))


def supplied(path: str, content: bytes) -> profile.SourceFile:
    """Supply a separately captured digest for the entire inventory file.

    Returns
    -------
    profile.SourceFile
        An admitted file, including its original newline bytes.
    """
    digest = "sha256:" + hashlib.new("sha256", content).hexdigest()
    return profile.SourceFile(path, content, digest, admitted=True)


SOURCE = supplied(SITE, b"---\r\n[]\r\n")
REQUEST = profile.ProfileInput(TARGET, (RULE,), (SOURCE,), (FAIL,))


@bdd.given("an admitted playbook with one failed check", target_fixture="report")
def failed_report() -> profile.ProfileResult:
    """Reconcile the known playbook.

    Returns
    -------
    profile.ProfileResult
        A complete execution with an outstanding failure.
    """
    return ansible_profile.reconcile_playbooks(REQUEST)


@bdd.then("the failure keeps its exact playbook identity and pointer")
def exact_failure(report: profile.ProfileResult) -> None:
    """Verify that execution and a failed finding can coexist."""
    expected = policy.Match("file", RULE, path=SITE, content_digest=SOURCE.digest)
    assert report.complete, "failed checks were not counted as executed"
    assert report.findings == (profile.Finding(FAIL, expected),), "attribution lost"


def test_failed_playbook() -> None:
    """Distinguish a failed finding from a missing observation."""
    exact_failure(failed_report())


def evaluate(**changes: object) -> profile.ProfileResult:
    """Replace one or more supplied facts.

    Returns
    -------
    profile.ProfileResult
        For example, an empty files tuple prevents attribution.
    """
    return ansible_profile.reconcile_playbooks(dataclasses.replace(REQUEST, **changes))


@pytest.mark.parametrize(
    ("files", "code"),
    [
        ((), "missing_file"),
        ((dataclasses.replace(SOURCE, content=None),), "missing_bytes"),
        ((dataclasses.replace(SOURCE, content=b"---\n[]\n"),), "digest_mismatch"),
        ((dataclasses.replace(SOURCE, admitted=False),), "unadmitted"),
        ((dataclasses.replace(SOURCE, admitted=typ.cast("bool", 1)),), "unadmitted"),
        ((SOURCE, supplied(SITE, b"other")), "duplicate_file"),
    ],
)
def test_incomplete_capture(files: tuple[profile.SourceFile, ...], code: str) -> None:
    """Keep the original failed record even if the source cannot be attributed."""
    report = evaluate(files=files)
    assert report.checks.coverage.status is outcomes.Exit.CLEAR, "lost execution"
    assert not report.complete, "capture gap ignored"
    assert report.gaps == (profile.ProfileGap(code, SITE),), "wrong capture gap"
    assert report.findings == (profile.Finding(FAIL, None),), "invented identity"


@pytest.mark.parametrize(
    ("root", "path"),
    [
        ("ops", "ops-other/site.yml"),
        ("ops", "other/site.yml"),
        ("ops", "ops/site.txt"),
        ("ops", "ops/../site.yml"),
        ("ops", "ops/ site /site.yml"),
        (".", ".github/workflows/reusable.yml"),
        (".", "pnpm-lock.yaml"),
        (".", "app/pnpm-workspace.yaml"),
    ],
)
def test_wrong_owner(root: str, path: str) -> None:
    """Reject paths even if the supplied source and record agree on the alias."""
    target = dataclasses.replace(TARGET, path=root, inputs=(path,))
    failure = dataclasses.replace(FAIL, pair=checks.CheckPair(path, RULE))
    report = evaluate(target=target, files=(supplied(path, b""),), records=(failure,))
    assert report.gaps == (profile.ProfileGap("wrong_owner", path),), "wrong owner"
    assert report.findings == (profile.Finding(failure, None),), "misattribution"


@pytest.mark.parametrize(
    ("root", "kind", "capability", "code"),
    [
        ("ops", "ansible-v1", "configuration", ""),
        ("ops", "github-actions-v1", "configuration", "wrong_profile"),
        ("ops", "ansible-v1", "workflow-configuration", "wrong_profile"),
        ("unrelated", "ansible-v1", "configuration", "wrong_owner"),
        ("op", "ansible-v1", "configuration", "wrong_owner"),
    ],
)
def test_decoded_scope(root: str, kind: str, capability: str, code: str) -> None:
    """Use a decoded target to keep display labels outside identity."""
    document = toml_adapter.decode_document(f"""schema_version=1
repository="github.com/example/project"
local_exceptions="local.toml"
[authority]
mode="local-only"
[[targets]]
id="display"
path="{root}"
inputs=["{SITE}"]
profile="{kind}"
required_capabilities=["{capability}"]
""")
    assert isinstance(document, policy.Configuration), "fixture is not configuration"
    report = evaluate(target=document.targets[0])
    if not code:
        exact_failure(report)
        return
    assert tuple(gap.code for gap in report.gaps) == (code,), "bad scope evidence"
    assert report.findings == (profile.Finding(FAIL, None),), "wrong scope accepted"


def test_invalid_root() -> None:
    """Disallow a root alias even when a path library would normalize it."""
    report = evaluate(target=dataclasses.replace(TARGET, path="./ops"))
    assert report.gaps == (profile.ProfileGap("invalid_root"),), "root alias allowed"
    assert report.findings == (profile.Finding(FAIL, None),), "alias attributed"


@pytest.mark.parametrize("state", ["skipped", "parsing_error", "future"])
def test_unevaluated(state: str) -> None:
    """Retain the original state without creating a finding."""
    records = (dataclasses.replace(FAIL, outcome=state),)
    report = evaluate(records=records)
    assert not report.complete, "unevaluated check passed"
    assert report.checks.records == records, "native state lost"
    assert not report.findings, "invented failure"


@pytest.mark.parametrize(
    "request_changes",
    [
        {"rules": ()},
        {"rules": (RULE, RULE)},
        {"target": dataclasses.replace(TARGET, inputs=(SITE, SITE))},
        {"target": dataclasses.replace(TARGET, inputs=())},
        {"records": (FAIL, dataclasses.replace(FAIL, outcome="passed", pointer="/p"))},
        {"records": (dataclasses.replace(FAIL, outcome="passed", pointer="/p"), FAIL)},
    ],
)
def test_ambiguous_evidence(request_changes: dict[str, object]) -> None:
    """Do not reduce ambiguous observations or claims to one failure."""
    report = evaluate(**request_changes)
    assert not report.complete, "missing or repeated coordinate accepted"
    assert report.findings == (profile.Finding(FAIL, None),), "failure discarded"


@given(st.binary(max_size=100))
def test_exact_bytes(content: bytes) -> None:
    """Use the file matcher as a consumer of each independently verified digest."""
    report = evaluate(files=(supplied(SITE, content),))
    identity = report.findings[0].identity
    assert identity is not None, "lost complete bytes"
    expected = "sha256:" + hashlib.new("sha256", content).hexdigest()
    assert identity.content_digest == expected, "wrong file digest"
    changed = file_identity.FileEvidence(RULE, SITE, content + b"\n")
    comparison = file_identity.compare_file(identity, changed)
    assert comparison is file_identity.FileComparison.DIFFERENT, "byte change ignored"


SECOND = supplied(OTHER, b"[]")
BOTH = dataclasses.replace(TARGET, inputs=(SITE, OTHER))
OTHER_PAIR = checks.CheckPair(OTHER, RULE)
OTHER_FAIL = checks.CheckRecord(OTHER_PAIR, "failed", "/failed/1")


def test_missing_file_keeps_unrelated_finding() -> None:
    """Only the failure with absent source bytes loses attribution."""
    report = evaluate(target=BOTH, records=(FAIL, OTHER_FAIL))
    assert report.gaps == (profile.ProfileGap("missing_file", OTHER),), "missing gap"
    expected = (*failed_report().findings, profile.Finding(OTHER_FAIL, None))
    assert set(report.findings) == set(expected), "unrelated identity changed"


def test_repeated_pointer() -> None:
    """Both failures survive but neither can claim the shared report coordinate."""
    alias = dataclasses.replace(OTHER_FAIL, pointer=FAIL.pointer)
    report = evaluate(target=BOTH, files=(SOURCE, SECOND), records=(FAIL, alias))
    expected = tuple(profile.Finding(r, None) for r in sorted((FAIL, alias)))
    assert report.findings == expected, "shared pointer attributed"
    assert not report.complete, "shared pointer accepted"


def test_extra_file() -> None:
    """Preserve the expected identity while flagging the additional capture."""
    report = evaluate(files=(SOURCE, SECOND))
    expected = (profile.ProfileGap("unexpected_file", OTHER),)
    assert report.gaps == expected, "unexpected file overlooked"
    assert report.findings == failed_report().findings, "unrelated failure lost"


@given(
    st.permutations([SOURCE, SECOND]),
    st.lists(st.sampled_from([FAIL, OTHER_FAIL]), max_size=6),
)
def test_independent_inventory_counts(
    files: list[profile.SourceFile], records: list[checks.CheckRecord]
) -> None:
    """Use independent counts to check every failure and reversed replay."""
    report = evaluate(target=BOTH, files=tuple(files), records=tuple(records))
    expected = tuple(
        profile.Finding(
            record,
            policy.Match(
                "file",
                RULE,
                path=record.pair.path,
                content_digest=SOURCE.digest if record == FAIL else SECOND.digest,
            )
            if records.count(record) == 1
            else None,
        )
        for record in sorted(records)
    )
    complete = records.count(FAIL) == records.count(OTHER_FAIL) == 1
    assert report.complete is complete, "inventory count mismatch"
    assert report.findings == expected, "occurrence mismatch"
    replay = evaluate(
        target=BOTH, files=tuple(reversed(files)), records=tuple(reversed(records))
    )
    assert replay == report, "order affected result"


def test_selected_rules_cross_product() -> None:
    """One failed rule cannot prove execution of another selected rule."""
    second = "checkov:CKV_B"
    report = evaluate(rules=(RULE, second))
    assert not report.complete, "missing check overlooked"
    assert report.findings == failed_report().findings, "valid finding lost"
    additional = checks.CheckRecord(checks.CheckPair(SITE, second), "passed", "/p")
    full = evaluate(rules=(RULE, second), records=(FAIL, additional))
    assert full.complete, "complete rule inventory rejected"
    assert full.findings == report.findings, "passed record became a finding"


@pytest.mark.parametrize(
    "failure",
    [
        dataclasses.replace(FAIL, pointer="/bad~2"),
        dataclasses.replace(FAIL, pair=checks.CheckPair(SITE, "checkov:other")),
        dataclasses.replace(FAIL, pair=checks.CheckPair(SITE, "not-qualified")),
    ],
)
def test_unattributable_failure(failure: checks.CheckRecord) -> None:
    """Retain a malformed or unexpected failure without a trusted identity."""
    report = evaluate(records=(failure,))
    assert not report.complete, "unverified report accepted"
    assert report.findings == (profile.Finding(failure, None),), "ambiguous identity"


def _check_identities(
    report: profile.ProfileResult,
    actual: list[tuple[str, str]],
    pointers: list[str],
    captures: list[str],
) -> None:
    """Require one coordinate, pointer and capture per attributable failure."""
    assert len(report.findings) == len(actual), "Dropped failed observation"
    for finding in report.findings:
        row = finding.record
        unique = (
            actual.count((row.pair.path, row.pair.rule)) == 1
            and pointers.count(row.pointer) == 1
            and captures.count(row.pair.path) == 1
        )
        assert (finding.identity is not None) is unique, "Ambiguous failure identity"


def _check_product(data: profile.ProfileInput) -> None:
    """Compare execution and failure identity against independent counts."""
    report = ansible_profile.reconcile_playbooks(data)
    paths = data.target.inputs
    expected = {(path, rule) for path in paths for rule in data.rules}
    actual = [(row.pair.path, row.pair.rule) for row in data.records]
    pointers = [row.pointer for row in data.records]
    captures = [item.path for item in data.files]
    complete = (
        sorted(paths) == sorted(captures)
        and sorted(expected) == sorted(actual)
        and len(set(pointers)) == len(pointers)
    )
    assert report.complete is complete, "Inventory bijection mismatch"
    _check_identities(report, actual, pointers, captures)
    reverse = dataclasses.replace(
        data,
        target=dataclasses.replace(data.target, inputs=paths[::-1]),
        rules=data.rules[::-1],
        files=data.files[::-1],
        records=data.records[::-1],
    )
    assert ansible_profile.reconcile_playbooks(reverse) == report, "Order mattered"


@given(
    inputs=st.lists(st.integers(0, 9), min_size=1, max_size=3, unique=True),
    rules=st.lists(st.integers(0, 9), min_size=1, max_size=3, unique=True),
    content=st.binary(max_size=32),
    draw=st.data(),
)
def test_generated_product(
    inputs: list[int], rules: list[int], content: bytes, draw: st.DataObject
) -> None:
    """Exercise exact, incomplete and ambiguous inventories on the same product."""
    paths = tuple(f"plays/site{i}.yaml" for i in inputs)
    target = dataclasses.replace(TARGET, path="plays", inputs=paths)
    selected = tuple(f"checkov:CKV_A{i}" for i in rules)
    files = tuple(supplied(path, content + path.encode()) for path in paths)
    pairs = [checks.CheckPair(path, rule) for path in paths for rule in selected]
    records = tuple(
        checks.CheckRecord(pair, "failed", f"/failed/{index}")
        for index, pair in enumerate(draw.draw(st.permutations(pairs)))
    )
    data = profile.ProfileInput(target, selected, files, records)
    _check_product(data)
    repeated = dataclasses.replace(records[-1], pointer=records[0].pointer)
    _check_product(dataclasses.replace(data, records=(*records[:-1], repeated)))
    _check_product(dataclasses.replace(data, records=records[:-1]))
    _check_product(dataclasses.replace(data, records=(*records, records[0])))
    captures = draw.draw(st.lists(st.sampled_from(files), max_size=4))
    _check_product(dataclasses.replace(data, files=tuple(captures)))


@given(
    segments=st.lists(
        st.from_regex("[a-z]{1,8}", fullmatch=True), min_size=1, max_size=4
    )
)
def test_generated_ownership(segments: list[str]) -> None:
    """Vary nested path segments while keeping all supplied paths aligned."""
    root = "/".join(segments)
    relative = "/".join(reversed(segments)) + "/site.yml"
    for owner in (root, root + "-sibling"):
        path = f"{owner}/{relative}"
        target = dataclasses.replace(TARGET, path=root, inputs=(path,))
        record = dataclasses.replace(FAIL, pair=checks.CheckPair(path, RULE))
        result = evaluate(
            target=target, files=(supplied(path, b""),), records=(record,)
        )
        assert result.complete is (root == owner), "Ownership boundary changed"
        assert (result.findings[0].identity is not None) is (root == owner), "Bad owner"
