"""Isolate importer, link and owner validation independently of traversal."""

import json

import pytest

from jobsworth import js_inventory
from jobsworth.js_graph import Inventory


@pytest.mark.parametrize(
    ("snapshot", "spec", "error"),
    [
        ("foo@1.0.0(bar@2.0.0)", "*", "unsupported-feature"),
        ("foo@1.0.0(@team/bar@2.0.0)(baz@1.2.3)", "*", "unsupported-feature"),
        ("foo@2.0.0", "*", "conflict"),
        ("foo@1.0.0", "^1.0.0", "conflict"),
    ],
)
def test_pnpm_binding(snapshot: str, spec: str, error: str) -> None:
    """Distinguish unsupported peer syntax from a stale declaration or slot."""
    manifest = b'{"dependencies":{"foo":"*"}}'
    entry = {"specifier": spec, "version": "1.0.0"}
    lock = {
        "lockfileVersion": "9.0",
        "importers": {".": {"dependencies": {"foo": entry}}},
        "packages": {"foo@1.0.0": {}},
        "snapshots": {snapshot: {}},
    }
    result = js_inventory.admit_pnpm({".": manifest}, json.dumps(lock).encode())
    assert result == Inventory(errors=(error,)), (
        "wrong rejection for importer or snapshot"
    )


@pytest.mark.parametrize(
    ("other", "patterns"), [("web", ["apps/*"]), ("cli", ["apps/web"])]
)
def test_distinct_owners(other: str, patterns: list[str]) -> None:
    """All supplied members must be uniquely named and covered by selectors."""
    manifests = {
        ".": b"{}",
        "apps/web": b'{"name":"web"}',
        "apps/cli": json.dumps({"name": other}).encode(),
    }
    lock = {"lockfileVersion": "9.0", "importers": {path: {} for path in manifests}}
    result = js_inventory.admit_pnpm(
        manifests,
        json.dumps(lock).encode(),
        json.dumps({"packages": patterns}).encode(),
    )
    assert result == Inventory(errors=("ownership",)), "an ambiguous importer survived"


def test_duplicate_link_path() -> None:
    """An extra nested link cannot inherit a valid top-level link's owner."""
    root = {"workspaces": ["apps/web"]}
    link = {"resolved": "apps/web", "link": True}
    web = {"name": "web"}
    rows = {
        "": root,
        "apps/web": web,
        "node_modules/web": link,
        "apps/web/node_modules/web": link,
    }
    result = js_inventory.admit_npm(
        {".": json.dumps(root).encode(), "apps/web": json.dumps(web).encode()},
        json.dumps({"lockfileVersion": 3, "packages": rows}).encode(),
    )
    assert result == Inventory(errors=("ownership",)), (
        "misplaced link went unchallenged"
    )
