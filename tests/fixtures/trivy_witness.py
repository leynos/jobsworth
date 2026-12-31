"""Build native-shaped Trivy evidence for the report and collection tests.

The lock holds two sources of one package, because Trivy's report cannot tell
them apart. The report members match Trivy 0.77.0, reduced to the fields that
Jobsworth reads.
"""

import json
import typing as typ

if typ.TYPE_CHECKING:
    from pathlib import Path

REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"
FORK = f"git+https://example.com/smallvec#{'a' * 40}"
ROWS = (("smallvec", "1.6.0"), ("smallvec", "1.6.0"), ("witness", "0.1.0"))
FEED = {
    "Version": 2,
    "NextUpdate": "2027-01-01T07:08:14Z",
    "UpdatedAt": "2026-12-31T07:08:14Z",
}

LOCK = f"""version = 4

[[package]]
name = "smallvec"
version = "1.6.0"
source = "{FORK}"

[[package]]
name = "smallvec"
version = "1.6.0"
source = "{REGISTRY}"

[[package]]
name = "witness"
version = "0.1.0"
""".encode()


def finding(advisory: str = "CVE-2021-25900") -> dict[str, object]:
    """Report one advisory against the ambiguous package.

    Returns
    -------
    dict[str, object]
        A fresh vulnerability member that a test may change.
    """
    return {
        "VulnerabilityID": advisory,
        "PkgID": "smallvec@1.6.0",
        "PkgName": "smallvec",
        "InstalledVersion": "1.6.0",
        "Severity": "CRITICAL",
    }


def result(
    rows: tuple[tuple[str, str], ...] = ROWS, *findings: dict[str, object]
) -> dict[str, object]:
    """List packages and findings as Trivy does for one Cargo lock.

    Returns
    -------
    dict[str, object]
        A result, without a vulnerability member when it is clean.
    """
    listed: dict[str, object] = {
        "Target": "Cargo.lock",
        "Class": "lang-pkgs",
        "Type": "cargo",
        "Packages": [{"Name": name, "Version": version} for name, version in rows],
    }
    return listed | ({"Vulnerabilities": list(findings)} if findings else {})


def report(*results: dict[str, object], **changes: object) -> bytes:
    """Wrap results in Trivy's envelope, applying any changed members.

    Returns
    -------
    bytes
        A report with no result member when no results are given.
    """
    envelope: dict[str, object] = {
        "SchemaVersion": 2,
        "Trivy": {"Version": "0.77.0"},
        "ReportID": "01a2cc0e-069a-713d-8de6-d9b00745529d",
        "CreatedAt": "2026-12-31T13:23:20.986081876+01:00",
        "ArtifactName": ".",
        "ArtifactType": "filesystem",
    }
    listed = {"Results": list(results)} if results else {}
    return json.dumps(envelope | listed | changes).encode()


def workspace(root: Path) -> dict[str, typ.Any]:
    """Describe the witness lock as Cargo would, with one unused fork.

    Returns
    -------
    dict[str, Any]
        A format 1 document that tests may alter once.
    """
    member, leaf = "path+file:///w#witness@0.1.0", f"{REGISTRY}#smallvec@1.6.0"
    common = {"features": [], "dependencies": [], "deps": []}
    edge = {
        "pkg": leaf,
        "name": "smallvec",
        "dep_kinds": [{"kind": None, "target": None}],
    }
    return {
        "version": 1,
        "workspace_root": str(root),
        "workspace_members": [member],
        "packages": [
            {
                "id": member,
                "name": "witness",
                "version": "0.1.0",
                "source": None,
                "manifest_path": str(root / "Cargo.toml"),
            },
            {
                "id": leaf,
                "name": "smallvec",
                "version": "1.6.0",
                "source": REGISTRY,
                "manifest_path": "/cache/smallvec/Cargo.toml",
            },
        ],
        "resolve": {
            "nodes": [
                common | {"id": member, "dependencies": [leaf], "deps": [edge]},
                common | {"id": leaf, "features": ["union"]},
            ]
        },
    }
