"""Supply bounded Git evidence from authoritative loose files over HTTPS.

LooseObjects binds branch resolution and immutable object reads to one origin.
decode_loose checks compression and Git framing. The existing proof codec
verifies the digest before retention and git_membership checks path membership.
"""

import re
import typing as typ
import zlib

from jobsworth.git_membership import (
    MAX_OBJECTS,
    OBJECT_LIMIT,
    PROOF_LIMIT,
    collect_proof,
)
from jobsworth.git_proof_codec import _verify_object_identity
from jobsworth.https_checks import require
from jobsworth.policy_cache import ProofError

if typ.TYPE_CHECKING:
    import collections.abc as cabc

_OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
_HEADER_LIMIT = 32


def decode_loose(compressed: bytes, limit: int) -> tuple[str, bytes]:
    """Inflate one canonical object, for example a blob containing TOML.

    Returns
    -------
    tuple[str, bytes]
        Git type and payload without the loose header.

    Raises
    ------
    ProofError
        Framing, byte limits or the compressed stream are invalid.
    """
    require("object-limit", condition=0 <= limit <= OBJECT_LIMIT)
    stream = zlib.decompressobj()
    try:
        # Never flush an unfinished stream. A flush can expand the tail.
        raw = stream.decompress(compressed, limit + _HEADER_LIMIT + 1)
    except zlib.error:
        raise ProofError("https-compression") from None
    require("https-compression", condition=stream.eof)
    require(
        "https-compression",
        condition=not any((stream.unused_data, stream.unconsumed_tail)),
    )
    header, separator, payload = raw.partition(b"\0")
    kind, _, _size = header.partition(b" ")
    require("https-frame", condition=bool(separator))
    require("https-frame", condition=kind in {b"commit", b"tree", b"blob"})
    require(
        "https-frame",
        condition=header == kind + b" " + str(len(payload)).encode("ascii"),
    )
    require("object-limit", condition=len(payload) <= limit)
    return kind.decode("ascii"), payload


def _branch(ref: str) -> str:
    """Select a branch such as release/stable, excluding mutable aliases.

    Returns
    -------
    str
        An unescaped relative branch path.

    Notes
    -----
    Ambiguous or unsafe paths fail before transfer.
    """
    name = ref.removeprefix("refs/heads/")
    if name == ref:
        require("https-branch", condition=not ref.startswith("refs/"))
        require("https-branch", condition=ref != "HEAD")
        require("https-branch", condition=not _OID.fullmatch(ref))
    valid = re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]{0,255}", name)
    require("https-branch", condition=valid is not None)
    require("https-branch", condition=".." not in name)
    require("https-branch", condition=not name.endswith("."))
    for part in name.split("/"):
        require("https-branch", condition=bool(part))
        require("https-branch", condition=not part.startswith("."))
        require("https-branch", condition=not part.endswith(".lock"))
    return name


class LooseObjects:
    """Retain one acquisition's verified HTTP objects within the proof limits."""

    def __init__(self, get: cabc.Callable[[str, int], bytes], prefix: str) -> None:
        """Bind the trusted transfer and repository, e.g. /org/policy.git."""
        self._get = get
        self._prefix = prefix
        self._remaining = PROOF_LIMIT
        self._records: dict[str, tuple[str, bytes]] = {}

    def resolve(self, ref: str) -> str:
        """Read one live branch file, e.g. refs/heads/main.

        Returns
        -------
        str
            A full immutable object identifier.

        Raises
        ------
        ProofError
            The response is not exactly one canonical Git ref.
        """
        raw = self._get(f"{self._prefix}/refs/heads/{_branch(ref)}", 65)
        if not re.fullmatch(rb"(?:[a-f0-9]{40}|[a-f0-9]{64})\n", raw):
            raise ProofError("https-ref")
        return raw[:-1].decode("ascii")

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Read a full object identifier, e.g. the resolved commit.

        Returns
        -------
        tuple[str, bytes]
            Verified Git type and payload.

        Notes
        -----
        Identity and resource checks precede retention.
        """
        require("invalid-object-id", condition=bool(_OID.fullmatch(object_id)))
        if object_id not in self._records:
            require("proof-limit", condition=len(self._records) < MAX_OBJECTS)
            require("proof-limit", condition=self._remaining > 0)
            path = f"{self._prefix}/objects/{object_id[:2]}/{object_id[2:]}"
            compressed = self._get(path, 2 * OBJECT_LIMIT)
            record = decode_loose(compressed, min(self._remaining, limit, OBJECT_LIMIT))
            _verify_object_identity(object_id, *record, len(object_id))
            self._remaining -= len(record[1])
            self._records[object_id] = record
        result = self._records[object_id]
        require("object-limit", condition=len(result[1]) <= limit)
        return result

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read a proven regular file, for example index.toml.

        Returns
        -------
        bytes
            Exact blob payload at the selected revision.
        """
        return collect_proof(self, commit, (path,)).read_blob(commit, path, limit)
