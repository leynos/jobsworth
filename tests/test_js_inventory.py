"""Check workspace ownership and per-category identities for both lock formats.

Build inert lock fixtures for both adapters and test ownership, slot
identity and diagnostics through the public inventory entry points.
"""

import json

import pytest

from jobsworth.js_graph import Inventory
from jobsworth.js_inventory import admit_npm, admit_pnpm


def test_npm_owner() -> None:
    """A missing workspace cannot look like an empty root."""
    manifests = {".": b'{"workspaces":["apps/*"]}'}
    lock = b'{"lockfileVersion":3,"packages":{"":{"workspaces":["apps/*"]}}}'
    result = admit_npm(manifests, lock)
    assert result.errors == ("ownership",), "missing owner accepted"
    assert not result.rows, "invalid owner leaked rows"


@pytest.mark.parametrize("version", ["8.0", "10.0"])
def test_pnpm_generation(version: str) -> None:
    """Only generation nine can supply pnpm snapshot edges."""
    result = admit_pnpm({".": b"{}"}, f"lockfileVersion: '{version}'".encode())
    assert result.errors == ("unsupported-version",), "unsupported generation accepted"


def encode(value: object) -> bytes:
    """Encode a fixture as JSON, also valid flow-style YAML.

    Returns
    -------
    The UTF-8 bytes.
    """
    return json.dumps(value).encode()


VERSION = "1.0.0"
OWNER = "apps/web"
DEPENDENCIES = {"dependencies": "app", "devDependencies": "tool"}
SRI = "sha512-" + "A" * 86 + "=="
NAMES = ("app", "tool", "shared")


def resolution(name: str) -> dict[str, str]:
    """Build package metadata for the inert test registry.

    Returns
    -------
    The synthetic tarball and integrity declaration.
    """
    return {"tarball": f"https://example.org/{name}.tgz", "integrity": SRI}


def member() -> dict[str, object]:
    """Return one workspace with both dependency categories.

    Returns
    -------
    The member manifest.
    """
    return {
        "name": "web",
        **{field: {name: VERSION} for field, name in DEPENDENCIES.items()},
    }


def npm_rows() -> dict[str, dict[str, object]]:
    """Construct an installed tree with shared hoisted dependency.

    Returns
    -------
    The package-lock packages table.
    """
    rows: dict[str, dict[str, object]] = {
        "": {"workspaces": ["apps/*"]},
        OWNER: member(),
        "node_modules/web": {"link": True, "resolved": OWNER},
    }
    for name in NAMES:
        rows[f"node_modules/{name}"] = {
            "version": VERSION,
            "resolved": resolution(name)["tarball"],
            "integrity": SRI,
            "dependencies": {} if name == "shared" else {"shared": VERSION},
        }
    return rows


def npm(rows: dict[str, dict[str, object]]) -> Inventory:
    """Admit an npm fixture against its independent manifest pair.

    Returns
    -------
    The public profile result.
    """
    return admit_npm(
        {".": encode({"workspaces": ["apps/*"]}), OWNER: encode(member())},
        encode({"lockfileVersion": 3, "packages": rows}),
    )


def pnpm_lock() -> dict[str, object]:
    """Construct independent snapshot and metadata tables.

    Returns
    -------
    The pnpm document before serialization.
    """
    importer = {
        field: {name: {"specifier": VERSION, "version": VERSION}}
        for field, name in DEPENDENCIES.items()
    }
    return {
        "lockfileVersion": "9.0",
        "importers": {".": {}, OWNER: importer},
        "packages": {
            f"{name}@{VERSION}": {"resolution": resolution(name)} for name in NAMES
        },
        "snapshots": {
            f"{name}@{VERSION}": {}
            if name == "shared"
            else {"dependencies": {"shared": VERSION}}
            for name in NAMES
        },
    }


def pnpm(lock: dict[str, object]) -> Inventory:
    """Exercise the pnpm profile against supplied workspace bytes.

    Returns
    -------
    The public profile result.
    """
    return admit_pnpm(
        {".": b"{}", OWNER: encode(member())},
        encode(lock),
        b"packages:\n  - 'apps/*'\n",
    )


@pytest.mark.parametrize("profile", ["npm", "pnpm"])
def test_workspace(profile: str) -> None:
    """Prove both nonempty categories, identities and exact locked sources."""
    result = npm(npm_rows()) if profile == "npm" else pnpm(pnpm_lock())
    assert not result.errors, "unexpected evidence gaps"
    expected = [
        (OWNER, "development", "shared"),
        (OWNER, "development", "tool"),
        (OWNER, "runtime", "app"),
        (OWNER, "runtime", "shared"),
    ]
    assert [
        (row.owner, row.category, row.package.name) for row in result.rows
    ] == expected, "wrong owner or category"
    for item in result.rows:
        pkg = item.package
        assert pkg.version == VERSION, "different installed version"
        assert pkg.source == resolution(pkg.name)["tarball"], "wrong tarball identity"
        assert pkg.integrity == SRI, "integrity declaration lost"
        assert pkg.slot == (
            f"node_modules/{pkg.name}" if profile == "npm" else f"{pkg.name}@{VERSION}"
        ), "wrong installed slot"


def _nested_dependency(
    name: str, version: str, specifier: str
) -> tuple[str, Inventory]:
    """Supply a nested installation that can shadow a hoisted dependency.

    Returns
    -------
    The expected installed path and the observed npm inventory.
    """
    rows = npm_rows()
    slot = f"node_modules/app/node_modules/{name}"
    rows[slot] = {**rows["node_modules/shared"], "version": version}
    rows["node_modules/app"]["dependencies"] = {name: specifier}
    return slot, npm(rows)


def test_nested_slot() -> None:
    """A child-local copy wins over the root hoisted version."""
    nested, result = _nested_dependency("shared", "1.0.1", "^1.0.0")
    assert not result.errors, "unexpected nested gap"
    assert {
        (r.category, r.package.slot) for r in result.rows if r.package.name == "shared"
    } == {("development", "node_modules/shared"), ("runtime", nested)}, (
        "nearest slot lost"
    )


@pytest.mark.parametrize(
    ("field", "reason"),
    [("resolved", "missing-source"), ("integrity", "missing-integrity")],
)
def test_unresolved(field: str, reason: str) -> None:
    """Known version evidence survives missing registry information."""
    rows = npm_rows()
    del rows["node_modules/app"][field]
    result = npm(rows)
    assert result.errors == (reason,), "wrong gap recorded"
    assert len(result.rows) == 4, "known occurrence discarded"


def test_missing_edge() -> None:
    """An edge cannot resolve through a sibling workspace package."""
    rows = npm_rows()
    del rows["node_modules/shared"]
    result = npm(rows)
    assert result.errors == ("missing-edge",), "missing edge hidden"
    assert sorted(item.package.name for item in result.rows) == ["app", "tool"], (
        "incomplete rows invented"
    )


@pytest.mark.parametrize(
    ("slot", "field", "value", "code"),
    [
        (OWNER, "name", "wrong", "ownership"),
        (OWNER, "dependencies", {}, "conflict"),
        ("node_modules/web", "resolved", "apps/other", "ownership"),
        ("node_modules/app", "version", "2.0.0", "conflict"),
        ("node_modules/app", "version", "1.0.0(other@1.2.3)", "unsupported-feature"),
        (
            "node_modules/tool",
            "resolved",
            "https://secret@example.org/pkg.tgz",
            "unsupported-feature",
        ),
        ("node_modules/tool", "integrity", "unknown", "unsupported-feature"),
        ("node_modules/app", "peerDependencies", {}, "unsupported-feature"),
        ("node_modules/app", "optional", True, "unsupported-feature"),
        ("node_modules/app", "devDependencies", {"dev": "*"}, "unsupported-feature"),
        (
            "node_modules/app",
            "resolved",
            "https://example.org/../app.tgz",
            "unsupported-feature",
        ),
        (
            "node_modules/tool",
            "resolved",
            "https://example.org/./tool.tgz",
            "unsupported-feature",
        ),
        ("node_modules/app", "name", "renamed", "unsupported-feature"),
        (
            "node_modules/app",
            "dependencies",
            {"pkg": "file:abc"},
            "unsupported-feature",
        ),
        ("", "overrides", {}, "unsupported-feature"),
    ],
)
def test_rejection(slot: str, field: str, value: object, code: str) -> None:
    """Malformed inputs invalidate the entire graph and preserve no secrets."""
    rows = npm_rows()
    rows[slot][field] = value
    assert npm(rows) == Inventory(errors=(code,)), "invalid npm evidence accepted"


@pytest.mark.parametrize(
    ("key", "value", "reason"),
    [
        ("snapshots", {}, "conflict"),
        ("importers", {".": {}}, "ownership"),
        ("overrides", {}, "unsupported-feature"),
        ("importers", {".": {}, OWNER: {}}, "conflict"),
    ],
)
def test_pnpm_mismatch(key: str, value: object, reason: str) -> None:
    """Reject stale metadata and unmatched importers."""
    assert pnpm({**pnpm_lock(), key: value}) == Inventory(errors=(reason,)), (
        "stale pnpm evidence accepted"
    )


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        (b"a: 1\na: 2", "duplicate-key"),
        (b"a: &alias 1\nb: *alias", "malformed"),
        (b"a: !!str text", "malformed"),
        (b"[", "malformed"),
        (b"", "malformed"),
        (b"\xff", "malformed"),
        (b"1", "malformed"),
        (b"x: " + b"[" * 48 + b"]" * 48, "unsupported-version"),
        (b"x: " + b"[" * 49 + b"]" * 49, "limit"),
    ],
)
def test_yaml(payload: bytes, reason: str) -> None:
    """YAML documents are bounded and cannot invoke constructors."""
    assert admit_pnpm({".": b"{}"}, payload) == Inventory(errors=(reason,)), (
        "unexpected YAML admission"
    )


def test_json_duplicate() -> None:
    """A repeated generation key cannot override policy."""
    assert admit_npm({}, b'{"v":1,"v":2}').errors == ("duplicate-key",), (
        "duplicate key accepted"
    )


def test_mixed_ownership() -> None:
    """A second importer source cannot contradict pnpm-workspace.yaml."""
    result = admit_pnpm(
        {".": b'{"workspaces":["elsewhere"]}', OWNER: encode(member())},
        encode(pnpm_lock()),
        b"packages: ['apps/*']",
    )
    assert result == Inventory(errors=("ownership",)), "contradictory owner accepted"


def test_json_nonfinite() -> None:
    """Reject nonstandard JSON even in an unused metadata field."""
    raw = b'{"lockfileVersion":3,"packages":{"":{}},"other":NaN}'
    assert admit_npm({".": b"{}"}, raw).errors == ("malformed",), (
        "nonfinite JSON value accepted"
    )


def test_pnpm_metadata_conflict() -> None:
    """Contradictory package metadata cannot replace the snapshot version."""
    document = pnpm_lock()
    packages = {f"{name}@{VERSION}": {"version": "2.0.0"} for name in NAMES}
    assert pnpm({**document, "packages": packages}).errors == ("conflict",), (
        "contradictory version accepted"
    )


def test_npm_workspace_collision() -> None:
    """An installed registry package must not replace a declared workspace."""
    rows = npm_rows()
    rows["node_modules/web"] = {"version": VERSION}
    assert npm(rows).errors == ("ownership",), "workspace name shadowed"


def test_workspace_dependency_rejected() -> None:
    """A link may establish ownership but cannot supply a registry occurrence."""
    rows = npm_rows()
    root = {**rows[""], "dependencies": {"web": "*"}}
    lock = encode({"lockfileVersion": 3, "packages": {**rows, "": root}})
    result = admit_npm({".": encode(root), OWNER: encode(member())}, lock)
    assert result == Inventory(errors=("unsupported-feature",)), (
        "a workspace dependency must invalidate all other package rows"
    )


def test_workspace_shadow() -> None:
    """An installed nested package takes precedence over a workspace link."""
    slot, result = _nested_dependency("web", "2.0.0", "*")
    assert not result.errors, "the nearest registry slot was rejected"
    assert any(row.package.slot == slot for row in result.rows), "shadow lost"


def test_orphan_slot() -> None:
    """A lock-only package stays outside all owner closures."""
    rows = npm_rows()
    rows["node_modules/orphan"] = {
        **rows["node_modules/app"],
        "resolved": resolution("orphan")["tarball"],
    }
    result = npm(rows)
    assert result.errors == ("orphan-slot",), "orphan gap absent"
    assert sorted(row.package.name for row in result.rows) == [
        "app",
        "shared",
        "shared",
        "tool",
    ], "orphan entered closure"


def test_empty_inventory() -> None:
    """An admitted root with no edges has a distinct gap."""
    result = admit_npm({".": b"{}"}, b'{"lockfileVersion":3,"packages":{"":{}}}')
    assert result == Inventory(errors=("empty",)), "empty root reported complete"
