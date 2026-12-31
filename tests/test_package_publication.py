"""Prove the evaluator-to-record boundary with inert package observations."""

import dataclasses
import datetime as dt
import json
import typing as typ

import hypothesis as hyp
import pytest
import pytest_bdd as bdd
from hypothesis import strategies as st
from pytest_bdd import given as given_step

from jobsworth.cli import run
from jobsworth.explanation import encode_decision, explain_record
from jobsworth.explanation_json import EvidenceError, digest, occurrence_id
from jobsworth.package_publication import PublishedPackage, publish_package
from jobsworth.report_files import ReportFiles
from jobsworth.report_store import RetentionError, retain
from jobsworth.retained_decision import replay_record
from tests.test_package_evaluation import CENTRAL, FACTS, GRANT, NOW, POLICY
from tests.test_report_store import Memory, provenance

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path

    from jobsworth.package_evaluation import PackageOccurrence
    from jobsworth.report_store import ObjectKind, ReportStore

_RAW = b'{"records":[{"name":"widget"},{"name":"widget"}]}'
_OBS = dataclasses.replace(FACTS, report_digest=digest(_RAW), pointer="/records/0")
_EXPIRY = dt.datetime.fromisoformat(GRANT.expires_at)
_POLICY = dataclasses.replace(
    POLICY, central=(CENTRAL, dataclasses.replace(CENTRAL, namespace="extra"))
)


def _publish(
    store: ReportStore,
    observation: PackageOccurrence = _OBS,
    instant: dt.datetime = NOW,
    *,
    supporting: tuple[bytes, bytes] = (b"partial", b""),
) -> PublishedPackage:
    """Capture a receipt and publish against the same instant.

    Returns
    -------
    PublishedPackage
        The evaluator result and both private keys.
    """
    coverage, diagnostics = supporting
    receipt = retain(
        store, _RAW, dataclasses.replace(provenance(), evaluated_at=instant)
    )
    return publish_package(
        store,
        observation,
        _POLICY,
        evaluated_at=instant,
        receipt=receipt,
        coverage=coverage,
        diagnostics=diagnostics,
    )


@bdd.scenario(
    "features/package_publication.feature",
    "An accepted decision survives a later expiry",
)
def test_history() -> None:
    """Replaying the earlier record must not use the later decision."""


@given_step("a retained package decision before expiry", target_fixture="history")
def history_store() -> tuple[Memory, PublishedPackage]:
    """Create the initial decision.

    Returns
    -------
    tuple[Memory, PublishedPackage]
        Private storage and the original publication.
    """
    store = Memory()
    return store, _publish(store)


@bdd.when("the same occurrence is evaluated at exact expiry", target_fixture="expired")
def publish_expired(history: tuple[Memory, PublishedPackage]) -> PublishedPackage:
    """Publish at the first ineligible instant.

    Returns
    -------
    PublishedPackage
        The expired assessment, including both rejections.
    """
    return _publish(history[0], instant=_EXPIRY)


@bdd.then("both records replay independently under one occurrence identifier")
def compare_history(
    history: tuple[Memory, PublishedPackage], expired: PublishedPackage
) -> None:
    """Check both projections after the second write."""
    store, original = history
    assert (
        original.occurrence_id
        == expired.occurrence_id
        == occurrence_id(digest(_RAW), "/records/0")
    ), "Unstable occurrence"
    assert original.record_digest != expired.record_digest, "Expiry overwrote history"
    for item, accepted in ((original, True), (expired, False)):
        sidecar = encode_decision(item.decision)
        assert store.get("sidecar", digest(sidecar)) == sidecar, "Wrong projection"
        output = replay_record(store, item.occurrence_id, item.record_digest)
        assert output == explain_record(item.occurrence_id, sidecar, _RAW), (
            "Replay drift"
        )
        fields = json.loads(output)
        assert fields["accepted"] is accepted, "Wrong expiry"
        assert fields["complete"], "Incomplete occurrence"
        assert len(fields["grants"]) == 2, "Overlapping grants collapsed"
        assert all(entry.is_match is accepted for entry in item.decision.assessments), (
            "Wrong grant state"
        )


def test_missing_source(
    tmp_path: Path, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    """Read an incomplete historical assessment through the registered CLI."""
    source = tmp_path / "source"
    root = tmp_path / "private"
    source.mkdir()
    root.mkdir(mode=0o700)
    store = ReportFiles(root, source)
    item = _publish(store, dataclasses.replace(_OBS, source=None))
    status = run([
        "explain",
        item.occurrence_id,
        "--record",
        item.record_digest,
        "--store",
        str(root),
        "--source-root",
        str(source),
    ])
    output = capsysbinary.readouterr()
    expected = explain_record(item.occurrence_id, encode_decision(item.decision), _RAW)
    assert (status, output.err, output.out.rstrip()) == (0, b"", expected.rstrip()), (
        "CLI replay drift"
    )
    fields = json.loads(output.out)
    assert not fields["accepted"], "Accepted without source"
    assert not fields["complete"], "Missing source escaped"
    assert fields["evidence_gaps"], "Missing source not explained"


@pytest.mark.parametrize(
    ("observation", "failure"),
    [
        (dataclasses.replace(_OBS, report_digest=None), EvidenceError),
        (dataclasses.replace(_OBS, pointer=None), EvidenceError),
        (dataclasses.replace(_OBS, report_digest=digest(b"other")), RetentionError),
        (dataclasses.replace(_OBS, pointer="/records/2"), RetentionError),
    ],
)
def test_bad_location(observation: PackageOccurrence, failure: type[Exception]) -> None:
    """No decision bytes can be published for an unbound location."""
    store = Memory()
    with pytest.raises(failure):
        _publish(store, observation)
    assert not any(kind in {"sidecar", "record"} for kind, _ in store.objects), (
        "Premature publication"
    )


def test_other_location() -> None:
    """Two equal objects in one report still have different identifiers."""
    store = Memory()
    first = _publish(store)
    second = _publish(store, dataclasses.replace(_OBS, pointer="/records/1"))
    assert first.occurrence_id != second.occurrence_id, "Pointer collision"


@pytest.mark.parametrize(
    ("overrides", "failure"),
    [
        ({"evaluated_at": NOW.replace(tzinfo=None)}, ValueError),
        ({"evaluated_at": NOW + dt.timedelta(microseconds=1)}, RetentionError),
        ({"sidecar": b"{}"}, TypeError),
    ],
)
def test_invalid_publication(
    overrides: dict[str, object], failure: type[Exception]
) -> None:
    """Reject ambiguous clocks, time drift and sidecar injection before writes."""
    store = Memory()
    receipt = retain(store, _RAW, dataclasses.replace(provenance(), evaluated_at=NOW))
    before = store.objects.copy()
    inputs = {
        "evaluated_at": NOW,
        "receipt": receipt,
        "coverage": b"",
        "diagnostics": b"",
    }
    invoke = typ.cast("cabc.Callable[..., object]", publish_package)
    with pytest.raises(failure):
        invoke(store, _OBS, POLICY, **(inputs | overrides))
    assert store.objects == before, "Invalid inputs caused writes"


@hyp.given(st.binary(min_size=1, max_size=32))
def test_opaque_members(payload: bytes) -> None:
    """Vary either supporting object independently of the projection."""
    store = Memory()
    baseline = _publish(store, supporting=(b"", b""))
    changed = _publish(store, supporting=(payload, b""))
    diagnostic = _publish(store, supporting=(b"", payload))
    records = (baseline, changed, diagnostic)
    assert len({item.record_digest for item in records}) == 3, "Supporting member lost"
    assert (
        len({
            replay_record(store, item.occurrence_id, item.record_digest)
            for item in records
        })
        == 1
    ), "Opaque data changed output"


def test_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Recover interrupted publication without mutating existing records."""
    store = Memory()
    put = store.put

    def interrupt(kind: ObjectKind, key: str, data: bytes) -> None:
        """Interrupt the last write.

        Raises
        ------
        OSError
            When storing the index.
        """
        if kind == "record":
            raise OSError("interrupted")
        put(kind, key, data)

    with monkeypatch.context() as patch:
        patch.setattr(store, "put", interrupt)
        with pytest.raises(OSError, match="interrupted"):
            _publish(store)
    assert _publish(store) == _publish(Memory()), "Unstable retry"


def test_offset() -> None:
    """An equivalent offset must use the exact same receipt."""
    store = Memory()
    receipt = retain(store, _RAW, dataclasses.replace(provenance(), evaluated_at=NOW))
    offset = NOW.astimezone(dt.timezone(dt.timedelta(hours=3)))
    published = publish_package(
        store,
        _OBS,
        _POLICY,
        evaluated_at=offset,
        receipt=receipt,
        coverage=b"partial",
        diagnostics=b"",
    )
    assert published == _publish(store), "Offset changed publication"
