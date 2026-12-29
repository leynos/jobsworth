"""Reconcile Bun manifest alternatives and retain missing edge identities."""

import base64
import json
import typing as typ

if typ.TYPE_CHECKING:
    import collections.abc as cabc

import pytest

from jobsworth.bun_profile import Inventory, inventory


def _entry(name: str, *children: str) -> list[object]:
    """Build a registry entry, e.g. a parent with two undeclared children.

    Returns
    -------
    list[object]
    """
    digest = base64.b64encode(bytes(64)).decode()
    return [
        f"{name}@1.0.0",
        "https://registry.npmjs.org/",
        {"dependencies": dict.fromkeys(children, "*")},
        "sha512-" + digest,
    ]


def _observe(
    root: cabc.Mapping[str, object],
    manifest: cabc.Mapping[str, object],
    packages: dict[str, list[object]],
    **options: object,
) -> Inventory:
    """Supply raw manifest and lock bytes to the public adapter.

    Returns
    -------
    Inventory
    """
    lock = {
        "lockfileVersion": 1,
        "configVersion": 1,
        "workspaces": {"": root},
        "packages": packages,
        **options,
    }
    return inventory(
        "bun.lock", json.dumps(lock).encode(), json.dumps(manifest).encode()
    )


def test_resolutions() -> None:
    """Compare manifest resolutions with the normalized lock overrides."""
    root = {"name": "demo", "dependencies": {"a": "^2"}}
    specs = {"a": "1.0.0"}
    manifest = root | {"resolutions": specs}
    packages = {"a": _entry("a")}
    result = _observe(root, manifest, packages, overrides=specs)
    assert not result.gaps, "resolution did not select the locked version"
    assert result.slots[0].runtime, "resolved slot missing"
    assert _observe(root, manifest, packages).gaps == ("manifest",), (
        "stale lock admitted"
    )
    both = manifest | {"overrides": specs}
    assert _observe(root, both, packages, overrides=specs).gaps == ("manifest",), (
        "ambiguous declarations accepted"
    )


def test_optional_root_peer() -> None:
    """Omission is permitted only with matching explicit peer metadata."""
    root = {"name": "demo", "dependencies": {"a": "*"}, "peerDependencies": {"b": "*"}}
    locked = root | {"optionalPeers": ["b"]}
    manifest = root | {"peerDependenciesMeta": {"b": {"optional": True}}}
    packages = {"a": _entry("a")}
    result = _observe(locked, manifest, packages)
    assert not result.gaps, "absent optional peer treated as required"
    assert [s.path for s in result.slots] == ["a"], "unexpected peer slot"
    assert _observe(root, manifest, packages).gaps == ("manifest",), (
        "manifest mismatch missed"
    )
    assert _observe(locked, root, packages).gaps == ("manifest",), (
        "lock mismatch missed"
    )
    packages["b"] = _entry("b")
    assert _observe(locked, manifest, packages).slots[1].runtime, "present peer omitted"


@pytest.mark.parametrize(
    "host",
    [
        "-",
        "a-.com",
        "a..com",
        "-pkg.example",
        "x" * 64 + ".com",
        ".".join(["a" * 63] * 4),
    ],
)
def test_bad_registry(host: str) -> None:
    """Malformed DNS never supplies known registry evidence."""
    root = {"name": "demo", "dependencies": {"a": "*"}}
    item = _entry("a")
    item[1] = "https://" + host
    result = _observe(root, root, {"a": item})
    assert result.gaps == ("unknown-registry",), "invalid host accepted"


def test_missing_edges() -> None:
    """Retain distinct missing root and child edges across shared traversals."""
    root = {
        "name": "demo",
        "dependencies": {"a": "*", "x": "*"},
        "devDependencies": {"a": "*", "b": "*", "y": "*"},
    }
    packages = {"a": _entry("a", "x", "y"), "b": _entry("b", "x")}
    result = _observe(root, root, packages)
    assert result.gaps == ("missing-edge",), "absence concealed"
    assert result.missing_edges[:2] == (("", "x"), ("", "y")), (
        "missing root diagnostics"
    )
    assert result.missing_edges[2:4] == (("a", "x"), ("a", "y")), "shared edges lost"
    assert result.missing_edges[4:] == (("b", "x"),), "duplicate or missing dev edge"


def test_scoped_parent_fallback() -> None:
    """Resolve a nested scoped owner to its nearest enclosing dependency."""
    root = {"name": "demo", "dependencies": {"a": "*"}}
    packages = {
        "a": _entry("a", "@scope/b"),
        "a/@scope/b": _entry("@scope/b", "c"),
        "a/c": _entry("c"),
        "c": _entry("c"),
    }
    result = _observe(root, root, packages)
    observed = {s.path for s in result.slots if s.runtime}
    expected = {"a", "a/@scope/b", "a/c"}
    assert observed == expected, "incorrect enclosing scope"
    assert result.gaps == ("unclassified",), "unselected root c hidden"


def test_invalid_peer_specification() -> None:
    """An invalid peer request cannot become a satisfied version."""
    root = {"name": "demo", "peerDependencies": {"a": "invalid!"}}
    result = _observe(root, root, {"a": _entry("a")})
    assert result.gaps == ("version-request",), "invalid range accepted"
    assert result.slots[0].runtime, "peer evidence discarded"


def test_blank_before_final_comma() -> None:
    """Permit whitespace before a trailing comma without accepting empty keys."""
    root = {"name": "demo", "dependencies": {"a": "*"}}
    packages = {"a": _entry("a")}
    doc = {
        "lockfileVersion": 1,
        "configVersion": 1,
        "workspaces": {"": root},
        "packages": packages,
    }
    raw = json.dumps(doc)[:-1] + " \t, }"
    result = inventory("bun.lock", raw.encode(), json.dumps(root).encode())
    assert not result.gaps, "legal whitespace rejected"
    assert len(result.slots) == 1, "slot lost during normalization"
