"""Independent receipt and byte-preservation controls for private reports."""

import dataclasses as dc
import datetime as dt
import hashlib
import json

import hypothesis as hyp
import pytest
from hypothesis import strategies as st

from jobsworth.explanation_json import digest
from jobsworth.report_store import (
    RECEIPT_LIMIT,
    REPORT_LIMIT,
    ObjectKind,
    Provenance,
    RetentionError,
    recover,
    retain,
)


def provenance() -> Provenance:
    """Supply synthetic immutable capture metadata for replay tests.

    Returns
    -------
    Provenance
    """
    return Provenance(
        scanner="fixture",
        version="1",
        document="schema-1",
        feed="snapshot-1",
        source=digest(b"source"),
        inputs=(("Cargo.lock", digest(b"lock")), ("Cargo.toml", digest(b"manifest"))),
        policy="local-1",
        evaluated_at=dt.datetime(2026, 1, 1, microsecond=7, tzinfo=dt.UTC),
    )


class Memory:
    """Unverified storage isolates application checks from filesystem checks."""

    def __init__(self) -> None:
        """Start with no private objects."""
        self.objects: dict[tuple[ObjectKind, str], bytes] = {}

    def put(self, kind: ObjectKind, key: str, data: bytes) -> None:
        """Keep the original publication order."""
        self.objects[kind, key] = data

    def get(self, kind: ObjectKind, key: str) -> bytes:
        """Return even deliberately corrupted objects.

        Returns
        -------
        bytes
        """
        return self.objects[kind, key]


@hyp.given(raw=st.binary(), reverse=st.booleans())
def test_opaque_round_trip(raw: bytes, *, reverse: bool) -> None:
    """Uninterpreted bytes and canonical receipts survive replay."""
    store = Memory()
    facts = provenance()
    inputs = facts.inputs[::-1] if reverse else facts.inputs
    key = retain(store, raw, dc.replace(facts, inputs=inputs))
    assert list(store.objects) == [("report", digest(raw)), ("receipt", key)], (
        "Publish report before receipt"
    )
    receipt = store.objects["receipt", key]
    assert key == f"sha256:{hashlib.sha256(receipt).hexdigest()}", (
        "Bind the complete receipt"
    )
    expected = f"sha256:{hashlib.sha256(raw).hexdigest()}"
    assert json.loads(receipt)["report_digest"] == expected, "Bind raw bytes"
    assert recover(store, key) == (raw, facts), "Preserve exact bytes and provenance"
    assert retain(store, raw, facts) == key, "Input order must not affect identity"


def test_each_fact_changes_identity() -> None:
    """Different provenance for identical bytes must remain separately retrievable."""
    facts = provenance()
    captures = [
        facts,
        dc.replace(facts, scanner="other"),
        dc.replace(facts, version="2"),
        dc.replace(facts, document="schema-2"),
        dc.replace(facts, feed="snapshot-2"),
        dc.replace(facts, source=digest(b"different")),
        dc.replace(facts, inputs=facts.inputs[:1]),
        dc.replace(facts, inputs=(("new", digest(b"lock")), facts.inputs[1])),
        dc.replace(facts, inputs=(("Cargo.lock", digest(b"x")), facts.inputs[1])),
        dc.replace(facts, policy="local-2"),
        dc.replace(facts, evaluated_at=facts.evaluated_at.replace(microsecond=8)),
    ]
    store = Memory()
    keys = [retain(store, b"", item) for item in captures]
    assert len(set(keys)) == len(captures), "No provenance may be lost"
    assert [recover(store, key)[1] for key in keys] == captures, "Preserve old facts"


def test_invalid_provenance() -> None:
    """Missing and ambiguous facts are never silently normalized."""
    facts = provenance()
    for inputs in ((), facts.inputs * 2, (("a", "invalid"),), (("", digest(b"")),)):
        with pytest.raises(RetentionError):
            dc.replace(facts, inputs=inputs)
    for value in ("", " ", " padded", "\ud800"):
        with pytest.raises(RetentionError):
            dc.replace(facts, policy=value)
    with pytest.raises(RetentionError):
        dc.replace(facts, evaluated_at=facts.evaluated_at.replace(tzinfo=None))
    with pytest.raises(RetentionError):
        recover(Memory(), "../report")


def test_report_and_receipt_namespaces() -> None:
    """A raw report can have exactly the bytes of a different valid receipt."""
    first = Memory()
    key = retain(first, b"example", provenance())
    second = Memory()
    retain(second, first.objects["receipt", key], provenance())
    assert ("report", key) in second.objects, "Retain the opaque bytes"
    with pytest.raises(KeyError):
        recover(second, key)


@pytest.mark.parametrize("kind", ["report", "receipt"])
def test_corrupt_storage(kind: ObjectKind) -> None:
    """Even a valid object for another digest cannot stand in for the original."""
    store = Memory()
    key = retain(store, b"first", provenance())
    other = retain(store, b"other", provenance())
    source, target = (
        (other, key) if kind == "receipt" else (digest(b"other"), digest(b"first"))
    )
    store.objects[kind, target] = store.objects[kind, source]
    with pytest.raises(RetentionError):
        recover(store, key)


@pytest.mark.parametrize("raw", [b"null", b"{}", b"{", b'{"a":1,"a":2}', b"\xff"])
def test_malformed_receipt(raw: bytes) -> None:
    """A matching digest alone cannot validate a malformed receipt."""
    store = Memory()
    key = digest(raw)
    store.put("receipt", key, raw)
    with pytest.raises(RetentionError):
        recover(store, key)


def test_closed_receipt() -> None:
    """Reject extra fields, noncanonical data and malformed input pairs."""
    store = Memory()
    key = retain(store, b"source", provenance())
    raw = store.get("receipt", key)
    for invalid in (
        raw + b" ",
        raw.replace(b'"schema_version":1', b'"schema_version":true'),
        raw.replace(b'"inputs":{', b'"inputs":{"bad":null,'),
        raw.replace(b'"scanner":', b'"extra":1,"scanner":'),
    ):
        altered = digest(invalid)
        store.put("receipt", altered, invalid)
        with pytest.raises(RetentionError):
            recover(store, altered)


def test_report_limit() -> None:
    """Accept the exact byte limit and reject overflow before publication."""
    store = Memory()
    raw = bytes(REPORT_LIMIT)
    key = retain(store, raw, provenance())
    assert recover(store, key)[0] == raw, "The maximum is inclusive"
    empty = Memory()
    with pytest.raises(RetentionError):
        retain(empty, raw + b"x", provenance())
    assert not empty.objects, "Reject overflow before any write"


def test_receipt_limit() -> None:
    """Bound the encoded representation, including JSON escaping."""
    store = Memory()
    facts = dc.replace(provenance(), feed="a")
    key = retain(store, b"raw", facts)
    padding = RECEIPT_LIMIT - len(store.get("receipt", key))
    exact = dc.replace(facts, feed="a" * (padding + 1))
    key = retain(store, b"raw", exact)
    assert len(store.get("receipt", key)) == RECEIPT_LIMIT, "Exact encoded limit"
    assert recover(store, key)[1] == exact, "Round trip at the limit"
    empty = Memory()
    with pytest.raises(RetentionError):
        retain(empty, b"raw", dc.replace(exact, feed=exact.feed + "a"))
    assert not empty.objects, "No orphan report on metadata overflow"


def test_unbounded_reader() -> None:
    """A matching digest cannot exempt either stored object from size checks."""
    store = Memory()
    oversized = bytes(RECEIPT_LIMIT + 1)
    store.put("receipt", digest(oversized), oversized)
    with pytest.raises(RetentionError):
        recover(store, digest(oversized))
    key = retain(store, b"", provenance())
    raw = bytes(REPORT_LIMIT + 1)
    forged = store.get("receipt", key).replace(
        digest(b"").encode(), digest(raw).encode()
    )
    store.put("receipt", digest(forged), forged)
    store.put("report", digest(raw), raw)
    with pytest.raises(RetentionError):
        recover(store, digest(forged))
