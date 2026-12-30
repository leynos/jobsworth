"""Observe retained publication and recovery through the storage port.

Check index bytes against an independent grammar. Inject storage failures
on either side of each write to verify retry and publication order.
"""

import json
import re

import pytest
from hypothesis import given
from hypothesis import strategies as st
from test_explain import REPORT
from test_report_store import Memory
from test_retained_decision import _KINDS, _OCCURRENCE, _SIDECAR, _publish

from jobsworth.explanation import explain_record
from jobsworth.record_codec import decode_index
from jobsworth.report_store import ObjectKind, RetentionError
from jobsworth.retained_decision import replay_record


class _ObservedStore(Memory):
    """Trace writes, including attempts to replace identical bytes."""

    failure: ObjectKind | None = None
    stage: str = ""

    def __init__(self) -> None:
        """Begin with an empty write trace."""
        super().__init__()
        self.writes: list[ObjectKind] = []

    def put(self, kind: ObjectKind, key: str, data: bytes) -> None:
        """Fail on either side of the protocol write.

        Raises
        ------
        OSError
            When the selected publication step fails.
        """
        self.writes.append(kind)
        if self.failure == kind and self.stage == "before":
            raise OSError("before")
        super().put(kind, key, data)
        if self.failure == kind and self.stage == "after":
            raise OSError("after")

    def get(self, kind: ObjectKind, key: str) -> bytes:
        """Read stored bytes or simulate a selected failure.

        Returns
        -------
        bytes
            Original bytes for the requested role and digest.

        Raises
        ------
        OSError
            When the selected object becomes unreadable.
        """
        if self.failure == kind and self.stage == "read":
            raise OSError("private")
        return super().get(kind, key)


@pytest.mark.parametrize("kind", [None, *_KINDS])
def test_read_only_replay(kind: ObjectKind | None) -> None:
    """Success and every read failure leave the original store untouched."""
    store = _ObservedStore()
    key = _publish(store)
    before = store.objects.copy()
    store.writes.clear()
    store.failure = kind
    store.stage = "read"
    if kind is None:
        assert replay_record(store, _OCCURRENCE, key) == explain_record(
            _OCCURRENCE, _SIDECAR, REPORT
        ), "Replay failed"
    else:
        with pytest.raises(RetentionError, match=r"^unreadable$"):
            replay_record(store, _OCCURRENCE, key)
    assert not store.writes, "Replay attempted a write"
    assert store.objects == before, "Replay mutated storage"


@pytest.mark.parametrize("stage", ["before", "after"])
@pytest.mark.parametrize("kind", ["sidecar", "coverage", "diagnostics", "record"])
def test_failed_write(stage: str, kind: ObjectKind) -> None:
    """A failed protocol operation must stop publication before returning a key."""
    store = _ObservedStore()
    store.stage = stage
    store.failure = kind
    with pytest.raises(OSError, match=stage):
        _publish(store)
    assert store.writes[-1] == kind, "Publication continued after a failed write"
    keys = [key for name, key in store.objects if name == "record"]
    store.failure = None
    key = _publish(store)
    assert keys == ([key] if kind == "record" and stage == "after" else []), (
        "Index escaped its commit point"
    )


# Recognize the wire language directly, without the publisher's JSON codec.
_INDEX = re.compile(
    rb'\{"coverage":"(sha256:[0-9a-f]{64})","diagnostics":"(sha256:[0-9a-f]{64})",'
    rb'"receipt":"(sha256:[0-9a-f]{64})","schema_version":1,'
    rb'"sidecar":"(sha256:[0-9a-f]{64})"\}'
)
_LABELS = ("coverage", "diagnostics", "receipt", "schema_version", "sidecar")


def _check_index(raw: bytes) -> None:
    """Require the exact wire grammar and correct role assignment on success."""
    match = _INDEX.fullmatch(raw)
    if match is None:
        with pytest.raises(RetentionError):
            decode_index(raw)
        return
    record = decode_index(raw)
    roles = record.coverage, record.diagnostics, record.receipt, record.sidecar
    expected = tuple(value.decode("ascii") for value in match.groups())
    assert roles == expected, "index decoder reassigned a digest to another role"
    assert record.encode() == raw, "index failed the exact byte round trip"


@given(st.binary(max_size=1024))
def test_arbitrary_index_bytes(raw: bytes) -> None:
    """Reject malformed wire bytes through the documented failure channel."""
    _check_index(raw)


@given(
    keys=st.lists(st.binary(min_size=32, max_size=32), min_size=5, max_size=5),
    order=st.permutations(_LABELS),
    label=st.sampled_from(_LABELS),
)
def test_index_wire_language(keys: list[bytes], order: list[str], label: str) -> None:
    """Vary spelling, labels and types around a valid generated record."""
    fields: dict[str, object] = {
        name: f"sha256:{key.hex()}" for name, key in zip(_LABELS, keys, strict=True)
    }
    fields["schema_version"] = 1
    raw = json.dumps(fields, separators=(",", ":")).encode()
    _check_index(raw)
    _check_index(
        json.dumps({k: fields[k] for k in order}, separators=(",", ":")).encode()
    )
    _check_index(raw.replace(b":", b": ", 1))
    _check_index(raw.replace(b"sha256", rb"\u0073ha256", 1))
    _check_index(b'{"schema_version":1,' + raw[1:])
    for value in (True, 1.0, None, "sha256:" + "A" * 64, [], {}):
        altered = {**fields, label: value}
        _check_index(json.dumps(altered, separators=(",", ":")).encode())
