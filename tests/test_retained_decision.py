"""Verify retained decisions independently of storage and caller validation.

Rehash modified objects so integrity checks alone cannot hide broken
associations. Compare replay with direct explanation at exact UTC instants.
"""

import dataclasses as dc
import datetime as dt
import json
import os
import stat
import types
import typing as typ
from unittest import mock

import pytest
from hypothesis import given
from hypothesis import strategies as st
from test_explain import DIGEST, POINTER, REPORT, record
from test_report_store import Memory, provenance

from jobsworth import report_files
from jobsworth.explanation import explain_record
from jobsworth.explanation_json import canonical, digest, occurrence_id
from jobsworth.report_files import ReportFiles
from jobsworth.report_store import (
    RECEIPT_LIMIT,
    RECORD_LIMIT,
    ObjectKind,
    ReportStore,
    RetentionError,
    retain,
)
from jobsworth.retained_decision import publish_record, replay_record

if typ.TYPE_CHECKING:
    from pathlib import Path

_OCCURRENCE = occurrence_id(DIGEST, POINTER)
_SIDECAR = canonical({
    **json.loads(record()),
    "evaluated_at": provenance().evaluated_at.isoformat(),
})
_KINDS: tuple[ObjectKind, ...] = (
    "report",
    "receipt",
    "record",
    "sidecar",
    "coverage",
    "diagnostics",
)


def _publish(
    store: ReportStore,
    *,
    sidecar: bytes = _SIDECAR,
    coverage: bytes = b"partial",
    diagnostics: bytes = b"",
) -> str:
    """Publish a complete fixture, preserving even opaque diagnostic bytes.

    Returns
    -------
    str
        Trusted index digest for later replay.
    """
    receipt = retain(store, REPORT, provenance())
    return publish_record(
        store,
        _OCCURRENCE,
        receipt,
        sidecar=sidecar,
        coverage=coverage,
        diagnostics=diagnostics,
    )


@given(raw=st.binary(max_size=128))
def test_independent_supporting_bytes(raw: bytes) -> None:
    """Only the index identity changes when supporting facts change."""
    store = Memory()
    keys = [
        _publish(store, coverage=raw, diagnostics=raw),
        _publish(store, coverage=raw + b"x", diagnostics=raw),
        _publish(store, coverage=raw, diagnostics=raw + b"x"),
        publish_record(
            store,
            _OCCURRENCE,
            retain(store, REPORT, dc.replace(provenance(), policy="other-policy")),
            sidecar=_SIDECAR,
            coverage=raw,
            diagnostics=raw,
        ),
        _publish(store, coverage=raw, diagnostics=raw, sidecar=_SIDECAR + b" "),
    ]
    assert len(set(keys)) == len(keys), "Lost an independent binding"
    expected = explain_record(_OCCURRENCE, _SIDECAR, REPORT)
    for key in keys:
        assert replay_record(store, _OCCURRENCE, key) == expected, "Replay changed"
    assert store.get("coverage", digest(raw)) == raw, "Coverage bytes changed"
    assert store.get("diagnostics", digest(raw)) == raw, "Diagnostics changed"


@pytest.mark.parametrize("kind", _KINDS)
def test_corrupt_storage(kind: ObjectKind) -> None:
    """Do not rely on storage itself authenticating any returned bytes."""
    store = Memory()
    key = _publish(store)
    slot = next(slot for slot in store.objects if slot[0] == kind)
    store.objects[slot] += b" "
    with pytest.raises(RetentionError):
        replay_record(store, _OCCURRENCE, key)


def _rehash(store: Memory, index: bytes) -> str:
    """Install a new index without passing through the trusted publisher.

    Returns
    -------
    str
        A matching digest, even for an inconsistent record.
    """
    key = digest(index)
    store.put("record", key, index)
    return key


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("evaluated_at", "2026-01-01T00:00:00.000008Z"),
        ("evaluated_at", "2026-01-01T00:00:00.0000071Z"),
        ("pointer", "/a~1b/~0/1"),
        ("occurrence", occurrence_id(DIGEST, "/a~1b/~0/1")),
        ("report_digest", digest(REPORT + b" ")),
    ],
)
def test_rehashed_inconsistency(field: str, value: str) -> None:
    """Reject inconsistent coordinates even when both digests are correct."""
    store = Memory()
    key = _publish(store)
    altered = canonical({**json.loads(_SIDECAR), field: value})
    with pytest.raises(RetentionError):
        _publish(store, sidecar=altered)
    forged = _replace_sidecar(store, key, altered)
    with pytest.raises(RetentionError):
        replay_record(store, _OCCURRENCE, forged)


def _replace_sidecar(store: Memory, key: str, altered: bytes) -> str:
    """Bypass publication to exercise replay admission independently.

    Returns
    -------
    str
        New key with all content digests intact.
    """
    index = json.loads(store.get("record", key))
    index["sidecar"] = digest(altered)
    store.put("sidecar", digest(altered), altered)
    return _rehash(store, canonical(index))


def test_same_report_wrong_occurrence() -> None:
    """A valid different location cannot select this record."""
    store = Memory()
    key = _publish(store)
    other = occurrence_id(DIGEST, "/a~1b/~0/1")
    with pytest.raises(RetentionError):
        replay_record(store, other, key)


@pytest.mark.parametrize(
    "change",
    [
        "extra",
        "missing",
        "duplicate",
        "boolean",
        "version",
        "padding",
        "invalid",
        "size",
    ],
)
def test_closed_index(change: str) -> None:
    """A correct index digest cannot authorize an unknown encoding."""
    store = Memory()
    key = _publish(store)
    raw = store.get("record", key)
    data = json.loads(raw)
    variants = {
        "extra": canonical({**data, "path": "../data"}),
        "missing": canonical({k: v for k, v in data.items() if k != "coverage"}),
        "duplicate": b'{"schema_version":1,' + raw[1:],
        "boolean": canonical({**data, "schema_version": True}),
        "version": canonical({**data, "schema_version": 2}),
        "padding": raw + b" ",
        "invalid": b"[]",
        "size": raw.ljust(RECORD_LIMIT + 1),
    }
    altered = _rehash(store, variants[change])
    with pytest.raises(RetentionError):
        replay_record(store, _OCCURRENCE, altered)


@pytest.mark.parametrize("kind", ["coverage", "diagnostics", "sidecar"])
def test_member_limits(kind: ObjectKind) -> None:
    """Exercise exact byte limits in both directions without adapter checks."""
    store = Memory()
    payloads = {
        "coverage": b"c" * RECEIPT_LIMIT,
        "diagnostics": b"d" * RECEIPT_LIMIT,
        "sidecar": _SIDECAR.ljust(RECEIPT_LIMIT),
    }
    receipt = retain(store, REPORT, provenance())
    key = publish_record(store, _OCCURRENCE, receipt, **payloads)
    expected = explain_record(_OCCURRENCE, _SIDECAR, REPORT)
    assert replay_record(store, _OCCURRENCE, key) == expected, "Exact limit rejected"
    payloads[kind] += b" "
    with pytest.raises(RetentionError):
        publish_record(store, _OCCURRENCE, receipt, **payloads)
    data = json.loads(store.get("record", key))
    data[kind] = digest(payloads[kind])
    store.put(kind, data[kind], payloads[kind])
    forged = _rehash(store, canonical(data))
    with pytest.raises(RetentionError):
        replay_record(store, _OCCURRENCE, forged)


@pytest.fixture
def private_store(tmp_path: Path) -> ReportFiles:
    """Create isolated stable source and storage directories.

    Returns
    -------
    ReportFiles
        A real private store with no previous captures.
    """
    source = tmp_path / "source"
    source.mkdir()
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    return ReportFiles(root, source)


@pytest.mark.parametrize("kind", _KINDS)
def test_missing_member(
    private_store: ReportFiles, tmp_path: Path, kind: ObjectKind
) -> None:
    """Equal supporting bytes must still occupy separate namespaces."""
    key = _publish(private_store, coverage=b"", diagnostics=b"")
    (member,) = (tmp_path / "private").glob(f"{kind}-*")
    member.unlink()
    with pytest.raises(RetentionError, match=r"^missing$"):
        replay_record(private_store, _OCCURRENCE, key)


@pytest.mark.parametrize("linked", [False, True])
def test_interrupted_publication(
    private_store: ReportFiles,
    tmp_path: Path,
    *,
    linked: bool,
) -> None:
    """Index publication must wait for every supporting directory sync."""
    root = tmp_path / "private"
    sync = os.fsync

    def interrupt(fd: int) -> None:
        """Fail once the expected directory entries exist.

        Raises
        ------
        OSError
            At the final supporting sync or the subsequent index sync.
        """
        if (
            stat.S_ISDIR(os.fstat(fd).st_mode)
            and len(list(root.iterdir())) == 5 + linked
        ):
            raise OSError("sync")
        sync(fd)

    with (
        mock.patch.object(
            report_files,
            "os",
            types.SimpleNamespace(**{**vars(os), "fsync": interrupt}),
        ),
        pytest.raises(OSError, match="sync"),
    ):
        _publish(private_store)
    objects = {path: path.stat().st_ino for path in root.iterdir()}
    assert bool(list(root.glob("record-*"))) is linked, "Premature publication"
    key = _publish(private_store)
    assert replay_record(private_store, _OCCURRENCE, key) == explain_record(
        _OCCURRENCE, _SIDECAR, REPORT
    ), "Retry failed"
    for path, inode in objects.items():
        assert path.stat().st_ino == inode, "Retry replaced an object"


def _timestamp(instant: dt.datetime, digits: int) -> str:
    """Format a generated instant at its exact fractional precision.

    Returns
    -------
    str
        For example, midnight with three digits ends in 00.000Z.
    """
    wall = instant.replace(tzinfo=None).isoformat(timespec="microseconds")
    return wall[: 19 + (digits + 1 if digits else 0)] + "Z"


@given(
    stamp=st.datetimes(timezones=st.just(dt.UTC)),
    digits=st.integers(0, 6),
    offset=st.integers(1, 1439).flatmap(lambda n: st.sampled_from((n, -n))),
)
def test_exact_time_binding(stamp: dt.datetime, digits: int, offset: int) -> None:
    """Change the final displayed unit while keeping all digests consistent."""
    store = Memory()
    step = 10 ** (6 - digits)
    instant = stamp.replace(microsecond=stamp.microsecond // step * step)
    receipt = retain(store, REPORT, dc.replace(provenance(), evaluated_at=instant))
    data = json.loads(_SIDECAR)
    sidecar = canonical({**data, "evaluated_at": _timestamp(instant, digits)})
    key = publish_record(
        store,
        _OCCURRENCE,
        receipt,
        sidecar=sidecar,
        coverage=b"partial",
        diagnostics=b"",
    )
    assert replay_record(store, _OCCURRENCE, key) == explain_record(
        _OCCURRENCE, sidecar, REPORT
    ), "Exact time rejected"
    changed = instant + dt.timedelta(
        microseconds=step if instant.second < 59 else -step
    )
    zone = dt.timezone(dt.timedelta(minutes=offset))
    for value in (
        _timestamp(changed, digits),
        instant.replace(tzinfo=zone).isoformat(),
    ):
        forged = _replace_sidecar(
            store, key, canonical({**data, "evaluated_at": value})
        )
        with pytest.raises(RetentionError):
            replay_record(store, _OCCURRENCE, forged)
