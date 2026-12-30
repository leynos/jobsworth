"""Receive bounded origin-relative Git responses over verified TLS.

HttpsTransfer shares a response budget and monotonic deadline across one
authority acquisition. The Git adapter supplies trusted paths and independently
limits expanded object bytes. h11 parses HTTP framing without an ambient client
configuration, cookie store, redirect policy or proxy.
"""

import ipaddress
import re
import socket
import ssl
import typing as typ
from http import HTTPStatus
from time import monotonic

import h11

from jobsworth.https_checks import require
from jobsworth.policy_cache import ProofError
from jobsworth.policy_values import InvalidDocumentError, hostname

if typ.TYPE_CHECKING:
    from pathlib import Path

TRANSFER_LIMIT = 32 * 1024 * 1024
_BODY_LIMIT = 2 * 1024 * 1024
_HEADER_LIMIT = 16 * 1024
_SECONDS = 30


def _context(cafile: Path | None) -> ssl.SSLContext:
    """Load an explicit root bundle or compiled system paths, ignoring overrides.

    Returns
    -------
    ssl.SSLContext
        A verifying TLS client, for example for a private policy origin.
    """
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    if cafile is not None:
        context.load_verify_locations(cafile=cafile)
    else:
        roots = ssl.get_default_verify_paths()
        context.load_verify_locations(
            cafile=roots.openssl_cafile, capath=roots.openssl_capath
        )
    return context


def _length(response: h11.Response, header: bytes, limit: int) -> int:
    """Check original length multiplicity before trusting normalized headers.

    Returns
    -------
    int
        Declared bytes for one successful response.

    Notes
    -----
    Failed checks propagate ProofError from require.
    """
    # h11 coalesces identical lengths. The Git origin must send exactly one.
    fields = re.findall(rb"(?im)^content-length:[ \t]*([0-9]+)[ \t]*\r$", header)
    names = {name for name, _ in response.headers}
    require(
        "https-response", condition=header.lower().count(b"\r\ncontent-length:") == 1
    )
    require("https-response", condition=response.status_code == HTTPStatus.OK)
    require("https-response", condition=len(fields) == 1)
    require(
        "https-encoding",
        condition=names.isdisjoint({b"transfer-encoding", b"content-encoding"}),
    )
    length = int(fields[0])
    require("https-body-limit", condition=length <= limit)
    return length


class HttpsTransfer:
    """Retrieve loose Git evidence from a named origin at a trusted address."""

    def __init__(self, host: str, address: str, *, cafile: Path | None = None) -> None:
        """Bind one origin without connecting, e.g. before a pinned cache hit.

        Raises
        ------
        ProofError
            The configured peer is not a numeric address or DNS host.
        """
        try:
            self._address = ipaddress.ip_address(address)
        except ValueError:
            raise ProofError("https-address") from None
        require("https-address", condition="%" not in address)
        try:
            hostname(host, "/")
        except InvalidDocumentError:
            raise ProofError("https-host") from None
        require("https-host", condition=not host.rsplit(".", 1)[-1].isdigit())
        self._host = host
        self._cafile = cafile
        self._deadline = monotonic() + _SECONDS
        self._remaining = TRANSFER_LIMIT

    def _timeout(self) -> float:
        """Compute time left before each potentially blocking operation.

        Returns
        -------
        float
            Positive seconds remaining.

        Notes
        -----
        Failed checks propagate ProofError from require.
        """
        left = self._deadline - monotonic()
        require("https-timeout", condition=left > 0)
        return left

    def _receive(self, peer: ssl.SSLSocket, *, expect_eof: bool = False) -> bytes:
        """Charge one bounded read, allowing one overflow probe at close.

        Returns
        -------
        bytes
            Response data or an empty block for confirmed EOF.

        Notes
        -----
        Failed checks propagate ProofError from require.
        """
        size = 1 if expect_eof else min(_HEADER_LIMIT, self._remaining)
        require("https-transfer-limit", condition=size > 0)
        peer.settimeout(self._timeout())
        block = peer.recv(size)
        self._remaining -= len(block)
        require("https-transfer-limit", condition=self._remaining >= 0)
        if expect_eof:
            require("https-response", condition=not block)
        else:
            require("https-truncated", condition=bool(block))
        return block

    def _read(self, peer: ssl.SSLSocket, parser: h11.Connection, limit: int) -> bytes:
        """Receive a single length-delimited response without reading past EOF.

        Returns
        -------
        bytes
            Complete bounded body.

        Raises
        ------
        ProofError
            Framing or length is inconsistent.
        """
        initial = bytearray()
        while b"\r\n\r\n" not in initial:
            initial.extend(self._receive(peer))
            require(
                "https-header-limit",
                condition=len(initial.partition(b"\r\n\r\n")[0]) <= _HEADER_LIMIT,
            )
        header, _, body = initial.partition(b"\r\n\r\n")
        # h11 accepts bare LF, which could give our framing check and the
        # parser different boundaries for the same response.
        require(
            "https-response",
            condition=re.search(rb"(?<!\r)\n|\r(?!\n)", header) is None,
        )
        parser.receive_data(bytes(initial))
        response = parser.next_event()
        if not isinstance(response, h11.Response):
            raise ProofError("https-response")
        expected = _length(response, bytes(header) + b"\r\n", limit)
        while len(body) < expected:
            body.extend(self._receive(peer))
        require("https-response", condition=len(body) == expected)
        self._receive(peer, expect_eof=True)
        return bytes(body)

    def get(self, path: str, limit: int) -> bytes:
        """Fetch a validated path such as /owner/policy.git/refs/heads/main.

        Returns
        -------
        bytes
            One complete unencoded response body.

        Raises
        ------
        ProofError
            Connection, verification, framing, time or size checks failed.
        """
        require("https-request", condition=re.match(r"^/[^/]", path) is not None)
        require("https-request", condition=limit >= 0)
        try:
            return self._exchange(path, min(limit, _BODY_LIMIT))
        except ProofError:
            raise
        except TimeoutError:
            raise ProofError("https-timeout") from None
        except OSError, h11.ProtocolError, ValueError:
            raise ProofError("https-exchange") from None

    def _exchange(self, path: str, limit: int) -> bytes:
        """Use a fresh connection per GET, with no redirects or ambient secrets.

        Returns
        -------
        bytes
            The validated response body.
        """
        parser = h11.Connection(h11.CLIENT)
        request = h11.Request(
            method="GET",
            target=path.encode("ascii"),
            headers=[
                ("Host", self._host),
                ("Connection", "close"),
                ("Cache-Control", "no-cache"),
            ],
        )
        message = parser.send(request)
        parser.send(h11.EndOfMessage())
        context = _context(self._cafile)
        family = (
            socket.AF_INET
            if isinstance(self._address, ipaddress.IPv4Address)
            else socket.AF_INET6
        )
        with socket.socket(family, socket.SOCK_STREAM) as raw:
            raw.settimeout(self._timeout())
            raw.connect((str(self._address), 443))
            raw.settimeout(self._timeout())
            with context.wrap_socket(raw, server_hostname=self._host) as peer:
                peer.settimeout(self._timeout())
                peer.sendall(message or b"")
                result = self._read(peer, parser, limit)
                self._timeout()
                return result
