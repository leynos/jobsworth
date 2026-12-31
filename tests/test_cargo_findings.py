"""Check that findings gain a source only when the lock decides it."""

import dataclasses as dc
import typing as typ

import hypothesis as hyp
import pytest
from fixtures.cargo_workspace import PRIVATE, SELECTION, receipt, workspace_bytes
from hypothesis import strategies as st

from jobsworth.cargo_binding import Reference, State
from jobsworth.cargo_capture import CargoCapture
from jobsworth.cargo_findings import _only_row, bind_findings
from jobsworth.cargo_lock import inventory
from jobsworth.trivy_report import Finding

if typ.TYPE_CHECKING:
    import collections.abc as cabc

PUBLIC = "registry+https://public.example/index"
_LOCK = f"""version = 4

[[package]]
name = "app"
version = "1.0.0"

[[package]]
name = "lib"
version = "1.0.0"
source = "{PRIVATE}"

[[package]]
name = "lib"
version = "1.0.0"
source = "{PUBLIC}"

[[package]]
name = "spare"
version = "2.0.0"
source = "{PUBLIC}"
"""


def _finding(name: str, version: str = "1.0.0") -> Finding:
    """Report one advisory for a package without its source.

    Returns
    -------
    Finding
        A finding at a pointer that depends on its package.
    """
    return Finding(f"/{name}", "CVE-1", name, version)


def _capture(lock: bytes) -> CargoCapture:
    """Issue a receipt for the shared workspace under a chosen lock.

    Returns
    -------
    CargoCapture
        Complete evidence for the fixture graph.
    """
    known = inventory(lock)
    assert known is not None, "the fixture lock is invalid"
    raw = workspace_bytes()
    selection = dc.replace(SELECTION, lock_digest=known.digest)
    return CargoCapture((), raw, receipt(raw, selection))


@pytest.mark.parametrize(
    ("name", "version", "source", "state"),
    [
        ("lib", "1.0.0", None, State.UNKNOWN),
        ("spare", "2.0.0", PUBLIC, State.LOCK_ONLY),
        ("app", "1.0.0", None, State.UNKNOWN),
        ("absent", "1.0.0", None, State.UNKNOWN),
        ("spare", "1.0.0", None, State.UNKNOWN),
    ],
)
def test_bound_source(
    name: str, version: str, source: str | None, state: State
) -> None:
    """Twins, local packages and absent packages have no usable source."""
    lock = _LOCK.encode()
    (bound,) = bind_findings((_finding(name, version),), lock, _capture(lock))
    assert (bound.source, bound.state) == (source, state), "wrong package source"


def test_order_and_count() -> None:
    """Every finding is returned in place, including repeated packages."""
    findings = tuple(_finding(name) for name in ("lib", "app", "lib", "absent"))
    lock = _LOCK.encode()
    bound = bind_findings(findings, lock, _capture(lock))
    assert tuple(item.finding for item in bound) == findings, "a finding was lost"


def _failed(_: CargoCapture) -> CargoCapture:
    """Lose the whole capture.

    Returns
    -------
    CargoCapture
        A failure without a document or receipt.
    """
    return CargoCapture(("cargo-failed",))


def _altered(capture: CargoCapture) -> CargoCapture:
    """Change the document after its receipt was issued.

    Returns
    -------
    CargoCapture
        A capture whose digest no longer matches.
    """
    return dc.replace(capture, metadata=(capture.metadata or b"") + b" ")


@pytest.mark.parametrize("change", [_failed, _altered])
def test_incomplete_capture(
    change: cabc.Callable[[CargoCapture], CargoCapture],
) -> None:
    """The lock alone does not establish a source."""
    lock = _LOCK.encode()
    capture = _capture(lock)
    findings = (_finding("spare", "2.0.0"),)
    (witness,) = bind_findings(findings, lock, capture)
    assert witness.source == PUBLIC, "the witness has no source"
    (bound,) = bind_findings(findings, lock, change(capture))
    assert (bound.source, bound.state) == (None, State.UNKNOWN), (
        "a source was inferred without a capture"
    )


_ROWS = st.frozensets(
    st.builds(
        Reference,
        st.sampled_from(["a", "b"]),
        st.sampled_from(["1.0.0", "2.0.0"]),
        st.sampled_from([None, PUBLIC, PRIVATE]),
    )
)


@hyp.given(rows=_ROWS, name=st.sampled_from("ab"))
def test_unique_row(rows: frozenset[Reference], name: str) -> None:
    """A row is chosen exactly when an independent count finds one."""
    labels = sorted(f"{row.name}@{row.version}" for row in rows)
    count = labels.count(f"{name}@1.0.0")
    hyp.event(f"candidates: {count}")
    row = _only_row(rows, _finding(name))
    assert (row is not None) == (count == 1), "ambiguity was not respected"
    assert row is None or (row in rows and row.name == name), "wrong row chosen"
