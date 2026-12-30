"""Observe retained publication and recovery through the storage port."""

import pytest
from test_explain import REPORT
from test_report_store import Memory
from test_retained_decision import _KINDS, _OCCURRENCE, _SIDECAR, _publish

from jobsworth.explanation import explain_record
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
