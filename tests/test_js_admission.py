"""Check workspace ownership and wire limits through both public adapters.

Use dependency-free roots so the empty inventory diagnostic witnesses
successful admission before any reachability or registry concerns.
"""

import typing as typ

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.js_graph import Inventory, InventoryError
from jobsworth.js_inventory import admit_npm, admit_pnpm
from jobsworth.js_manifest import check_workspace
from jobsworth.js_ownership import reconcile
from jobsworth.js_values import Owner, directory, source
from jobsworth.js_workspace import satisfies
from tests.test_js_inventory import encode

if typ.TYPE_CHECKING:
    import collections.abc as cabc


def _npm(packages: cabc.Mapping[str, object]) -> bytes:
    """Encode the supplied package-lock v3 table.

    Returns
    -------
    bytes
        A JSON lock for the npm adapter.
    """
    return encode({"lockfileVersion": 3, "packages": packages})


@pytest.mark.parametrize(("size", "error"), [(1024, "empty"), (1025, "malformed")])
def test_name_boundary(size: int, error: str) -> None:
    """Check that the root package name reaches the text length guard."""
    root = {"name": "a" * size}
    result = admit_npm({".": encode(root)}, _npm({"": root}))
    assert result == Inventory(errors=(error,)), "package name length changed"


def test_item_limits() -> None:
    """Keep the byte count small enough to isolate the item count."""
    payload = [0] * 100_001
    manifests = {".": b"{}"}
    expected = Inventory(errors=("limit",))
    result = admit_npm(manifests, _npm({"": {}, "payload": payload}))
    assert result == expected, "JSON traversal admitted too many values"
    yaml = encode({"lockfileVersion": "9.0", "payload": payload})
    assert admit_pnpm(manifests, yaml) == expected, "YAML event cap was lost"
    # Empty sequences cost two parse events but only one decoded value.
    events = encode({"payload": [[]] * 50_000})
    assert admit_pnpm(manifests, events) == expected, "YAML parsing exceeded its budget"


def test_root_link() -> None:
    """A matching root name does not authorize a self-link."""
    root = {"name": "app"}
    lock = _npm({"": root, "node_modules/app": {"link": True, "resolved": "."}})
    result = admit_npm({".": encode(root)}, lock)
    assert result == Inventory(errors=("ownership",)), "root became its own member"


def test_workspace_version() -> None:
    """A lock owner with another version cannot stand for this manifest."""
    root = {"workspaces": ["web"]}
    manifest = {"name": "web", "version": "1.0.0"}
    lock = _npm({
        "": root,
        "web": {**manifest, "version": "2.0.0"},
        "node_modules/web": {"link": True, "resolved": "web"},
    })
    result = admit_npm({".": encode(root), "web": encode(manifest)}, lock)
    assert result == Inventory(errors=("ownership",)), "owner version was ignored"


def test_pnpm_metadata() -> None:
    """Keep mismatched names distinct from unsupported workspace keys."""
    key = "app@1.0.0"
    lock = {"lockfileVersion": "9.0", "importers": {".": {}}}
    manifests = {".": b"{}"}
    mismatch = encode({
        **lock,
        "packages": {key: {"name": "wrong"}},
        "snapshots": {key: {}},
    })
    result = admit_pnpm(manifests, mismatch)
    assert result == Inventory(errors=("conflict",)), "snapshot name mismatch"
    extra = admit_pnpm(manifests, encode(lock), b'{"unknown": true}')
    assert extra == Inventory(errors=("unsupported-feature",)), "unknown workspace key"


@given(
    labels=st.lists(st.integers(1, 10), unique=True, min_size=2, max_size=5),
    mode=st.sampled_from((
        "exact",
        "wildcard",
        "overlap",
        "repeat",
        "missing",
        "duplicate",
        "nested",
    )),
)
def test_unique_owner(labels: list[int], mode: str) -> None:
    """Check both formats against an independent count of member claims."""
    paths = [f"apps/pkg{i}" for i in labels]
    names = [f"pkg{i}" for i in labels]
    patterns = {
        "wildcard": ["apps/*"],
        "overlap": ["apps/*", paths[0]],
        "repeat": [*paths, paths[0]],
        "missing": paths[1:],
    }.get(mode, paths)
    if mode == "duplicate":
        names[-1] = names[0]
    members: dict[str, dict[str, object]] = {
        path: {"name": name} for path, name in zip(paths, names, strict=True)
    }
    if mode == "nested":
        members[paths[0]]["workspaces"] = []
    _assert_ownership(members, patterns, _expected(members, patterns))


def _expected(members: dict[str, dict[str, object]], patterns: list[str]) -> Inventory:
    """Count ownership claims independently of the lock readers.

    Returns
    -------
    Inventory
        The rejection or the admitted workspace's empty diagnostic.
    """
    claims = {patterns.count(path) + patterns.count("apps/*") for path in members}
    names = {row["name"] for row in members.values()}
    flat = all("workspaces" not in row for row in members.values())
    valid = claims == {1} and len(names) == len(members) and flat
    return Inventory(errors=("empty" if valid else "ownership",))


def _assert_ownership(
    members: dict[str, dict[str, object]], patterns: list[str], expected: Inventory
) -> None:
    """Compare equivalent npm and pnpm workspace declarations."""
    files = {path: encode(member) for path, member in members.items()}
    pnpm = encode({
        "lockfileVersion": "9.0",
        "importers": {key: {} for key in [".", *members]},
    })
    workspace = encode({"packages": patterns})
    pnpm_result = admit_pnpm({".": b"{}", **files}, pnpm, workspace)
    assert pnpm_result == expected, "pnpm ownership disagreed with the claim counts"
    root = {"workspaces": patterns}
    links = {
        f"node_modules/{row['name']}": {"link": True, "resolved": path}
        for path, row in members.items()
    }
    npm = _npm({"": root, **members, **links})
    npm_result = admit_npm({".": encode(root), **files}, npm)
    assert npm_result == expected, "npm ownership disagreed with the claim counts"


@given(major=st.integers(1, 100), minor=st.integers(0, 100))
def test_simple_ranges(major: int, minor: int) -> None:
    """Verify exact, caret and tilde admission at their upper boundaries."""
    start = f"{major}.{minor}.0"
    for prefix, end in (
        ("", f"{major}.{minor}.1"),
        ("~", f"{major}.{minor + 1}.0"),
        ("^", f"{major + 1}.0.0"),
    ):
        satisfies(start, prefix + start)
        with pytest.raises(InventoryError, match=r"^conflict$"):
            satisfies(end, prefix + start)


@pytest.mark.parametrize("empty_side", ["manifest", "lock"])
def test_empty_root_workspaces(empty_side: str) -> None:
    """An omitted empty list must not invent or lose workspace claims."""
    empty = {"workspaces": []}
    manifest = empty if empty_side == "manifest" else {}
    row = empty if empty_side == "lock" else {}
    result = admit_npm({".": encode(manifest)}, _npm({"": row}))
    assert result == Inventory(errors=("empty",)), "empty root metadata disagreed"


@pytest.mark.parametrize(
    "parent", ["apps", "apps/my-node_modules", "custom_node_modules"]
)
@pytest.mark.parametrize("omit_name", [False, True])
def test_workspace_folder_name(parent: str, *, omit_name: bool) -> None:
    """Bind the folder default without treating suffixes as installation markers."""
    owner = f"{parent}/web"
    root = {"workspaces": [f"{parent}/*"]}
    member = {"name": "web"}
    files = {".": encode(root), owner: encode(member)}
    rows = {
        "": root,
        owner: {} if omit_name else member,
        "node_modules/web": {"link": True, "resolved": owner},
    }
    assert admit_npm(files, _npm(rows)) == Inventory(errors=("empty",)), (
        "valid workspace rejected"
    )
    for invalid in ("other", None, ""):
        broken = {**rows, owner: {"name": invalid}}
        assert admit_npm(files, _npm(broken)) == Inventory(errors=("ownership",)), (
            "explicit workspace name mismatch ignored"
        )


def test_workspace_name_must_match_folder() -> None:
    """An omitted name cannot hide a renamed workspace or unnamed root."""
    root = {"workspaces": ["apps/*"]}
    files = {".": encode(root), "apps/web": b'{"name":"other"}'}
    rows = {
        "": root,
        "apps/web": {},
        "node_modules/other": {"link": True, "resolved": "apps/web"},
    }
    expected = Inventory(errors=("ownership",))
    assert admit_npm(files, _npm(rows)) == expected, "folder mismatch admitted"
    assert admit_npm({".": b'{"name":"app"}'}, _npm({"": {}})) == expected, (
        "missing root name inferred"
    )


def test_nested_suffix_installation() -> None:
    """Preserve a package name ending in the installation marker."""
    name = "my-node_modules"
    path = f"node_modules/{name}"
    child = f"{path}/node_modules/child"
    root = {"dependencies": {name: "*"}}
    lock = _npm({
        "": root,
        path: {"version": "1.0.0", "dependencies": {"child": "*"}},
        child: {"version": "1.0.0"},
    })
    result = admit_npm({".": encode(root)}, lock)
    assert {row.package.slot for row in result.rows} == {path, child}, (
        "nested slot misclassified"
    )


def test_indexed_wildcards() -> None:
    """Disjoint selectors must not scan the full owner set once per pattern."""

    class CountedOwners(set[str]):
        """Count whole-set iterations independently of machine speed."""

        scans = 0

        def __iter__(self) -> cabc.Iterator[str]:
            """Observe one traversal of the supplied owner set.

            Returns
            -------
            cabc.Iterator[str]
                The original owner iterator.
            """
            self.scans += 1
            return super().__iter__()

    manifests: dict[str, dict[str, object]] = {".": {}}
    patterns = []
    for index in range(64):
        manifests[f"group{index}/app"] = {"name": f"app{index}"}
        patterns.append(f"group{index}/*")
    owners = CountedOwners(manifests)
    check_workspace(manifests, patterns, owners)
    assert owners.scans <= 1, "wildcards repeatedly scanned all owners"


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


@pytest.mark.parametrize(
    "slot",
    [
        "/node_modules/app",
        "./node_modules/app",
        "node_modules/./app",
        "node_modules/../app",
        "node_modules/app/.",
        "node_modules/app/..",
        "apps//node_modules/app",
        "node_modules//app",
        "node_modules/app/",
        "node_modules/app/node_modules/",
        "undeclared/node_modules/app",
    ],
)
def test_noncanonical_slot(slot: str) -> None:
    """Raw segments must not collapse into an admitted installation."""
    result = admit_npm({".": b"{}"}, _npm({"": {}, slot: {"version": "1.0.0"}}))
    assert result == Inventory(errors=("ownership",)), "noncanonical slot admitted"


def test_top_level_owner() -> None:
    """A literal top-level owner must not be its own wildcard child."""
    members: dict[str, dict[str, object]] = {"app": {"name": "app"}}
    _assert_ownership(members, ["app"], Inventory(errors=("empty",)))
    _assert_ownership(members, ["app/*"], Inventory(errors=("ownership",)))
    _assert_ownership(members, ["./*"], Inventory(errors=("ownership",)))


def test_workspace_identity_without_serialization() -> None:
    """One named child and an unnamed root exhaust the declared selector."""
    root = Owner(".", None)
    member = Owner(directory("apps/web"), "web")
    owners = {root.path, member.path}
    reconcile((root, member), ("apps/*",), owners)
    with pytest.raises(InventoryError, match=r"^ownership$"):
        reconcile((Owner(".", "web"), member), ("apps/*",), owners)
    with pytest.raises(InventoryError, match=r"^ownership$"):
        reconcile((root, member), ("apps/*", "apps/web"), owners)


def test_source_evidence_without_serialization() -> None:
    """Keep unknown evidence separate from an invalid registry address."""
    assert source(None) is None, "A missing address must remain unknown"
    with pytest.raises(InventoryError, match=r"^unsupported-feature$"):
        source("https://example.invalid/../web")


def test_implicit_root() -> None:
    """A root-only workspace needs no selector and rejects a literal dot."""
    _assert_ownership({}, [], Inventory(errors=("empty",)))
    _assert_ownership({}, ["."], Inventory(errors=("ownership",)))
