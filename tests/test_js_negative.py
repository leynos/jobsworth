"""Check pnpm admission failures through the public inventory adapter.

Reuse the workspace and lock fixtures from tests/test_js_inventory.py.
Reject invalid workspace names and paths even when the importer agrees.
Keep missing importer targets visible as incomplete evidence.
"""

import pytest
import test_js_inventory as fixtures

from jobsworth.js_graph import Inventory
from jobsworth.js_inventory import admit_pnpm


@pytest.mark.parametrize("name", ["Web", "web client", "@te!m/web"])
def test_invalid_workspace_package(name: str) -> None:
    """Changing only a manifest name must reject an otherwise complete graph."""
    manifests = {
        ".": b"{}",
        fixtures.OWNER: fixtures.encode({**fixtures.member(), "name": name}),
    }
    result = admit_pnpm(
        manifests, fixtures.encode(fixtures.pnpm_lock()), b"packages: ['apps/*']"
    )
    assert result == Inventory(errors=("unsupported-feature",)), "Invalid package name"


@pytest.mark.parametrize("path", ["../escape", "apps/node_modules/x", "apps/.hidden"])
@pytest.mark.parametrize("wildcard", [True, False])
def test_invalid_workspace_directory(path: str, *, wildcard: bool) -> None:
    """Agreement of a manifest and importer cannot legitimize an unsafe owner."""
    lock = fixtures.pnpm_lock()
    importers = lock["importers"]
    assert isinstance(importers, dict), "Fixture must have importers"
    lock["importers"] = {
        path if key == fixtures.OWNER else key: value
        for key, value in importers.items()
    }
    manifests = {".": b"{}", path: fixtures.encode(fixtures.member())}
    pattern = path.rpartition("/")[0] + "/*" if wildcard else path
    workspace = fixtures.encode({"packages": [pattern]})
    result = admit_pnpm(manifests, fixtures.encode(lock), workspace)
    assert result == Inventory(errors=("ownership",)), "Unsafe workspace directory"


def test_missing_pnpm_importer_target() -> None:
    """An absent runtime target must preserve independent development evidence."""
    lock = fixtures.pnpm_lock()
    for table in ("packages", "snapshots"):
        entries = lock[table]
        assert isinstance(entries, dict), "Fixture must contain both pnpm tables"
        lock[table] = {
            key: value
            for key, value in entries.items()
            if key != f"app@{fixtures.VERSION}"
        }
    result = fixtures.pnpm(lock)
    assert result.errors == ("missing-edge",), (
        "Missing importer target must be explicit"
    )
    expected = [
        (fixtures.OWNER, "development", f"{name}@{fixtures.VERSION}")
        for name in ("shared", "tool")
    ]
    actual = [(row.owner, row.category, row.package.slot) for row in result.rows]
    assert actual == expected, "Keep the development closure only"
