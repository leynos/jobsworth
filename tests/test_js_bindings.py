"""Isolate importer, link and owner validation independently of traversal.

Exercise the public inventory adapters with conflicting lock metadata
to verify that the whole workspace is rejected with a precise diagnostic.
"""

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
    result = _admit_single(manifest, spec, snapshot, {})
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


@pytest.mark.parametrize("location", ["manifest", "snapshot"])
def test_unqualified_peers(location: str) -> None:
    """Peer metadata must reject plain snapshot keys even without a suffix."""
    manifest: dict[str, object] = {"dependencies": {"foo": "*"}}
    snapshot: dict[str, object] = {}
    if location == "manifest":
        manifest["peerDependenciesMeta"] = {"bar": {"optional": True}}
    else:
        snapshot["transitivePeerDependencies"] = ["bar"]
    observed = _admit_single(json.dumps(manifest).encode(), "*", "foo@1.0.0", snapshot)
    assert observed == Inventory(errors=("unsupported-feature",)), (
        "peer metadata silently ignored"
    )


def _admit_single(
    manifest: bytes, spec: str, key: str, snapshot: dict[str, object]
) -> Inventory:
    """Bind one declared package to the supplied snapshot key and metadata.

    Returns
    -------
    The public pnpm inventory decision.
    """
    entry = {"specifier": spec, "version": "1.0.0"}
    lock = {
        "lockfileVersion": "9.0",
        "importers": {".": {"dependencies": {"foo": entry}}},
        "packages": {"foo@1.0.0": {}},
        "snapshots": {key: snapshot},
    }
    return js_inventory.admit_pnpm({".": manifest}, json.dumps(lock).encode())
