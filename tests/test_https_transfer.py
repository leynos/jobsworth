"""Exercise the HTTPS Git transport with controlled byte and clock boundaries.

Socket doubles retain the real HTTP parser. The installed TLS replay separately
checks certificate negotiation against a disposable origin.
"""

import ssl
import typing as typ
from itertools import pairwise
from unittest import mock

import hypothesis as hyp
import pytest
from hypothesis import strategies as st
from test_authority_modes import TracedCache
from test_https_authority import LIVE, ORIGIN
from test_policy_cache import make_central_authority_proof

from jobsworth import https_transfer as wire
from jobsworth.policy_cache import ProofError

if typ.TYPE_CHECKING:
    from pathlib import Path

_HOST = "git.example.org"
_ADDRESS = "192.0.2.1"
_PATH = "/owner/policy.git/refs/heads/main"
_RESPONSE = b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\nabc"


@pytest.fixture
def peer(monkeypatch: pytest.MonkeyPatch) -> mock.MagicMock:
    """Provide an isolated TLS peer for the current test.

    Returns
    -------
    mock.MagicMock
        TLS socket backed by the test's monkeypatch context.
    """
    return _mock_peer(monkeypatch)


def _mock_peer(monkeypatch: pytest.MonkeyPatch) -> mock.MagicMock:
    """Replace networking while retaining host and request assertions.

    Returns
    -------
    mock.MagicMock
        TLS socket returned by the verification context.
    """
    raw = mock.MagicMock()
    monkeypatch.setattr(wire.socket, "socket", raw)
    factory = mock.MagicMock()
    monkeypatch.setattr(wire.ssl, "SSLContext", factory)
    return factory.return_value.wrap_socket.return_value.__enter__.return_value


@hyp.given(cuts=st.sets(st.integers(1, len(_RESPONSE) - 1)))
def test_generated_fragments(cuts: set[int]) -> None:
    """Every partition preserves the body and rejects incomplete or extra bytes."""
    header = _RESPONSE.partition(b"\r\n\r\n")[0]
    for message in (_RESPONSE, _RESPONSE[:-1], _RESPONSE + b"x", header + b"\r\n\r"):
        inside = sorted(cut for cut in cuts if cut < len(message))
        boundaries = [0, *inside, len(message)]
        blocks = [message[start:end] for start, end in pairwise(boundaries)]
        with pytest.MonkeyPatch.context() as patch:
            socket = _mock_peer(patch)
            socket.recv.configure_mock(side_effect=[*blocks, b""])
            source = wire.HttpsTransfer(_HOST, _ADDRESS)
            if message == _RESPONSE:
                assert source.get(_PATH, 3) == b"abc", "Partition changed the body"
            else:
                with pytest.raises(ProofError):
                    source.get(_PATH, 3)
            socket.sendall.assert_called_once()


def test_fragmented_response(peer: mock.MagicMock, tmp_path: Path) -> None:
    """Connect by address while verifying and routing by trusted DNS name."""
    ca = tmp_path / "roots"
    peer.recv.configure_mock(side_effect=[bytes([byte]) for byte in _RESPONSE] + [b""])
    source = wire.HttpsTransfer(_HOST, _ADDRESS, cafile=ca)
    assert source.get(_PATH, 3) == b"abc", "Fragmented response lost data"
    factory = typ.cast("mock.MagicMock", wire.ssl.SSLContext)
    factory.assert_called_once_with(ssl.PROTOCOL_TLS_CLIENT)
    context = factory.return_value
    context.load_verify_locations.assert_called_once_with(cafile=ca)
    assert context.wrap_socket.call_args.kwargs["server_hostname"] == _HOST, "Wrong SNI"
    raw = context.wrap_socket.call_args.args[0]
    raw.connect.assert_called_once_with((_ADDRESS, 443))
    request = peer.sendall.call_args.args[0]
    assert request.startswith(b"GET " + _PATH.encode() + b" HTTP/1.1\r\n"), "Wrong GET"
    assert b"Host: git.example.org\r\n" in request, "Incorrect routing"
    assert b"authorization" not in request.lower(), "Unexpected credentials"


@pytest.mark.parametrize(
    "message",
    [
        b"malformed\r\n\r\n",
        _RESPONSE.replace(b"200", b"302"),
        _RESPONSE.replace(b"200", b"404"),
        _RESPONSE.replace(b"200", b"100"),
        _RESPONSE.replace(b"Length: 3", b"Length: 4"),
        _RESPONSE.replace(b"Length: 3", b"Length: 2"),
        _RESPONSE.replace(b"Length: 3", b"Length: 3, 3"),
        _RESPONSE.replace(b"Length: 3", b"Length: 3\r\nContent-Length: 3"),
        _RESPONSE.replace(b"Content-Length: 3", b"Transfer-Encoding: chunked"),
        _RESPONSE.replace(b"Content-Length: 3", b"Server: test"),
        _RESPONSE.replace(b"OK", b"OK\r\nContent-Encoding: gzip"),
        _RESPONSE[:-1],
        b"",
        b"HTTP/1.1 200 OK\r\nX: " + b"z" * 17000,
    ],
)
def test_refuse_response(peer: mock.MagicMock, message: bytes) -> None:
    """Reject ambiguous framing, truncation and non-success without a retry."""
    peer.recv.configure_mock(side_effect=[message, b""])
    with pytest.raises(ProofError):
        wire.HttpsTransfer(_HOST, _ADDRESS).get(_PATH, 3)
    peer.sendall.assert_called_once()


@pytest.mark.parametrize("delta", [0, -1])
def test_cumulative_budget(
    peer: mock.MagicMock, monkeypatch: pytest.MonkeyPatch, delta: int
) -> None:
    """Account for headers and bodies across two requests."""
    monkeypatch.setattr(wire, "TRANSFER_LIMIT", len(_RESPONSE) * 2 + delta)
    peer.recv.configure_mock(
        side_effect=[_RESPONSE, b"", _RESPONSE[: len(_RESPONSE) + delta], b""]
    )
    source = wire.HttpsTransfer(_HOST, _ADDRESS)
    assert source.get(_PATH, 3) == b"abc", "First read failed"
    if delta:
        with pytest.raises(ProofError, match="https-transfer-limit"):
            source.get(_PATH, 3)
    else:
        assert source.get(_PATH, 3) == b"abc", "Rejected exact aggregate limit"


def test_elapsed_deadline(
    peer: mock.MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Partial progress cannot restart the acquisition timer."""
    now = mock.Mock(return_value=1)
    monkeypatch.setattr(wire, "monotonic", now)
    source = wire.HttpsTransfer(_HOST, _ADDRESS)
    peer.recv.configure_mock(side_effect=[_RESPONSE, b""])
    assert source.get(_PATH, 3) == b"abc", "First call failed"
    peer.reset_mock()
    now.return_value = 31
    with pytest.raises(ProofError, match="https-timeout"):
        source.get(_PATH, 3)
    assert not peer.mock_calls, "Expired acquisition used the connection"


@pytest.mark.parametrize("fault", [TimeoutError, ssl.SSLError, ConnectionError])
def test_network_failure(peer: mock.MagicMock, fault: type[OSError]) -> None:
    """Discard private transport failures before crossing the adapter boundary."""
    peer.recv.configure_mock(side_effect=fault("SECRET"))
    with pytest.raises(ProofError) as caught:
        wire.HttpsTransfer(_HOST, _ADDRESS).get(_PATH, 3)
    assert "SECRET" not in str(caught.value), "Transport details escaped"


@pytest.mark.parametrize(
    ("host", "address"),
    [
        ("client@host", _ADDRESS),
        ("192.0.2.1", _ADDRESS),
        ("a..b", _ADDRESS),
        ("host:443", _ADDRESS),
        (_HOST, "other.example.org"),
        (_HOST, "fe80::1%eth0"),
    ],
)
@pytest.mark.usefixtures("peer")
def test_invalid_origin(host: str, address: str) -> None:
    """Reject alternate routes before connecting."""
    with pytest.raises(ProofError):
        wire.HttpsTransfer(host, address)
    factory = typ.cast("mock.MagicMock", wire.socket.socket)
    factory.assert_not_called()


@pytest.mark.parametrize("path", ["//example.org/pub", "relative", "/a\r\nX: bad"])
def test_invalid_path(peer: mock.MagicMock, path: str) -> None:
    """An invalid origin-relative request cannot send any bytes."""
    with pytest.raises(ProofError):
        wire.HttpsTransfer(_HOST, _ADDRESS).get(path, 3)
    peer.sendall.assert_not_called()


def test_expired_after_read(
    peer: mock.MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The last read may finish late even when socket timeouts are honoured."""
    now = mock.Mock(return_value=1)
    monkeypatch.setattr(wire, "monotonic", now)

    def delayed_reply(_size: int) -> bytes:
        """Advance the clock during a read.

        Returns
        -------
        bytes
            An otherwise valid response.
        """
        now.return_value = 32
        return _RESPONSE

    peer.recv.configure_mock(side_effect=delayed_reply)
    with pytest.raises(ProofError, match="https-timeout"):
        wire.HttpsTransfer(_HOST, _ADDRESS).get(_PATH, 3)


@pytest.mark.parametrize(
    "blocks",
    [
        [_RESPONSE + b"x"],
        [_RESPONSE, b"x"],
        [_RESPONSE[:-2], b"bc", b"x"],
        [_RESPONSE.replace(b"OK", b"OK\nX: bad")],
        [_RESPONSE.replace(b"OK", b"OK\rX: bad")],
        [_RESPONSE.replace(b"OK", b"OK\n\nX: bad")],
    ],
)
def test_strict_framing(peer: mock.MagicMock, blocks: list[bytes]) -> None:
    """Reject malformed headers and extra bytes regardless of fragmentation."""
    peer.recv.configure_mock(side_effect=[*blocks, b""])
    with pytest.raises(ProofError):
        wire.HttpsTransfer(_HOST, _ADDRESS).get(_PATH, 3)


@pytest.mark.parametrize(
    ("tail", "code"),
    [(b"x", "https-transfer-limit"), (TimeoutError(), "https-timeout")],
)
def test_close_probe(
    peer: mock.MagicMock,
    monkeypatch: pytest.MonkeyPatch,
    tail: bytes | TimeoutError,
    code: str,
) -> None:
    """Check a stalled close and excess byte at the exact transfer limit."""
    monkeypatch.setattr(wire, "TRANSFER_LIMIT", len(_RESPONSE))
    peer.recv.configure_mock(side_effect=[_RESPONSE, tail])
    with pytest.raises(ProofError, match=code):
        wire.HttpsTransfer(_HOST, _ADDRESS).get(_PATH, 3)
    peer.recv.assert_called_with(1)


def test_fresh_budget_per_selection(
    peer: mock.MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A second live check must get a fresh allowance for its branch read."""
    proof = make_central_authority_proof()
    cache = TracedCache("warm", proof)
    body = proof.commit.encode() + b"\n"
    response = f"HTTP/1.1 200 OK\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body
    monkeypatch.setattr(wire, "TRANSFER_LIMIT", len(response))
    peer.recv.configure_mock(side_effect=[response, b"", response, b""])
    for _ in range(2):
        result = ORIGIN.acquire(LIVE, cache)
        assert result.cache == "hit", "Prior request consumed the new budget"
    assert peer.sendall.call_count == 2, "A live read bypassed the origin"
