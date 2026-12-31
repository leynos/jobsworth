"""Check that only a complete native Trivy report is decoded."""

import json

import pytest
from fixtures.trivy_witness import ROWS, finding, report, result

from jobsworth.trivy_report import Finding, ReportError, decode_report


def test_native_report() -> None:
    """Findings keep native order, so each pointer resolves in the report."""
    raw = report(result(ROWS, finding("CVE-1"), finding("GHSA-2")))
    decoded = decode_report(raw)
    assert (decoded.version, decoded.packages) == ("0.77.0", ROWS), "lost inventory"
    root = "/Results/0/Vulnerabilities/"
    expected = [
        Finding(f"{root}{index}", advisory, "smallvec", "1.6.0")
        for index, advisory in enumerate(["CVE-1", "GHSA-2"])
    ]
    assert list(decoded.findings) == expected, "lost a native finding"


def test_clean_report() -> None:
    """A listed inventory without findings is clean, not incomplete."""
    assert not decode_report(report(result())).findings, "invented a finding"


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        (b"", "malformed-report"),
        (report(result())[:-1], "malformed-report"),
        (b"[" * 200_000, "malformed-report"),
        (b"[]", "malformed-report"),
        (report(result(), SchemaVersion=True), "malformed-report"),
        (report(result(), SchemaVersion=3), "malformed-report"),
        (report(result(), Trivy={}), "malformed-report"),
        (report(result(), ArtifactType="container_image"), "malformed-report"),
        (report(result(), Results={}), "malformed-report"),
        (report(result(), ModifiedFindings=[]), "unexpected-field"),
        (report(), "missing-result"),
        (report(result(), Results=[]), "missing-result"),
        (report(result(), result()), "unexpected-result"),
        (report(result() | {"Target": "a/Cargo.lock"}), "unexpected-result"),
        (report(result() | {"Class": "os-pkgs"}), "unexpected-result"),
        (report(result() | {"Type": "npm"}), "unexpected-result"),
        (report(result() | {"ExperimentalModifiedFindings": []}), "unexpected-field"),
        (report(result(())), "malformed-package"),
        (report(result() | {"Packages": [{"Name": "a"}]}), "malformed-package"),
        (report(result() | {"Packages": None}), "malformed-package"),
        (report(result() | {"Vulnerabilities": None}), "malformed-finding"),
        (report(result() | {"Vulnerabilities": [1]}), "malformed-finding"),
        (report(result(ROWS[2:], finding())), "unlisted-finding"),
    ],
)
def test_rejected_report(raw: bytes, reason: str) -> None:
    """Each fault, on its own, prevents any finding from being returned."""
    with pytest.raises(ReportError) as failure:
        decode_report(raw)
    assert str(failure.value) == reason, "wrong static reason"


@pytest.mark.parametrize(
    "member", ["VulnerabilityID", "PkgID", "PkgName", "InstalledVersion"]
)
@pytest.mark.parametrize("value", [None, "", " ", 1])
def test_malformed_finding(member: str, value: object) -> None:
    """Every identity member must be nonblank text in every finding."""
    raw = report(result(ROWS, finding(), finding() | {member: value}))
    with pytest.raises(ReportError, match="malformed-finding"):
        decode_report(raw)


def test_inconsistent_package_identity() -> None:
    """The native package identifier must agree with the name and version."""
    raw = report(result(ROWS, finding() | {"PkgID": "witness@0.1.0"}))
    with pytest.raises(ReportError, match="malformed-finding"):
        decode_report(raw)


def test_duplicate_member() -> None:
    """A repeated JSON member is ambiguous, even with equal values."""
    raw = report(result())
    repeated = raw.replace(
        b'"SchemaVersion": 2', b'"SchemaVersion": 2, "SchemaVersion": 2'
    )
    assert json.loads(repeated) == json.loads(raw), "the control is not equivalent"
    with pytest.raises(ReportError, match="malformed-report"):
        decode_report(repeated)
