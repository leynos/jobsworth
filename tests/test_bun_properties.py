"""Check Bun inventory invariants through the public byte adapter.

Generate nested scoped slots and noncanonical JSON formatting. The independent
oracle indexes a list of ancestors without parsing a Bun path.

Generate inputs for bun_profile.inventory to complement the fixed
examples in test_bun_profile and the reconciliation cases.

"""

import base64
import hashlib
import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth.bun_profile import inventory

_DIGEST = "sha512-" + base64.b64encode(bytes(64)).decode()
_KEYS = ("name", "dependencies", "devDependencies")


@given(
    root_order=st.permutations(_KEYS),
    manifest_order=st.permutations(_KEYS),
    package_order=st.permutations(("a", "b", "c")),
    extra=st.text(alphabet=',]} "\\[{"', max_size=32),
)
def test_permuted_documents(
    root_order: list[str],
    manifest_order: list[str],
    package_order: list[str],
    extra: str,
) -> None:
    """Changing map order and trailing commas must preserve quoted content."""
    root = {"name": "demo", "dependencies": {"a": "*"}, "devDependencies": {"b": "*"}}
    url = 'https://example.org/quote",]}' + extra
    packages = {key: [f"{key}@1.0.0", url, {}, _DIGEST] for key in package_order}
    lock = {
        "lockfileVersion": 1,
        "configVersion": 1,
        "workspaces": {"": {key: root[key] for key in root_order}},
        "packages": packages,
    }
    manifest = json.dumps({key: root[key] for key in manifest_order}).encode()
    ordered = json.dumps(lock, sort_keys=True).encode()
    expected = inventory("bun.lock", ordered, json.dumps(root).encode())
    assert tuple(s.path for s in expected.slots) == ("a", "b", "c"), "slots lost"
    assert all(s.package_url == url for s in expected.slots), "URL changed"
    trailing = (json.dumps(lock)[:-1] + ",}").encode()
    assert inventory("bun.lock", trailing, manifest) == expected, "unstable inventory"


def _nested(levels: list[bool], target: str) -> tuple[str, dict[str, list[object]]]:
    """Build scoped parents and the deepest available target.

    Returns
    -------
    tuple[str, dict[str, list[object]]]
        Expected resolved path and package tuples.
    """
    names = [f"@group/p{i}" for i in range(len(levels))]
    packages: dict[str, list[object]] = {target: [f"{target}@1.0.0", "", {}, _DIGEST]}
    nearest = target
    for i, name in enumerate(names):
        child = names[i + 1] if i + 1 < len(names) else target
        path = "/".join(names[: i + 1])
        edges = {"dependencies": {child: "*"}}
        packages[path] = [f"{name}@1.0.0", "", edges, _DIGEST]
        if levels[i]:
            nearest = f"{path}/{target}"
            packages[nearest] = packages[target]
    return nearest, packages


@given(
    levels=st.lists(st.booleans(), min_size=1, max_size=6),
    invalid=st.sampled_from(("/", " ", "/@/", "//")),
)
def test_scoped_ancestor(levels: list[bool], invalid: str) -> None:
    """Only the deepest available child is reached, even with scoped parents."""
    target = "@group/child"
    nearest, packages = _nested(levels, target)
    root = {"name": "demo", "dependencies": {"@group/p0": "*"}}
    lock = {
        "lockfileVersion": 1,
        "configVersion": 1,
        "workspaces": {"": root},
        "packages": packages,
    }
    manifest = json.dumps(root).encode()
    result = inventory("bun.lock", json.dumps(lock).encode(), manifest)
    assert [s.path for s in result.slots if s.name == target and s.runtime] == [
        nearest
    ], "wrong ancestor"
    packages[invalid + target] = packages[target]
    rejected = inventory("bun.lock", json.dumps(lock).encode(), manifest)
    assert rejected.gaps == ("slot",), "invalid slot admitted"
    assert not rejected.slots, "partial output"


@pytest.mark.parametrize("version", ["1.0.0", "2.0.0"])
def test_patch_slot_identity(version: str) -> None:
    """Bind the entire patch only to the uniquely selected name and version."""
    root = {"name": "demo", "dependencies": dict.fromkeys(("a", "b", "c"), "*")}
    options = {"patchedDependencies": {"a@1.0.0": "fix.patch"}}
    lock = {
        "lockfileVersion": 1,
        "configVersion": 1,
        "workspaces": {"": root},
        "packages": {
            "a": [f"a@{version}", "", {}, _DIGEST],
            "b": ["b@1.0.0", "", {}, _DIGEST],
            "c": ["c@1.0.0", "", {}, _DIGEST],
        },
        **options,
    }
    result = inventory(
        "bun.lock",
        json.dumps(lock).encode(),
        json.dumps(root | options).encode(),
        {"fix.patch": b"one"},
    )
    matches = version == "1.0.0"
    assert ("patch" in result.gaps) is not matches, "wrong patch coverage"
    expected = hashlib.sha256(b"one").hexdigest() if matches else None
    assert {s.path: s.patch_digest for s in result.slots} == {
        "a": expected,
        "b": None,
        "c": None,
    }, "patch identity leaked or changed"
