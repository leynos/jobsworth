"""Verify bounded Git membership evidence for cached policy bytes.

For example, ``GitProof(commit, objects).read_blob(commit, path, limit)``
verifies each object hash before following an exact regular-file path.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re
import typing as typ

if typ.TYPE_CHECKING:
    import collections.abc as cabc

OBJECT_LIMIT = 1024 * 1024
PROOF_LIMIT = 16 * OBJECT_LIMIT
MAX_OBJECTS = 512
GIT_SHA1_NAME = "sha1"
SHA1_HEX_LENGTH = hashlib.new(GIT_SHA1_NAME).digest_size * 2
REGULAR_GIT_MODES = {b"100644", b"100755"}


class ProofError(ValueError):
    """Reject corrupt, incomplete or excessive Git membership evidence."""


class ProofObjects(typ.Protocol):
    """Supply bounded raw objects for a policy membership witness."""

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Read one raw commit, tree or blob within the supplied byte limit."""
        ...


def _hash(kind: str, data: bytes, width: int) -> str:
    """Compute Git object identity, for example for a raw blob.

    Returns
    -------
    str
        The lowercase object identifier.
    """
    content = (
        kind.encode("ascii") + b" " + str(len(data)).encode("ascii") + b"\0" + data
    )
    if width == SHA1_HEX_LENGTH:
        return hashlib.new(GIT_SHA1_NAME, content, usedforsecurity=False).hexdigest()
    return hashlib.sha256(content).hexdigest()


@dataclasses.dataclass(frozen=True)
class GitProof:
    """A complete bounded object witness rooted in one requested commit."""

    commit: str
    objects: dict[str, tuple[str, bytes]]

    def _object(self, identifier: str, kind: str) -> bytes:
        """Verify an object type and identity before interpreting bytes.

        Returns
        -------
        bytes
            The verified Git object content.

        Raises
        ------
        ProofError
            The object is absent, oversized or has the wrong identity.
        """
        if (
            re.fullmatch(r"[0-9a-f]{" + str(len(self.commit)) + r"}", identifier)
            is None
        ):
            raise ProofError("invalid-object-id")
        record = self.objects.get(identifier)
        if record is None:
            raise ProofError("missing-object")
        actual_kind, content = record
        if actual_kind != kind or len(content) > OBJECT_LIMIT:
            raise ProofError("object-type-or-size")
        if _hash(kind, content, len(self.commit)) != identifier:
            raise ProofError("object-digest")
        return content

    def verify(self) -> None:
        """Verify every retained object before publishing the witness.

        Raises
        ------
        ProofError
            An object is invalid or the proof exceeds its bounds.
        """
        self.resolve(self.commit)
        for identifier, (kind, _) in self.objects.items():
            if kind not in {"commit", "tree", "blob"}:
                raise ProofError("object-kind")
            self._object(identifier, kind)

    def resolve(self, ref: str) -> str:
        """Admit only the requested immutable commit, for example a full pin.

        Returns
        -------
        str
            The admitted full commit identifier.

        Raises
        ------
        ProofError
            The pin, object set or commit object is invalid.
        """
        if (
            ref != self.commit
            or re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", ref) is None
        ):
            raise ProofError("pin-mismatch")
        if (
            len(self.objects) > MAX_OBJECTS
            or sum(len(data) for _, data in self.objects.values()) > PROOF_LIMIT
        ):
            raise ProofError("proof-limit")
        self._object(self.commit, "commit")
        return self.commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read only a regular blob proven under the exact commit and path.

        Returns
        -------
        bytes
            The requested blob content.

        Raises
        ------
        ProofError
            The path, proof, blob type or size is invalid.
        """
        self.resolve(commit)
        parts = _path_parts(path)
        header = self._object(commit, "commit").split(b"\n", 1)[0]
        if not header.startswith(b"tree "):
            raise ProofError("missing-tree")
        try:
            tree_id = header[5:].decode("ascii")
        except UnicodeDecodeError:
            raise ProofError("invalid-tree") from None
        tree_id = _find_path(self, tree_id, parts)
        data = self._object(tree_id, "blob")
        if type(limit) is not int or not 0 <= len(data) <= limit <= OBJECT_LIMIT:
            raise ProofError("blob-limit")
        return data


def _path_parts(path: str) -> list[str]:
    """Validate and split a relative Git path.

    Returns
    -------
    list[str]
        Canonical path components.

    Raises
    ------
    ProofError
        The path is not a canonical relative path.
    """
    parts = path.split("/")
    is_invalid_path = not path or "\\" in path
    has_invalid_component = any(part in {"", ".", ".."} for part in parts)
    if is_invalid_path or has_invalid_component:
        raise ProofError("invalid-path")
    return parts


def _find_path(proof: GitProof, tree_id: str, parts: list[str]) -> str:
    """Follow tree components and return the final regular-file object ID.

    Returns
    -------
    str
        The blob object identifier.

    Raises
    ------
    ProofError
        A path component is missing or has the wrong Git object type.
    """
    for index, part in enumerate(parts):
        entries = _entries(proof._object(tree_id, "tree"), len(proof.commit) // 2)
        item = entries.get(part.encode("utf-8"))
        if item is None:
            raise ProofError("missing-path")
        mode, tree_id = item
        if index < len(parts) - 1:
            if mode != b"40000":
                raise ProofError("directory-required")
        elif mode not in REGULAR_GIT_MODES:
            raise ProofError("regular-file-required")
    return tree_id


def _entries(data: bytes, width: int) -> dict[bytes, tuple[bytes, str]]:
    """Decode a bounded Git tree with unique path components.

    Returns
    -------
    dict[bytes, tuple[bytes, str]]
        Tree entries indexed by filename.

    Raises
    ------
    ProofError
        A tree entry is malformed or duplicated.
    """
    result = {}
    cursor = 0
    while cursor < len(data):
        separator = data.find(b" ", cursor)
        end = data.find(b"\0", separator + 1)
        is_malformed = separator < cursor or end < separator
        is_truncated = end + 1 + width > len(data)
        if is_malformed or is_truncated:
            raise ProofError("invalid-tree")
        mode = data[cursor:separator]
        name = data[separator + 1 : end]
        has_invalid_name = not name or b"/" in name or name in {b".", b".."}
        is_duplicate = name in result
        if has_invalid_name or is_duplicate:
            raise ProofError("invalid-tree-name")
        result[name] = (mode, data[end + 1 : end + 1 + width].hex())
        cursor = end + 1 + width
    return result


def collect_proof(
    source: ProofObjects, commit: str, paths: tuple[str, ...]
) -> GitProof:
    """Collect bounded object witnesses for exact policy document paths.

    Returns
    -------
    GitProof
        The verified commit and needed tree and blob objects.

    Raises
    ------
    ProofError
        An object is missing, malformed or exceeds a configured bound.
    """
    objects: dict[str, tuple[str, bytes]] = {}
    remaining = PROOF_LIMIT

    def read(identifier: str, expected: str) -> bytes:
        """Memoize one verified object while retaining aggregate bounds.

        Returns
        -------
        bytes
            Verified content for the requested Git object.

        Raises
        ------
        ProofError
            The Git object is absent, invalid or exceeds a limit.
        """
        nonlocal remaining
        if identifier not in objects:
            if len(objects) >= MAX_OBJECTS or remaining <= 0:
                raise ProofError("proof-limit")
            record = source.read_object(identifier, min(OBJECT_LIMIT, remaining))
            if len(record[1]) > min(OBJECT_LIMIT, remaining):
                raise ProofError("source-limit")
            objects[identifier] = record
            remaining -= len(record[1])
        return GitProof(commit, objects)._object(identifier, expected)

    header = read(commit, "commit").split(b"\n", 1)[0]
    if not header.startswith(b"tree "):
        raise ProofError("missing-tree")
    try:
        root = header[5:].decode("ascii")
    except UnicodeDecodeError:
        raise ProofError("invalid-tree") from None
    for path in paths:
        parts = _path_parts(path)
        tree = _collect_path(read, root, parts, len(commit) // 2)
        read(tree, "blob")
    proof = GitProof(commit, objects)
    _verify_requested_paths(proof, paths)
    return proof


def _verify_requested_paths(proof: GitProof, paths: tuple[str, ...]) -> None:
    """Check every collected path against the complete independent proof."""
    for path in paths:
        proof.read_blob(proof.commit, path, OBJECT_LIMIT)


def _collect_path(
    read: cabc.Callable[[str, str], bytes],
    tree: str,
    parts: list[str],
    width: int,
) -> str:
    """Collect path tree nodes and return the final blob object ID.

    Returns
    -------
    str
        The object ID of the path's final regular blob.

    Raises
    ------
    ProofError
        A path component is absent or not a regular file.
    """
    for index, part in enumerate(parts):
        entries = _entries(read(tree, "tree"), width)
        item = entries.get(part.encode("utf-8"))
        if item is None:
            raise ProofError("missing-path")
        mode, tree = item
        if index < len(parts) - 1:
            if mode != b"40000":
                raise ProofError("directory-required")
        elif mode not in REGULAR_GIT_MODES:
            raise ProofError("regular-file-required")
    return tree
