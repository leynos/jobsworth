"""Ordered port and immutable document assertions for policy interactions."""

import hashlib
import typing as typ
from unittest import mock

from jobsworth.authority_wiring import acquire_authority

if typ.TYPE_CHECKING:
    from jobsworth.authority_modes import AuthorityRequest, AuthoritySelection
    from tests.test_policy_interaction_support import PolicyFixture


def _check_lookup(
    request: AuthorityRequest, selected: AuthoritySelection, trace: mock.Mock
) -> None:
    """Verify that a live request resolves before any cache access."""
    prefix = []
    if request.mode == "live":
        prefix.append(mock.call.source.resolve(request.ref))
        trace.source.resolve.assert_called_once_with(request.ref)
    else:
        trace.source.resolve.assert_not_called()
        assert selected.commit == request.ref, "Pinned commit must equal request"
    if selected.commit is not None:
        key = (request.authority, selected.commit, request.index)
        prefix.append(mock.call.cache.load(*key))
        trace.cache.load.assert_called_once_with(*key)
    assert trace.mock_calls[: len(prefix)] == prefix, "Resolution must precede lookup"
    if selected.cache in {"bypassed", "hit"}:
        assert trace.mock_calls == prefix, "No extra reads on outage or verified hit"


def _check_documents(
    selected: AuthoritySelection, request: AuthorityRequest, fixture: PolicyFixture
) -> None:
    """Independently hash every selected document and verify its commit."""
    snapshot = selected.snapshot
    assert snapshot is not None, "Successful selection requires evidence"
    assert selected.commit == snapshot.commit, "Returned commit must bind all bytes"
    assert {item.path for item in snapshot.documents} == {
        request.index,
        "grants.toml",
    }, "Both documents must be retained"
    for item in snapshot.documents:
        expected = fixture.committed_bytes(snapshot.commit, item.path)
        assert item.content == expected, "Document bytes must match selected commit"
        digest = "sha256:" + hashlib.sha256(expected).hexdigest()
        assert digest == item.digest, "Wrong committed digest"


def _check_publication(
    request: AuthorityRequest, selected: AuthoritySelection, trace: mock.Mock
) -> None:
    """Check cold source reads and rule out publication on failure."""
    if selected.cache in {"published", "miss"}:
        assert trace.source.read_blob.called, "Cold read missing"
        for read in trace.source.read_blob.call_args_list:
            assert read.args[0] == selected.commit, "Wrong commit"
    if selected.cache == "published":
        trace.cache.store.assert_called_once_with(
            request.authority, request.index, mock.ANY
        )
        assert trace.mock_calls[-1][0] == "cache.store", "Publication must be last"
    else:
        trace.cache.store.assert_not_called()


def traced_acquisition(
    request: AuthorityRequest, source: object, fixture: PolicyFixture
) -> AuthoritySelection:
    """Observe real port calls without replacing their effects.

    Returns
    -------
    AuthoritySelection
        Actual command result, for example an offline verified pin.
    """
    trace = mock.Mock()
    trace.attach_mock(
        mock.Mock(spec=type(source), wraps=source)
        if not isinstance(source, mock.Mock)
        else source,
        "source",
    )
    trace.attach_mock(mock.Mock(wraps=fixture.cache), "cache")
    selected = acquire_authority(request, trace.source, trace.cache)
    assert selected.mode == request.mode, "Preserve requested trust mode"
    assert selected.revocation_unchecked == (request.mode == "pinned"), (
        "Wrong pin warning"
    )
    _check_lookup(request, selected, trace)
    _check_publication(request, selected, trace)
    if selected.status == "complete":
        _check_documents(selected, request, fixture)
    else:
        assert selected.snapshot is None, "A failed selection must have no documents"
    return selected
