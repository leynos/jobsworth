"""Test bun_profile.inventory class membership, root admission and source gaps.

Compare the shared graph with an independent closure and a bounded snapshot.
"""

import base64
import json

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pytest_bdd import given as precondition
from pytest_bdd import scenario, then

from jobsworth.bun_profile import inventory

_HASH = "sha512-" + base64.b64encode(bytes(64)).decode()
_ROOT = {"name": "demo", "dependencies": {"a": "^1"}, "devDependencies": {"b": "1.0.0"}}


def _slot(name: str, children: str = "") -> list[object]:
    """Build a locked record, e.g. a referencing c.

    Returns
    -------
    list[object]
    """
    return [name + "@1.0.0", "", {"dependencies": dict.fromkeys(children, "*")}, _HASH]


def _lock() -> dict[str, object]:
    """Return one graph with runtime a and development b sharing c.

    Returns
    -------
    dict[str, object]
    """
    return {
        "lockfileVersion": 1,
        "configVersion": 1,
        "workspaces": {"": _ROOT},
        "packages": {"a": _slot("a", "c"), "b": _slot("b", "c"), "c": _slot("c")},
    }


@scenario("features/bun.feature", "A shared package")
def test_shared() -> None:
    """Check independent traversal of both classes."""


@precondition(
    "a runtime and a development dependency sharing c", target_fixture="graph"
)
def shared_input() -> bytes:
    """Encode the shared graph.

    Returns
    -------
    bytes
    """
    return json.dumps(_lock()).encode()


@then("both classes include c and only development includes b")
def check_classes(graph: bytes, snapshot: object) -> None:
    """Check missing source retains class evidence."""
    result = inventory("bun.lock", graph, json.dumps(_ROOT).encode())
    assert [(s.path, s.runtime, s.development) for s in result.slots] == [
        ("a", True, False),
        ("b", False, True),
        ("c", True, True),
    ], "wrong runtime or development class"
    assert result.gaps == ("unknown-registry",), "source gap lost"
    assert {
        "slots": {
            s.path: {
                "runtime": s.runtime,
                "development": s.development,
                "edges": s.edges,
            }
            for s in result.slots
        },
        "gaps": result.gaps,
        "missing_edges": result.missing_edges,
        "uncertain_peers": result.uncertain_peers,
    } == snapshot, "shared dependency evidence changed"


@pytest.mark.parametrize(
    ("key", "value", "reason"),
    [
        ("extra", 1, "generation"),
        ("workspaces", {"": _ROOT | {"extra": "*"}}, "ownership"),
        ("configVersion", True, "generation"),
        ("lockfileVersion", 2, "generation"),
        ("workspaces", {"": _ROOT, "sub": {}}, "ownership"),
        ("packages", {"a": []}, "tuple"),
        ("overrides", {"a": "1.0.0"}, "manifest"),
    ],
)
def test_bad_lock(key: str, value: object, reason: str) -> None:
    """Reject malformed input atomically."""
    _reject_document(_lock() | {key: value}, _ROOT, reason)


def _reject_document(lock: object, manifest: object, reason: str) -> None:
    """Require one exact rejection and no derived inventory or edge evidence."""
    result = inventory(
        "bun.lock", json.dumps(lock).encode(), json.dumps(manifest).encode()
    )
    assert result.gaps == (reason,), "wrong admission diagnostic"
    assert not result.slots, "partial inventory leaked"
    assert not result.missing_edges, "rejected document produced missing edges"
    assert not result.uncertain_peers, "rejected document produced uncertain peers"


def _closure(bits: list[bool]) -> list[list[bool]]:
    """Compute an independent reflexive closure of three-node graphs.

    Returns
    -------
    list[list[bool]]
    """
    reach = [[i == j or bits[3 * i + j] for j in range(3)] for i in range(3)]
    for k in range(3):
        for row in reach:
            if row[k]:
                row[:] = map(max, row, reach[k], strict=True)
    return reach


@given(st.lists(st.booleans(), min_size=9, max_size=9))
def test_closure(bits: list[bool]) -> None:
    """Compare graph walks with a Boolean transitive closure."""
    names = "abc"
    records = {
        n: _slot(n, "".join(c for j, c in enumerate(names) if bits[3 * i + j]))
        for i, n in enumerate(names)
    }
    graph = json.dumps(_lock() | {"packages": records}).encode()
    result = inventory("bun.lock", graph, json.dumps(_ROOT).encode())
    reach = _closure(bits)
    assert [s.runtime for s in result.slots] == reach[0], (
        "runtime disagrees with closure"
    )
    assert [s.development for s in result.slots] == reach[1], (
        "development disagrees with closure"
    )


def test_optional_peer() -> None:
    """Distinguish omitted optional peers from required edges."""
    first = _slot("a")
    first[2] = {"peerDependencies": {"c": "*"}, "optionalPeers": ["c"]}
    data = _lock() | {"packages": {"a": first, "b": _slot("b")}}
    manifest = json.dumps(_ROOT).encode()
    absent = inventory("bun.lock", json.dumps(data).encode(), manifest)
    expected = ("uncertain-peer", "unknown-registry")
    assert absent.gaps == expected, "lock-only optionality assumed"
    assert absent.uncertain_peers == (("a", "c"),), "owner lost"
    packages = {"a": first, "b": _slot("b"), "c": _slot("c")}
    present = json.dumps(_lock() | {"packages": packages}).encode()
    observed = inventory("bun.lock", present, manifest)
    assert observed.gaps == ("unknown-registry",), "present peer marked missing"
    assert observed.slots[2].runtime, "present peer not traversed"
    first[2] = {"peerDependencies": {"c": "*"}}
    assert (
        "missing-edge"
        in inventory(
            "bun.lock", json.dumps(data).encode(), json.dumps(_ROOT).encode()
        ).gaps
    ), "required omission lost"


def test_nested_slot() -> None:
    """Keep distinct same-name same-version nested slots."""
    records = {
        "a": _slot("a", "c"),
        "b": _slot("b", "c"),
        "a/c": _slot("c"),
        "c": _slot("c"),
    }
    data = _lock() | {"packages": records}
    result = inventory(
        "bun.lock", json.dumps(data).encode(), json.dumps(_ROOT).encode()
    )
    assert [s.path for s in result.slots if s.runtime] == ["a", "a/c"], (
        "runtime selected a sibling slot"
    )
    assert [s.path for s in result.slots if s.development] == ["b", "c"], (
        "development selected nested slot"
    )


def test_patch() -> None:
    """Require the patch and preserve its entire digest."""
    options = {"patchedDependencies": {"a@1.0.0": "fix.patch"}}
    raw = json.dumps(_lock() | options).encode()
    manifest = json.dumps(_ROOT | options).encode()
    assert "patch" in inventory("bun.lock", raw, manifest).gaps, (
        "missing patch accepted"
    )
    empty = inventory("bun.lock", raw, manifest, {"fix.patch": b""})
    assert empty.gaps == ("patch", "unknown-registry"), "empty patch was admitted"
    assert empty.slots[0].patch_digest is None, "empty patch received a digest"
    first = inventory("bun.lock", raw, manifest, {"fix.patch": b"one"})
    second = inventory("bun.lock", raw, manifest, {"fix.patch": b"two"})
    assert first.gaps == ("unknown-registry",), "opaque patch not bound"
    assert first.slots[0].patch_digest != second.slots[0].patch_digest, (
        "changed bytes retained identity"
    )


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        (b'{"a":1,"a":2}', "duplicate"),
        (b'{"x":[,]}', "json"),
        (b"{}", "generation"),
        (b"\xff", "json"),
        (b'{"a":1.1}', "number"),
        (b"[" * 50 + b"]" * 50, "limit"),
    ],
)
def test_decode(raw: bytes, reason: str) -> None:
    """Reject malformed or unsupported shapes without partial slots."""
    assert inventory("bun.lock", raw, b"{}").gaps == (reason,), (
        "wrong malformed-input diagnostic"
    )


def test_binary() -> None:
    """Reject binary lock names before parsing."""
    assert inventory("bun.lockb", b"{}", b"{}").gaps == ("unsupported-lock",), (
        "binary lock accepted"
    )


def test_realistic_text() -> None:
    """Keep bracket and comma inside quotation marks unchanged."""
    root = _ROOT | {"name": "a,]"}
    data = json.dumps(_lock() | {"workspaces": {"": root}})[:-1] + ",}"
    assert inventory("bun.lock", data.encode(), json.dumps(root).encode()).gaps == (
        "unknown-registry",
    ), "quoted punctuation changed"


def test_root_name() -> None:
    """Different root names leave declarations visible and incomplete."""
    result = inventory(
        "bun.lock",
        json.dumps(_lock()).encode(),
        json.dumps(_ROOT | {"name": "other"}).encode(),
    )
    assert len(result.slots) == 3, "root mismatch hid inventory"
    assert "root-name" in result.gaps, "root mismatch went unnoticed"


@pytest.mark.parametrize(
    ("overrides", "gaps"),
    [
        (
            {"a": "2.0.0", "x": "1.0.0"},
            ("override", "unknown-registry", "unused-override", "version-request"),
        ),
        ({"c": "^1.0.0"}, ("unknown-registry",)),
        ({"c": "^2.0.0"}, ("override", "unknown-registry")),
    ],
)
def test_override(overrides: dict[str, str], gaps: tuple[str, ...]) -> None:
    """Check direct pins and shared transitive ranges against observed slots."""
    options = {"overrides": overrides}
    result = inventory(
        "bun.lock",
        json.dumps(_lock() | options).encode(),
        json.dumps(_ROOT | options).encode(),
    )
    assert result.gaps == gaps, "override gaps incomplete"
    assert len(result.slots) == 3, "override discarded inventory"


def test_replay_order() -> None:
    """Preserve inventory after permuting document keys."""
    first = inventory("bun.lock", shared_input(), json.dumps(_ROOT).encode())
    second = inventory(
        "bun.lock",
        json.dumps(
            _lock()
            | {
                "packages": {
                    "c": _slot("c"),
                    "b": _slot("b", "c"),
                    "a": _slot("a", "c"),
                }
            }
        ).encode(),
        json.dumps(_ROOT, sort_keys=True).encode(),
    )
    assert first == second, "permutation affected inventory"
    assert len(first.slots) == 3, "permutation affected inventory"


@pytest.mark.parametrize("kind", ["dependencies", "devDependencies", None])
def test_single_class(kind: str | None) -> None:
    """Permit one declared class but reject an empty root."""
    root: dict[str, object] = {"name": "demo"}
    if kind:
        root[kind] = {"a": "1.0.0"}
    locked = _slot("a")
    locked[1] = "https://registry.npmjs.org"
    locked[2] = {"os": ["linux"], "cpu": ["arm64"]}
    data = _lock() | {"workspaces": {"": root}, "packages": {"a": locked}}
    result = inventory("bun.lock", json.dumps(data).encode(), json.dumps(root).encode())
    if not kind:
        assert result.gaps == ("empty",), "empty root admitted"
        assert not result.slots, "empty root admitted"
        return
    assert result.gaps == ("unknown-registry",), "single class rejected"
    assert len(result.slots) == 1, "single class rejected"
    assert result.slots[0].runtime == (kind == "dependencies"), "wrong runtime class"
    assert result.slots[0].development == (kind == "devDependencies"), "wrong dev class"


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        (2, {"optionalPeers": ["absent"]}, "metadata"),
        (0, "a@latest", "version"),
        (1, None, "registry"),
        (2, {"alien": 1}, "metadata"),
        (3, "sha512-no", "integrity"),
    ],
)
def test_invalid_record(field: int, value: object, reason: str) -> None:
    """Reject unsupported tuple fields atomically."""
    record = _slot("a")
    record[field] = value
    data = _lock() | {"packages": {"a": record}}
    _reject_document(data, _ROOT, reason)


def test_unreferenced_patch() -> None:
    """Reject undeclared supplied patch bytes atomically."""
    result = inventory(
        "bun.lock",
        shared_input(),
        json.dumps(_ROOT).encode(),
        {"other.patch": b"extra"},
    )
    assert result.gaps == ("patch",), "undeclared patch ignored"
    assert not result.slots, "partial patch inventory"


@pytest.mark.parametrize("name", ["", 17])
def test_invalid_root_name(name: object) -> None:
    """Matching declarations cannot make a malformed root identity valid."""
    root = _ROOT | {"name": name}
    lock = _lock() | {"workspaces": {"": root}}
    _reject_document(lock, root, "manifest")


def test_public_edge_states() -> None:
    """Preserve the public edge values independently of internal enums."""
    slot = _slot("a")
    slot[2] = {
        "dependencies": {"c": "*"},
        "optionalDependencies": {"d": "*"},
        "peerDependencies": {"e": "*"},
        "optionalPeers": ["e"],
    }
    data = _lock() | {"packages": {"a": slot}}
    result = inventory(
        "bun.lock", json.dumps(data).encode(), json.dumps(_ROOT).encode()
    )
    (observed,) = result.slots
    assert isinstance(observed.registry, str), "public registry must remain a string"
    assert not observed.registry, "unknown registry representation changed"
    assert observed.edges == (("c", False), ("d", True), ("e", None)), (
        "edge optionality was lost in the public view"
    )


@pytest.mark.parametrize("first", ["^1", "^2"])
def test_bun_manifest_duplicates(first: str) -> None:
    """Reject repeated dependency names before returning any sibling slots."""
    lock = _lock()
    lock["workspaces"] = {"": {**_ROOT, "dependencies": {"a": "^1", "c": "^1"}}}
    raw = json.dumps(lock).encode()
    manifest = (
        b'{"name":"demo","dependencies":{"a":"^1","c":"^1"},'
        b'"devDependencies":{"b":"1.0.0"}}'
    )
    control = inventory("bun.lock", raw, manifest)
    assert {slot.name for slot in control.slots if slot.runtime} == {"a", "c"}, (
        "valid runtime siblings missing"
    )
    duplicate = manifest.replace(b'"a":"^1"', f'"a":"{first}","a":"^1"'.encode())
    result = inventory("bun.lock", raw, duplicate)
    assert result.gaps == ("duplicate",), "duplicate manifest diagnostic lost"
    assert not result.slots, "partial Bun inventory escaped"
