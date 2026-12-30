"""Reconcile Bun manifest alternatives and retain missing edge identities.

Exercise bun_profile.inventory at the manifest and lock boundary.
These cases supplement the shared graph in test_bun_profile by checking
the independent diagnostics emitted for incomplete evidence.
"""

import base64
import json
import typing as typ

if typ.TYPE_CHECKING:
    import collections.abc as cabc

import pytest

from jobsworth.bun_profile import Inventory, inventory

_ROOT = {"name": "demo", "dependencies": {"a": "*"}}
_PEER_ROOT = _ROOT | {"peerDependencies": {"b": "*"}}


def _entry(
    name: str, *children: str, url: str = "https://registry.npmjs.org/"
) -> list[object]:
    """Build a registry entry, e.g. a parent with two undeclared children.

    Returns
    -------
    list[object]
    """
    digest = base64.b64encode(bytes(64)).decode()
    return [
        f"{name}@1.0.0",
        url,
        {"dependencies": dict.fromkeys(children, "*")},
        "sha512-" + digest,
    ]


def _observe(
    root: cabc.Mapping[str, object],
    manifest: cabc.Mapping[str, object],
    packages: dict[str, list[object]],
    patches: dict[str, bytes] | None = None,
    /,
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
        "bun.lock", json.dumps(lock).encode(), json.dumps(manifest).encode(), patches
    )


def _assert_rejected(result: Inventory, reason: str) -> None:
    """Check atomic rejection, including absence of derived edge diagnostics."""
    assert result.gaps == (reason,), "unexpected rejection reason"
    assert not result.slots, "partial inventory escaped rejection"
    assert not result.missing_edges, "rejected input reached traversal"
    assert not result.uncertain_peers, "rejected input retained uncertain peers"


def test_resolutions() -> None:
    """Compare manifest resolutions with the normalized lock overrides."""
    root = {"name": "demo", "dependencies": {"a": "^2"}}
    specs = {"a": "1.0.0"}
    manifest = root | {"resolutions": specs}
    packages = {"a": _entry("a")}
    result = _observe(root, manifest, packages, overrides=specs)
    assert result.gaps == ("unknown-registry",), (
        "resolution did not select the locked version"
    )
    assert result.slots[0].runtime, "resolved slot missing"
    _assert_rejected(_observe(root, manifest, packages), "manifest")
    both = manifest | {"overrides": specs}
    _assert_rejected(_observe(root, both, packages, overrides=specs), "manifest")


@pytest.mark.parametrize("side", ["lock", "manifest"])
def test_one_sided_patch(side: str) -> None:
    """A patch declaration must agree on both sides before binding a slot."""
    patches = {"patchedDependencies": {"a@1.0.0": "patches/a.patch"}}
    manifest = _ROOT | patches if side == "manifest" else _ROOT
    lock = patches if side == "lock" else {}
    blobs = {"patches/a.patch": b"patch"} if lock else {}
    result = _observe(_ROOT, manifest, {"a": _entry("a")}, blobs, **lock)
    _assert_rejected(result, "manifest")


def test_optional_root_peer() -> None:
    """Omission is permitted only with matching explicit peer metadata."""
    root = _PEER_ROOT
    locked = root | {"optionalPeers": ["b"]}
    manifest = root | {"peerDependenciesMeta": {"b": {"optional": True}}}
    packages = {"a": _entry("a")}
    result = _observe(locked, manifest, packages)
    assert result.gaps == ("unknown-registry",), (
        "absent optional peer treated as required"
    )
    assert [s.path for s in result.slots] == ["a"], "unexpected peer slot"
    _assert_rejected(_observe(root, manifest, packages), "manifest")
    unresolved = _observe(locked, root, packages)
    assert unresolved.missing_edges == (("", "b"),), "unresolved peer suppressed"
    assert unresolved.gaps == ("missing-edge", "unknown-registry"), (
        "wrong required peer diagnostic"
    )
    packages["b"] = _entry("b")
    _assert_rejected(_observe(locked, root, packages), "manifest")
    assert _observe(locked, manifest, packages).slots[1].runtime, "present peer omitted"


def test_missing_edges() -> None:
    """Retain distinct missing root and child edges across shared traversals."""
    root = {
        "name": "demo",
        "dependencies": {"a": "*", "x": "*"},
        "devDependencies": {"a": "*", "b": "*", "y": "*"},
    }
    packages = {"a": _entry("a", "x", "y"), "b": _entry("b", "x")}
    result = _observe(root, root, packages)
    assert result.gaps == ("missing-edge", "unknown-registry"), "absence concealed"
    assert result.missing_edges[:2] == (("", "x"), ("", "y")), (
        "missing root diagnostics"
    )
    assert result.missing_edges[2:4] == (("a", "x"), ("a", "y")), "shared edges lost"
    assert result.missing_edges[4:] == (("b", "x"),), "duplicate or missing dev edge"


def test_scoped_parent_fallback() -> None:
    """Resolve a nested scoped owner to its nearest enclosing dependency."""
    root = _ROOT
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
    assert result.gaps == ("unclassified", "unknown-registry"), (
        "unselected root c hidden"
    )


def test_invalid_peer_specification() -> None:
    """An invalid peer request cannot become a satisfied version."""
    root = {"name": "demo", "peerDependencies": {"a": "invalid!"}}
    result = _observe(root, root, {"a": _entry("a")})
    assert result.gaps == ("unknown-registry", "version-request"), (
        "invalid range accepted"
    )
    assert result.slots[0].runtime, "peer evidence discarded"


def test_blank_before_final_comma() -> None:
    """Permit whitespace before a trailing comma without accepting empty keys."""
    root = _ROOT
    packages = {"a": _entry("a")}
    doc = {
        "lockfileVersion": 1,
        "configVersion": 1,
        "workspaces": {"": root},
        "packages": packages,
    }
    raw = json.dumps(doc)[:-1] + " \t, }"
    result = inventory("bun.lock", raw.encode(), json.dumps(root).encode())
    assert result.gaps == ("unknown-registry",), "legal whitespace rejected"
    assert len(result.slots) == 1, "slot lost during normalization"


@pytest.mark.parametrize(
    "url",
    [
        "",
        "https://example.com/",
        "https://-",
        "https://a-.com",
        "https://a..com",
        "https://-pkg.example",
        "https://" + "x" * 64 + ".com",
        "https://" + ".".join(["a" * 63] * 4),
        "http://registry.npmjs.org/",
        "https://example.com/a/-/a-1.0.0.tgz?part=%2F",
    ],
)
def test_source_url(url: str) -> None:
    """Preserve the exact raw package URL without inferring a registry."""
    result = _observe(_ROOT, _ROOT, {"a": _entry("a", url=url)})
    assert result.gaps == ("unknown-registry",), "origin inferred from URL"
    (slot,) = result.slots
    assert slot.package_url == url, "raw package URL changed"
    assert not slot.registry, "synthetic registry"
    if url:
        assert url not in repr(result), "package URL exposed in representation"


@pytest.mark.parametrize(
    ("path", "identity", "reason"),
    [
        ("a", "b", "identity"),
        ("a/@scope/b", "@other/b", "identity"),
        ("a", "bad!", "name"),
    ],
)
def test_bad_identity(path: str, identity: str, reason: str) -> None:
    """Require the final component of every slot to match the package."""
    root = _ROOT
    result = _observe(root, root, {path: _entry(identity)})
    _assert_rejected(result, reason)


@pytest.mark.parametrize(
    ("peer", "declaration"),
    [("unknown", {}), ("a", {"extra": False}), ("a", {"optional": 0})],
)
def test_bad_peer_metadata(peer: str, declaration: dict[str, object]) -> None:
    """Reject undeclared peer keys, unknown fields and numeric booleans."""
    root = {"name": "demo", "peerDependencies": {"a": "*"}}
    manifest = root | {"peerDependenciesMeta": {peer: declaration}}
    result = _observe(root, manifest, {"a": _entry("a")})
    _assert_rejected(result, "manifest")


def _patched(path: str, blob: bytes, *, ambiguous: bool = False) -> Inventory:
    """Supply opaque patch bytes to one or two identical package slots.

    Returns
    -------
    Inventory
    """
    root = _ROOT
    patches = {"patchedDependencies": {"a@1.0.0": path}}
    packages = {"a": _entry("a", "a")} if ambiguous else {"a": _entry("a")}
    if ambiguous:
        packages["a/a"] = _entry("a")
    return _observe(root, root | patches, packages, {path: blob}, **patches)


@pytest.mark.parametrize("path", ["../fix.patch", "./fix.patch", "a//fix.patch"])
def test_patch_path(path: str) -> None:
    """Refuse invalid patch components even with corresponding bytes."""
    result = _patched(path, b"patch")
    assert result.gaps == ("patch",), "unsafe relative path"
    assert not result.slots, "untrusted path retained"


def test_duplicate_patch_target() -> None:
    """Refuse an ambiguous patch while retaining both observed slots."""
    result = _patched("a.patch", b"patch", ambiguous=True)
    assert result.gaps == ("patch", "unknown-registry"), "ambiguous patch accepted"
    assert [s.patch_digest for s in result.slots] == [None, None], "patch attached"


def test_patch_size() -> None:
    """Check the exact patch budget before hashing."""
    data = bytes(8 * 1024 * 1024)
    exact = _patched("a.patch", data)
    assert exact.slots[0].patch_digest, "at-limit patch excluded"
    over = _patched("a.patch", data + b"x")
    assert over.gaps == ("limit",), "large patch admitted"
    assert not over.slots, "partial patch records"


def _boundary(limit: int, kind: str) -> Inventory:
    """Construct exact-size lock records, independent of production limits.

    Returns
    -------
    Inventory
    """
    root = _ROOT
    packages: dict[str, list[object]]
    match kind:
        case "slots":
            packages = {str(i): _entry(str(i)) for i in range(limit)}
        case "edges":
            packages = {"a": _entry("a", *(str(i) for i in range(limit)))}
        case _:
            packages = {"a" * limit: _entry("a" * limit)}
    return _observe(root, root, packages)


@pytest.mark.parametrize(
    ("kind", "limit"), [("slots", 10_000), ("edges", 100_000), ("path", 512)]
)
def test_graph_boundary(kind: str, limit: int) -> None:
    """Exercise exact and excessive graph sizes on the public profile."""
    assert _boundary(limit, kind).slots, "at-limit graph excluded"
    result = _boundary(limit + 1, kind)
    assert result.gaps == ("limit",), "oversized graph accepted"
    assert not result.slots, "graph partly published"


@pytest.mark.parametrize("kind", ["bytes", "values"])
def test_document_boundary(kind: str) -> None:
    """Exercise exact JSON limits before checking lock generation."""
    if kind == "bytes":
        raw = b"{}".ljust(8 * 1024 * 1024)
        larger = raw + b" "
    else:
        raw = b'{"items":[' + b"0," * 199997 + b"0]}"
        larger = raw[:-2] + b",0]}"
    _assert_rejected(inventory("bun.lock", raw, b"{}"), "generation")
    result = inventory("bun.lock", larger, b"{}")
    assert result.gaps == ("limit",), "document limit ignored"
    assert not result.slots, "partial oversized document"


@pytest.mark.parametrize("declared_optional", [True, False])
def test_root_dependency(*, declared_optional: bool) -> None:
    """Keep present optional dependencies and prioritize required declarations."""
    deps = {"a": "*"} if declared_optional else {"a": "*", "b": "*"}
    root = {"name": "demo", "dependencies": deps, "optionalDependencies": {"b": "*"}}
    absent = _observe(root, root, {"a": _entry("a")})
    expected = () if declared_optional else (("", "b"),)
    assert absent.missing_edges == expected, "root edge classified incorrectly"
    present = _observe(root, root, {"a": _entry("a"), "b": _entry("b")})
    assert present.slots[1].runtime, "present optional root not reached"
    assert not present.slots[1].development, "optional root classified as development"


@pytest.mark.parametrize("required", [True, False])
def test_package_dependency(*, required: bool) -> None:
    """Omitted optional children are allowed unless also required."""
    root = _ROOT
    parent = _entry("a")
    meta = {"optionalDependencies": {"b": "*"}}
    if required:
        meta["dependencies"] = {"b": "*"}
    parent[2] = meta
    absent = _observe(root, root, {"a": parent})
    expected = (("a", "b"),) if required else ()
    assert absent.missing_edges == expected, "package edge misclassified"
    present = _observe(root, root, {"a": parent, "b": _entry("b")})
    assert present.slots[1].runtime, "present optional child not reached"


@pytest.mark.parametrize("unresolved", [True, False])
def test_required_root_peer(*, unresolved: bool) -> None:
    """An explicit false marker requires the peer even if Bun could not resolve it."""
    root = _PEER_ROOT
    manifest = root | {"peerDependenciesMeta": {"b": {"optional": False}}}
    lock = root | {"optionalPeers": ["b"]} if unresolved else root
    result = _observe(lock, manifest, {"a": _entry("a")})
    assert result.missing_edges == (("", "b"),), "required root peer omitted"
    assert result.slots[0].runtime, "known slot hidden"


def test_empty_declarations() -> None:
    """Omitted groups are empty, but null and non-empty declarations differ."""
    packages = {"a": _entry("a")}
    root = {"name": "demo", "dependencies": {"a": "*"}}
    empty = root | {"devDependencies": {}}
    expected = _observe(root, root, packages)
    assert expected.slots, "positive inventory missing"
    workspace = root | {"workspaces": ["apps/*"]}
    _assert_rejected(_observe(root, workspace, packages), "ownership")
    assert _observe(root, empty, packages) == expected, "empty manifest group"
    assert _observe(empty, root, packages) == expected, "empty lock group"
    for invalid in (None, [], {"extra": "*"}):
        manifest = root | {"devDependencies": invalid}
        _assert_rejected(_observe(root, manifest, packages), "manifest")


def test_required_without_packages() -> None:
    """Retain missing roots even when no dependency resolved."""
    root = {"name": "demo", "dependencies": {"a": "*"}}
    result = _observe(root, root, {})
    assert result.gaps == ("missing-edge",), "missing root"
    assert result.missing_edges == (("", "a"),), "lost root edge"
    blank = {"name": "demo", "dependencies": {}}
    _assert_rejected(_observe(blank, blank, {}), "empty")


def test_only_optional_omissions() -> None:
    """Preserve unrelated slots and their missing edges after omissions."""
    root = {"name": "demo", "optionalDependencies": {"a": "*"}}
    result = _observe(root, root, {"b": _entry("b", "c")})
    assert result.gaps == ("missing-edge", "unclassified", "unknown-registry"), (
        "wrong gaps"
    )
    assert result.missing_edges == (("b", "c"),), "lost child edge"
    (slot,) = result.slots
    assert slot.path == "b", "unclassified slot discarded"
    assert not slot.runtime, "unexpected runtime"
    assert not slot.development, "unexpected development"
