"""Check the binding boundary independently of Cargo or any external tool."""

import dataclasses as dc
import hashlib
import json

import pytest
from hypothesis import given as generated
from hypothesis import strategies as st
from pytest_bdd import given, scenarios, then, when

from jobsworth.ancestry import Decision, Verdict, all_paths_through_any
from jobsworth.cargo_graph import (
    Capture,
    CargoGraph,
    CargoPackage,
    CargoSelection,
    bind_metadata,
)

scenarios("features/cargo_binding.feature")

_ROOT = "path+file:///work#app@1.0.0"
_PUBLIC = "registry+https://public.example/index"
_PRIVATE = "registry+https://private.example/index"
_LEAVES = frozenset(f"{source}#lib@1.0.0" for source in (_PUBLIC, _PRIVATE))
_PACKAGES = (
    CargoPackage(_ROOT, "app", "1.0.0", None, "/work/Cargo.toml", frozenset({"extra"})),
    *(
        CargoPackage(
            f"{source}#lib@1.0.0",
            "lib",
            "1.0.0",
            source,
            f"/cache/{index}/lib/Cargo.toml",
            frozenset(),
        )
        for index, source in enumerate((_PUBLIC, _PRIVATE))
    ),
)
_SELECTION = CargoSelection(
    "/work",
    frozenset({_ROOT}),
    "x86_64-unknown-linux-gnu",
    frozenset({"extra"}),
    "a" * 64,
    frozenset(_PACKAGES),
)


def _document() -> dict[str, object]:
    """Build fresh independent package and resolution records.

    Returns
    -------
    dict
        The workspace document before encoding.
    """
    return {
        "version": 1,
        "workspace_root": "/work",
        "workspace_members": [_ROOT],
        "packages": [
            {
                "id": item.identifier,
                "name": item.name,
                "version": item.version,
                "source": item.source,
                "manifest_path": item.manifest_path,
            }
            for item in _PACKAGES
        ],
        "resolve": {
            "nodes": [
                {
                    "id": _ROOT,
                    "features": ["extra"],
                    "dependencies": sorted(_LEAVES),
                    "deps": [
                        {
                            "pkg": leaf,
                            "name": f"dep_{index}",
                            "dep_kinds": [{"kind": None, "target": None}],
                        }
                        for index, leaf in enumerate(sorted(_LEAVES))
                    ],
                },
                *(
                    {"id": leaf, "features": [], "dependencies": [], "deps": []}
                    for leaf in sorted(_LEAVES)
                ),
            ],
        },
    }


def _receipt(raw: bytes, selection: CargoSelection = _SELECTION) -> Capture:
    """Refresh the receipt even for malformed bytes to exercise validation.

    Returns
    -------
    Capture
        A receipt for the supplied bytes and selection.
    """
    return Capture(selection, hashlib.sha256(raw).hexdigest())


@given(
    "a captured workspace with two sources for the same release",
    target_fixture="metadata",
)
def workspace_bytes() -> bytes:
    """Encode the complete workspace with explicit leaves.

    Returns
    -------
    bytes
        The encoded format 1 document.
    """
    return json.dumps(_document()).encode()


@when("binding the selected workspace", target_fixture="graph")
def selected_graph(metadata: bytes) -> CargoGraph | None:
    """Use matching context and receipt.

    Returns
    -------
    CargoGraph or None
        The graph if the metadata passes structural checks.
    """
    return bind_metadata(metadata, _SELECTION, _receipt(metadata))


@when("binding for a different platform", target_fixture="graph")
def other_platform(metadata: bytes) -> CargoGraph | None:
    """Keep the original receipt for the new request.

    Returns
    -------
    CargoGraph or None
        The binding result for the incompatible request.
    """
    other = dc.replace(_SELECTION, platform="aarch64-apple-darwin")
    return bind_metadata(metadata, other, _receipt(metadata))


@then("each source has a distinct leaf in the graph")
def check_graph(graph: CargoGraph | None) -> None:
    """Both equal releases remain independently addressable."""
    assert graph is not None, "Complete graph rejected"
    assert graph.roots == frozenset({_ROOT}), "Selected roots changed"
    assert graph.edges == {_ROOT: _LEAVES, **dict.fromkeys(_LEAVES, frozenset())}, (
        "Source identities or leaves lost"
    )


@then("ancestry evidence is unknown")
def check_unknown(graph: CargoGraph | None) -> None:
    """No partial graph may escape."""
    assert graph is None, "Incompatible platform accepted"


@generated(
    packages=st.permutations((0, 1, 2)),
    nodes=st.permutations((0, 1, 2)),
)
def test_independent_record_order(packages: list[int], nodes: list[int]) -> None:
    """Permuting the two tables independently preserves adjacency."""
    doc = json.loads(workspace_bytes())
    doc["packages"] = [doc["packages"][i] for i in packages]
    doc["resolve"]["nodes"] = [doc["resolve"]["nodes"][i] for i in nodes]
    check_graph(selected_graph(json.dumps(doc).encode()))


_INVALID_SELECTIONS = (
    dc.replace(_SELECTION, roots=frozenset()),
    dc.replace(_SELECTION, roots=_LEAVES),
    dc.replace(_SELECTION, lock_digest="unknown"),
    dc.replace(_SELECTION, platform=""),
    dc.replace(_SELECTION, workspace_root="/different"),
    dc.replace(_SELECTION, kinds="runtime"),
    dc.replace(_SELECTION, packages=frozenset(_PACKAGES[:-1])),
)


@pytest.mark.parametrize(
    ("selection", "receipt_selection"),
    [
        (dc.replace(_SELECTION, features=frozenset()), _SELECTION),
        (dc.replace(_SELECTION, lock_digest="b" * 64), _SELECTION),
        *((item, _SELECTION) for item in _INVALID_SELECTIONS),
        *((item, item) for item in _INVALID_SELECTIONS),
    ],
)
def test_incompatible_context(
    selection: CargoSelection, receipt_selection: CargoSelection
) -> None:
    """Reject mismatched selections and matching but incomplete contexts."""
    raw = workspace_bytes()
    receipt = _receipt(raw, receipt_selection)
    assert bind_metadata(raw, selection, receipt) is None, "Invalid context admitted"


def test_missing_capture() -> None:
    """Without a receipt the complete bytes cannot establish their context."""
    assert bind_metadata(workspace_bytes(), _SELECTION, None) is None, (
        "Missing receipt accepted"
    )


def test_changed_bytes() -> None:
    """Even semantically equivalent bytes require a fresh digest."""
    raw = workspace_bytes()
    assert bind_metadata(raw + b" ", _SELECTION, _receipt(raw)) is None, (
        "Changed bytes accepted"
    )


@pytest.mark.parametrize(
    "raw",
    [b"", b"\xff", b"[]", b"null", b"{}", b"{", b'{"a":1,"a":2}', b"NaN"],
)
def test_bad_document(raw: bytes) -> None:
    """Malformed or incomplete documents have no graph."""
    assert selected_graph(raw) is None, "Malformed document accepted"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("version", True),
        ("version", 2),
        ("workspace_members", []),
        ("workspace_members", [_ROOT, _ROOT]),
        ("workspace_members", [_ROOT, "absent"]),
        ("resolve", None),
        ("resolve", {"nodes": []}),
        ("packages", {}),
        ("packages", []),
    ],
)
def test_top_level(field: str, value: object) -> None:
    """Incomplete workspace descriptions cannot establish roots or resolution."""
    assert selected_graph(json.dumps(_document() | {field: value}).encode()) is None, (
        "Invalid workspace accepted"
    )


def _records(table: str) -> tuple[dict[str, object], list[dict[str, object]]]:
    """Expose one mutable record table inside a fresh document.

    Returns
    -------
    tuple
        The document and its selected record list.
    """
    doc = json.loads(workspace_bytes())
    records = doc["packages"] if table == "packages" else doc["resolve"]["nodes"]
    return doc, records


@pytest.mark.parametrize(
    ("table", "field", "value"),
    [
        ("packages", "name", "different"),
        ("packages", "version", "1.0.1"),
        ("packages", "source", _PRIVATE),
        ("packages", "manifest_path", "/else/Cargo.toml"),
        ("packages", "id", ""),
        ("nodes", "id", "other"),
        ("nodes", "features", ["unknown"]),
        ("nodes", "features", ["extra", "extra"]),
        ("nodes", "features", None),
        ("nodes", "dependencies", []),
        ("nodes", "deps", []),
        ("nodes", "deps", [{}]),
        ("nodes", "deps", [None]),
    ],
)
def test_bad_record(table: str, field: str, value: object) -> None:
    """A single contradictory record invalidates the entire graph."""
    doc, records = _records(table)
    records[0][field] = value
    assert selected_graph(json.dumps(doc).encode()) is None, (
        "Contradictory record admitted"
    )


@pytest.mark.parametrize("table", ["nodes", "packages"])
@pytest.mark.parametrize("duplicate", [True, False])
def test_record_count(table: str, *, duplicate: bool) -> None:
    """Missing leaves and repeated identities cannot be collapsed into sets."""
    doc, records = _records(table)
    if duplicate:
        records.append(records[-1])
    else:
        records.pop()
    assert selected_graph(json.dumps(doc).encode()) is None, (
        "Incorrect record count accepted"
    )


@pytest.mark.parametrize(
    ("table", "field"),
    [("packages", "source"), ("nodes", "features"), ("nodes", "dependencies")],
)
def test_missing_evidence(table: str, field: str) -> None:
    """An absent field differs from explicit null or an empty list."""
    doc, records = _records(table)
    del records[0][field]
    assert selected_graph(json.dumps(doc).encode()) is None, "Missing field accepted"


def test_dangling_edge() -> None:
    """Both edge representations can agree while the destination is missing."""
    doc = json.loads(workspace_bytes())
    leaf = doc["resolve"]["nodes"][-1]
    leaf.update(
        dependencies=["missing"],
        deps=[
            {
                "pkg": "missing",
                "name": "missing",
                "dep_kinds": [{"kind": None, "target": None}],
            }
        ],
    )
    assert selected_graph(json.dumps(doc).encode()) is None, "Dangling edge admitted"


@pytest.mark.parametrize("prefix", [b'{"version":1,', b'{"extra":NaN,'])
def test_invalid_json_member(prefix: bytes) -> None:
    """Reject repeated keys and non-standard numbers in a complete graph."""
    raw = workspace_bytes().replace(b"{", prefix, 1)
    assert selected_graph(raw) is None, "Invalid JSON member accepted"


def test_bound_ancestry() -> None:
    """Bind the two sources and reject an incompatible platform."""
    raw = workspace_bytes()
    graph = selected_graph(raw)
    target = f"{_PUBLIC}#lib@1.0.0"
    twin = f"{_PRIVATE}#lib@1.0.0"
    approved = frozenset({_ROOT})
    assert all_paths_through_any(graph, target, frozenset({twin})) == Decision(
        Verdict.DISPROVEN, (_ROOT, target)
    ), "An unrelated source cannot cut the selected source's route"
    assert all_paths_through_any(graph, target, approved) == Decision(Verdict.PROVEN), (
        "The sole root cuts every route"
    )
    assert all_paths_through_any(other_platform(raw), target, approved) == Decision(
        Verdict.UNKNOWN
    ), "The same approval cannot repair incompatible selection"
