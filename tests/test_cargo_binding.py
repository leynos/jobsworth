"""Check the binding boundary independently of Cargo or any external tool."""

import dataclasses as dc
import json

import pytest
from fixtures.cargo_workspace import (
    LEAVES,
    PACKAGES,
    PRIVATE,
    PUBLIC,
    ROOT,
    SELECTION,
    bind_workspace,
    document,
    receipt,
    workspace_bytes,
)
from hypothesis import given as generated
from hypothesis import strategies as st
from pytest_bdd import given, scenarios, then, when

from jobsworth.ancestry import Decision, Verdict, all_paths_through_any
from jobsworth.cargo_domain import CargoGraph, CargoSelection
from jobsworth.cargo_graph import bind_metadata, inspect_binding

scenarios("features/cargo_binding.feature")


def captured_workspace(cargo_metadata: bytes) -> bytes:
    """Encode the complete workspace with explicit leaves.

    Returns
    -------
    bytes
        The encoded format 1 document.
    """
    return cargo_metadata


given(
    "a captured workspace with two sources for the same release",
    target_fixture="metadata",
)(captured_workspace)


@when("binding the selected workspace", target_fixture="graph")
def bound_workspace(metadata: bytes) -> CargoGraph | None:
    """Use matching context and receipt.

    Returns
    -------
    CargoGraph or None
        The graph if the metadata passes structural checks.
    """
    return bind_workspace(metadata)


@when("binding for a different platform", target_fixture="graph")
def other_platform(metadata: bytes) -> CargoGraph | None:
    """Keep the original receipt for the new request.

    Returns
    -------
    CargoGraph or None
        The binding result for the incompatible request.
    """
    other = dc.replace(SELECTION, platform="aarch64-apple-darwin")
    return bind_metadata(metadata, other, receipt(metadata))


@then("each source has a distinct leaf in the graph")
def check_graph(graph: CargoGraph | None) -> None:
    """Both equal releases remain independently addressable."""
    assert graph is not None, "Complete graph rejected"
    assert graph.roots == frozenset({ROOT}), "Selected roots changed"
    assert graph.edges == {ROOT: LEAVES, **dict.fromkeys(LEAVES, frozenset())}, (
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
def test_independent_record_order(
    cargo_metadata: bytes, packages: list[int], nodes: list[int]
) -> None:
    """Permuting the two tables independently preserves adjacency."""
    doc = json.loads(cargo_metadata)
    doc["packages"] = [doc["packages"][i] for i in packages]
    doc["resolve"]["nodes"] = [doc["resolve"]["nodes"][i] for i in nodes]
    check_graph(bind_workspace(json.dumps(doc).encode()))


_INVALID_SELECTIONS = (
    dc.replace(SELECTION, roots=frozenset()),
    dc.replace(SELECTION, roots=LEAVES),
    dc.replace(SELECTION, lock_digest="unknown"),
    dc.replace(SELECTION, platform=""),
    dc.replace(SELECTION, workspace_root="/different"),
    dc.replace(SELECTION, kinds="runtime"),
    dc.replace(SELECTION, packages=frozenset(PACKAGES[:-1])),
)


@pytest.mark.parametrize(
    ("selection", "receipt_selection"),
    [
        (dc.replace(SELECTION, features=frozenset()), SELECTION),
        (dc.replace(SELECTION, lock_digest="b" * 64), SELECTION),
        *((item, SELECTION) for item in _INVALID_SELECTIONS),
        *((item, item) for item in _INVALID_SELECTIONS),
    ],
)
def test_incompatible_context(
    cargo_metadata: bytes, selection: CargoSelection, receipt_selection: CargoSelection
) -> None:
    """Reject mismatched selections and matching but incomplete contexts."""
    raw = cargo_metadata
    proof = receipt(raw, receipt_selection)
    assert bind_metadata(raw, selection, proof) is None, "Invalid context admitted"


def test_missing_capture(cargo_metadata: bytes) -> None:
    """Without a receipt the complete bytes cannot establish their context."""
    assert bind_metadata(cargo_metadata, SELECTION, None) is None, (
        "Missing receipt accepted"
    )


def test_changed_bytes(cargo_metadata: bytes) -> None:
    """Even semantically equivalent bytes require a fresh digest."""
    raw = cargo_metadata
    assert bind_metadata(raw + b" ", SELECTION, receipt(raw)) is None, (
        "Changed bytes accepted"
    )


@pytest.mark.parametrize(
    "raw",
    [b"", b"\xff", b"[]", b"null", b"{}", b"{", b'{"a":1,"a":2}', b"NaN"],
)
def test_bad_document(raw: bytes) -> None:
    """Malformed or incomplete documents have no graph."""
    assert bind_workspace(raw) is None, "Malformed document accepted"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("version", True),
        ("version", 2),
        ("workspace_members", []),
        ("workspace_members", [ROOT, ROOT]),
        ("workspace_members", [ROOT, "absent"]),
        ("resolve", None),
        ("resolve", {"nodes": []}),
        ("packages", {}),
        ("packages", []),
    ],
)
def test_top_level(field: str, value: object) -> None:
    """Incomplete workspace descriptions cannot establish roots or resolution."""
    assert bind_workspace(json.dumps(document() | {field: value}).encode()) is None, (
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
        ("packages", "source", PRIVATE),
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
    assert bind_workspace(json.dumps(doc).encode()) is None, (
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
    assert bind_workspace(json.dumps(doc).encode()) is None, (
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
    assert bind_workspace(json.dumps(doc).encode()) is None, "Missing field accepted"


def test_dangling_edge(cargo_metadata: bytes) -> None:
    """Both edge representations can agree while the destination is missing."""
    doc = json.loads(cargo_metadata)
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
    assert bind_workspace(json.dumps(doc).encode()) is None, "Dangling edge admitted"


@pytest.mark.parametrize("prefix", [b'{"version":1,', b'{"extra":NaN,'])
def test_invalid_json_member(cargo_metadata: bytes, prefix: bytes) -> None:
    """Reject repeated keys and non-standard numbers in a complete graph."""
    raw = cargo_metadata.replace(b"{", prefix, 1)
    assert bind_workspace(raw) is None, "Invalid JSON member accepted"


def test_bound_ancestry(cargo_metadata: bytes) -> None:
    """Bind the two sources and reject an incompatible platform."""
    graph = bind_workspace(cargo_metadata)
    target = f"{PUBLIC}#lib@1.0.0"
    twin = f"{PRIVATE}#lib@1.0.0"
    approved = frozenset({ROOT})
    surviving = all_paths_through_any(graph, target, frozenset({twin}))
    counterexample = Decision(Verdict.DISPROVEN, (ROOT, target))
    unrelated = "An unrelated source cannot cut the selected source's route"
    assert surviving == counterexample, unrelated

    cut = all_paths_through_any(graph, target, approved)
    assert cut == Decision(Verdict.PROVEN), "The sole root cuts every route"

    incompatible = all_paths_through_any(
        other_platform(cargo_metadata), target, approved
    )
    mismatch = "The same approval cannot repair incompatible selection"
    assert incompatible == Decision(Verdict.UNKNOWN), mismatch


def test_unowned_resolution() -> None:
    """An additional disconnected leaf still requires a package record."""
    doc, nodes = _records("nodes")
    nodes.append({
        "id": "ghost#x@1.0.0",
        "features": [],
        "dependencies": [],
        "deps": [],
    })
    raw = json.dumps(doc).encode()
    assert bind_workspace(raw) is None, "Unowned resolution accepted"


@pytest.mark.parametrize("feature", ["", " ", 7])
def test_bad_requested_feature(feature: object) -> None:
    """A matching receipt does not legitimize an invalid feature name."""
    selection = dc.replace(SELECTION)
    object.__setattr__(selection, "features", frozenset({feature}))
    raw = workspace_bytes()
    capture = receipt(raw, selection)
    assert bind_metadata(raw, selection, capture) is None, "Invalid feature accepted"


def test_binding_reasons() -> None:
    """Distinguish admission stages without exposing untrusted content."""
    raw = workspace_bytes()
    nested = b"[" * 100_000
    valid = receipt(raw)
    other = dc.replace(SELECTION, platform="other")
    invalid = dc.replace(SELECTION, roots=frozenset())
    cases = (
        (raw, SELECTION, None, "missing_capture"),
        (raw, other, valid, "selection_mismatch"),
        (raw + b" ", SELECTION, valid, "digest_mismatch"),
        (raw, invalid, receipt(raw, invalid), "invalid_context"),
        (b"{", SELECTION, receipt(b"{"), "malformed_json"),
        (nested, SELECTION, receipt(nested), "malformed_json"),
        (b"{}", SELECTION, receipt(b"{}"), "invalid_schema"),
    )
    for data, selection, proof, expected in cases:
        observed = inspect_binding(data, selection, proof)
        assert observed == expected, f"Expected {expected}, got {observed!r}"
        assert bind_metadata(data, selection, proof) is None, expected


def test_binding_failure_precedence() -> None:
    """An earlier failure must not be hidden by malformed report bytes."""
    malformed = b"{"
    valid = receipt(workspace_bytes())
    changed = dc.replace(SELECTION, platform="another-platform")
    missing = inspect_binding(malformed, changed, None)
    mismatch = inspect_binding(malformed, changed, valid)
    stale = inspect_binding(malformed, SELECTION, valid)
    assert missing == "missing_capture", "Missing capture must take precedence"
    assert mismatch == "selection_mismatch", "Selection must precede digest"
    assert stale == "digest_mismatch", "Stale bytes must precede parsing"
