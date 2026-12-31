"""Exercise the cargo_lock adapter with supplied cargo_graph captures.

Test source collisions, selection mismatches and byte digests. The scenario
in tests/features/cargo_lock.feature verifies that a selected Git peer
retains its opaque identifier alongside a same-version registry peer.
"""

import dataclasses
import hashlib
import json

import hypothesis as hp
import hypothesis.strategies as st
import pytest
import pytest_bdd as bdd

from jobsworth.cargo_graph import Capture, CargoPackage, CargoSelection
from jobsworth.cargo_lock import (
    Binding,
    Evidence,
    Reference,
    State,
    bind_reference,
    inventory,
)

_A = "registry+https://example.org/a"
_B = "git+https://example.org/b#" + "1" * 40
_C = "registry+https://example.org/c"
_ROOT = CargoPackage("root", "root", "1.0.0", None, "/work/Cargo.toml", frozenset())
_FIRST = CargoPackage("one", "lib", "1.0.0", _A, "/a/Cargo.toml", frozenset())
_SECOND = dataclasses.replace(
    _FIRST, identifier="two", source=_B, manifest_path="/b/Cargo.toml"
)
_SELECTED = frozenset((_ROOT, _FIRST, _SECOND))
_LOCAL = '[[package]]\nname="root"\nversion="1.0.0"\n'


def _row(source: str) -> str:
    """Encode a remote package for a lock fixture.

    Returns
    -------
    str
        The TOML fixture text.
    """
    return f'[[package]]\nname="lib"\nversion="1.0.0"\nsource="{source}"\n'


_LOCK = ("version=4\n" + _LOCAL + _row(_A) + _row(_B) + _row(_C)).encode()


def _capture(
    packages: frozenset[CargoPackage] = _SELECTED, lock: bytes = _LOCK
) -> tuple[bytes, Capture]:
    """Build matching metadata and receipt for the supplied set.

    Returns
    -------
    tuple
        Encoded bytes and receipt.
    """
    children = sorted(item.identifier for item in packages if item != _ROOT)
    rows = []
    nodes = []
    for item in sorted(packages, key=lambda p: p.identifier):
        row = dataclasses.asdict(item)
        row["id"] = row.pop("identifier")
        row.pop("features")
        rows.append(row)
        edges = children if item == _ROOT else []
        nodes.append({
            "id": item.identifier,
            "features": [],
            "dependencies": edges,
            "deps": [
                {
                    "pkg": child,
                    "name": f"dep_{i}",
                    "dep_kinds": [{"kind": None, "target": None}],
                }
                for i, child in enumerate(edges)
            ],
        })
    raw = json.dumps({
        "version": 1,
        "workspace_root": "/work",
        "workspace_members": ["root"],
        "packages": rows,
        "resolve": {"nodes": nodes},
    }).encode()
    selection = CargoSelection(
        "/work",
        frozenset({"root"}),
        "linux",
        frozenset(),
        hashlib.sha256(lock).hexdigest(),
        packages,
    )
    return raw, Capture(selection, hashlib.sha256(raw).hexdigest())


def _bind(
    ref: Reference, packages: frozenset[CargoPackage] = _SELECTED, lock: bytes = _LOCK
) -> Binding:
    """Bind against a consistent test capture.

    Returns
    -------
    Binding
        The observed outcome.
    """
    raw, receipt = _capture(packages, lock)
    return bind_reference(ref, receipt.selection, Evidence(lock, raw, receipt))


@bdd.scenario("features/cargo_lock.feature", "Two selected sources share a version")
def test_source_peers() -> None:
    """Source peers never share a binding."""


@bdd.given("a captured Cargo graph with two source peers", target_fixture="capture")
def peer_capture() -> tuple[bytes, Capture]:
    """Supply the two-peer receipt.

    Returns
    -------
    tuple
        A valid workspace capture.
    """
    return _capture()


@bdd.when("the second source is requested", target_fixture="result")
def request_peer(capture: tuple[bytes, Capture]) -> Binding:
    """Select the Git peer.

    Returns
    -------
    Binding
        The selected source.
    """
    raw, receipt = capture
    return bind_reference(
        Reference("lib", "1.0.0", _B), receipt.selection, Evidence(_LOCK, raw, receipt)
    )


@bdd.then("only the second package identifier is selected")
def check_peer(result: Binding) -> None:
    """Verify the exact opaque identifier."""
    assert result == Binding(State.SELECTED, "two"), "Wrong source peer"


def test_lock_digest() -> None:
    """Even a whitespace-only mutation changes the receipt."""
    raw, receipt = _capture()
    result = bind_reference(
        Reference("lib", "1.0.0", _A),
        receipt.selection,
        Evidence(_LOCK + b" ", raw, receipt),
    )
    assert result.state is State.UNKNOWN, "Changed lock was trusted"


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        (Reference("lib", "1.0.0", _A), Binding(State.SELECTED, "one")),
        (Reference("lib", "1.0.0", _C), Binding(State.LOCK_ONLY)),
        (Reference("lib", "1.0.0"), Binding(State.UNKNOWN)),
        (Reference("lib", "1.0.0", _A, "/a/Cargo.toml"), Binding(State.UNKNOWN)),
        (Reference("lib", "1.1.0", _A), Binding(State.UNKNOWN)),
        (Reference("root", "1.0.0"), Binding(State.UNKNOWN)),
        (
            Reference("root", "1.0.0", None, "/work/Cargo.toml"),
            Binding(State.SELECTED, "root"),
        ),
        (Reference("root", "1.0.0", None, "/else/Cargo.toml"), Binding(State.UNKNOWN)),
    ],
)
def test_states(ref: Reference, expected: Binding) -> None:
    """An omitted source does not identify a package."""
    assert _bind(ref) == expected, "Incorrect binding state"


@pytest.mark.parametrize(
    "extra",
    [
        dataclasses.replace(
            _ROOT, identifier="other", manifest_path="/work/sub/Cargo.toml"
        ),
        dataclasses.replace(_ROOT, identifier="other", name="absent"),
        dataclasses.replace(
            _FIRST, identifier="other", manifest_path="/other/Cargo.toml"
        ),
    ],
)
def test_inconsistent_selection(extra: CargoPackage) -> None:
    """Even unrelated selected rows must bind uniquely."""
    assert (
        _bind(Reference("lib", "1.0.0", _A), _SELECTED | {extra}).state is State.UNKNOWN
    ), "Selection mismatch"


@pytest.mark.parametrize(
    "path",
    [
        "/else/Cargo.toml",
        "/work/../else/Cargo.toml",
        "/work/sub/lib.toml",
        "/work//Cargo.toml",
        "/work/./Cargo.toml",
    ],
)
@pytest.mark.parametrize("is_isolated", [False, True])
def test_outside_workspace(
    path: str, *, is_isolated: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A local manifest outside the attested root is unresolved."""
    if is_isolated:
        # Metadata validation independently rejects traversal and spelling.
        # Isolate the adapter guard against a permissive predecessor.
        monkeypatch.setattr(
            "jobsworth.cargo_lock.bind_metadata", lambda *_args: object()
        )
    bad = dataclasses.replace(_FIRST, source=None, manifest_path=path)
    lock = _LOCK + b'[[package]]\nname="lib"\nversion="1.0.0"\n'
    result = _bind(
        Reference("lib", "1.0.0", None, bad.manifest_path),
        frozenset((_ROOT, bad)),
        lock,
    )
    assert result.state is State.UNKNOWN, "External path accepted"


@pytest.mark.parametrize(
    "raw",
    [
        _LOCK.replace(_row(_A).encode(), _row(_A).encode() + b"extra=1\n"),
        b"version=4\npackage=[1]\n",
        _LOCK + b'[[patch.unused]]\nname="peer"\nversion="1.0.0"\nextra=1\n',
        b"",
        b'version=4\n[[package]]\nname="9bad"\nversion="1.0.0"\n',
        b"\xff",
        b"version=3",
        b"version=4\npackage=1",
        _LOCK.replace(b'"root"', b"1"),
        _LOCK.replace(b"version=4", b"version=3"),
        b"version=4\npackage=[]",
        b"version=4\npackage=[1]",
        _LOCK.replace(b"version=4", b"version=4.0"),
        _LOCK + _LOCAL.encode(),
        _LOCK + _row("unsupported").encode(),
        _LOCK.replace(b"1.0.0", b"bad"),
        _LOCK.replace(b"root", b""),
        _LOCK + b"alien=true",
        _LOCK.replace(b"#111", b"#xyz"),
        b" " * (8 * 1024 * 1024 + 1),
    ],
    ids=lambda raw: str(len(raw)),
)
def test_rejection(raw: bytes) -> None:
    """Reject the entire projection when any row is unusable."""
    assert inventory(raw) is None, "Malformed lock accepted"
    result = _bind(Reference("lib", "1.0.0", _A), lock=raw)
    assert result == Binding(State.UNKNOWN), "Malformed lock bound"


@hp.given(st.permutations((_LOCAL, _row(_A), _row(_B), _row(_C))))
def test_permutations(rows: list[str]) -> None:
    """Reordering changes byte provenance but never identity."""
    raw = ("version=4\n" + "".join(rows)).encode()
    projection = inventory(raw)
    assert projection is not None, "Valid inventory rejected"
    assert projection.digest == hashlib.sha256(raw).hexdigest(), "Wrong byte digest"
    assert projection.rows == frozenset((
        Reference("root", "1.0.0"),
        *(Reference("lib", "1.0.0", s) for s in (_A, _B, _C)),
    )), "Identity drift"


def test_context() -> None:
    """Changes to the trusted selection and refreshed metadata both fail."""
    raw, receipt = _capture()
    selection = receipt.selection
    ref = Reference("lib", "1.0.0", _A)
    for changed in (
        dataclasses.replace(selection, roots=frozenset({"other"})),
        dataclasses.replace(selection, platform="windows"),
        dataclasses.replace(selection, features=frozenset({"extra"})),
        dataclasses.replace(selection, kinds="normal"),
    ):
        assert (
            bind_reference(ref, changed, Evidence(_LOCK, raw, receipt)).state
            is State.UNKNOWN
        ), "Changed context"
    forged = raw.replace(b'"lib"', b'"bad"')
    refreshed = dataclasses.replace(receipt, digest=hashlib.sha256(forged).hexdigest())
    assert (
        bind_reference(ref, selection, Evidence(_LOCK, forged, refreshed)).state
        is State.UNKNOWN
    ), "Metadata drift"
    assert (
        bind_reference(ref, selection, Evidence(_LOCK, raw, None)).state
        is State.UNKNOWN
    ), "Absent receipt"


@pytest.mark.parametrize("limit", ["_MAX_LOCK", "_MAX_METADATA", "_MAX_ROWS"])
def test_limits(monkeypatch: pytest.MonkeyPatch, limit: str) -> None:
    """Replay each bound at its inclusive endpoint and one byte or row below."""
    raw, receipt = _capture()
    endpoint = {"_MAX_LOCK": len(_LOCK), "_MAX_METADATA": len(raw), "_MAX_ROWS": 4}[
        limit
    ]
    ref = Reference("lib", "1.0.0", _A)
    evidence = Evidence(_LOCK, raw, receipt)
    monkeypatch.setattr(f"jobsworth.cargo_lock.{limit}", endpoint)
    assert bind_reference(ref, receipt.selection, evidence).state is State.SELECTED, (
        "Endpoint excluded"
    )
    monkeypatch.setattr(f"jobsworth.cargo_lock.{limit}", endpoint - 1)
    assert bind_reference(ref, receipt.selection, evidence).state is State.UNKNOWN, (
        "Oversize accepted"
    )


def test_unselected_peer() -> None:
    """Removing a peer from the capture leaves an exact lock-only source."""
    check_peer(request_peer(peer_capture()))
    reduced = _capture(_SELECTED - {_SECOND})
    assert request_peer(reduced) == Binding(State.LOCK_ONLY), "Unselected source bound"


def test_shared_manifest() -> None:
    """Different lock keys cannot share one local manifest."""
    alias = dataclasses.replace(_ROOT, name="alias", identifier="alias")
    raw = _LOCK + _LOCAL.replace("root", "alias").encode()
    result = _bind(Reference("lib", "1.0.0", _A), _SELECTED | {alias}, raw)
    assert result.state is State.UNKNOWN, "Local manifest alias admitted"


def test_unused_patch(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unused patch has a separate identity and never joins selection."""
    patch = (
        _row(_C)
        .replace("[[package]]", "[[patch.unused]]")
        .replace("1.0.0", "1.0.0-rc.1+build.01")
    )
    optional = b'dependencies=[]\nchecksum="' + b"a" * 64 + b'"\n'
    raw = _LOCK + optional + patch.encode()
    result = inventory(raw)
    ref = Reference("lib", "1.0.0-rc.1+build.01", _C)
    assert result is not None, "Valid unused patch rejected"
    assert result.unused_patches == frozenset({ref}), "Missing patch evidence"
    assert ref not in result.rows, "Unused patch became active"
    assert _bind(ref, lock=raw).state is State.UNKNOWN, "Unused patch selected"
    active = Reference("lib", "1.0.0", _A)
    assert inventory(raw + b"[patch.extra]\n") is None, "Patch extension admitted"
    assert inventory(raw + patch.encode()) is None, "Duplicate unused patch admitted"
    for limit, state in ((5, State.SELECTED), (4, State.UNKNOWN)):
        monkeypatch.setattr("jobsworth.cargo_lock._MAX_ROWS", limit)
        assert (inventory(raw) is None) == (limit == 4), "Combined limit ignored"
        assert _bind(active, lock=raw).state is state, "Combined bound drift"


@pytest.mark.parametrize(
    "suffix",
    [
        "[patch]\nother=[]",
        _row(_A).replace("[[package]]", "[[patch.unused]]"),
        '[[patch.unused]]\nname="bad"',
    ],
)
def test_bad_patch(suffix: str) -> None:
    """Reject malformed or contradictory patch evidence atomically."""
    assert inventory(_LOCK + suffix.encode()) is None, "Unsupported patch table"


@pytest.mark.parametrize("switch", ["all_features", "no_default_features"])
def test_feature_switch(switch: str) -> None:
    """Matching switch settings bind even when both projections have identical bytes."""
    raw, receipt = _capture()
    selection = receipt.selection
    enabled = dataclasses.replace(selection, **{switch: True})
    changed = dataclasses.replace(receipt, selection=enabled)
    ref = Reference("lib", "1.0.0", _A)
    for expected, capture in ((selection, receipt), (enabled, changed)):
        evidence = Evidence(_LOCK, raw, capture)
        other = enabled if expected is selection else selection
        assert bind_reference(ref, expected, evidence).state is State.SELECTED, (
            "Matching flag"
        )
        assert bind_reference(ref, other, evidence).state is State.UNKNOWN, "Flag drift"
