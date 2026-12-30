"""Decode Git object framing and verify raw membership identities.

The git_membership module uses these helpers to verify a proof without
trusting cache storage. They read objects through policy_cache.ProofObjects
and check paths with authority_types.canonical_path. Invalid evidence raises
policy_cache.ProofError before the caller can reuse a snapshot.
"""

import typing as typ

from jobsworth.authority_types import canonical_path
from jobsworth.policy_cache import ProofError

if typ.TYPE_CHECKING:
    import collections.abc as cabc

    from jobsworth.policy_cache import ProofObjects
import hashlib
import re

REGULAR_GIT_MODES = {b"100644", b"100755"}

GIT_SHA1_NAME = "sha1"
SHA1_HEX_LENGTH = hashlib.new(GIT_SHA1_NAME).digest_size * 2


def _verify_object_identity(
    identifier: str, kind: str, data: bytes, width: int
) -> None:
    """Verify a canonical identifier against the complete Git-framed bytes.

    Raises
    ------
    ProofError
        The identifier is malformed or disagrees with the framed content.
    """
    if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", identifier) is None:
        raise ProofError("invalid-object-id")
    content = (
        kind.encode("ascii") + b" " + str(len(data)).encode("ascii") + b"\0" + data
    )
    digest = (
        hashlib.new(GIT_SHA1_NAME, content, usedforsecurity=False)
        if width == SHA1_HEX_LENGTH
        else hashlib.sha256(content)
    )
    if digest.hexdigest() != identifier:
        raise ProofError("object-digest")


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
        end = data.find(b"\0", cursor)
        if end < cursor or end + 1 + width > len(data):
            raise ProofError("invalid-tree")
        mode, _, name = data[cursor:end].partition(b" ")
        if name in result or re.fullmatch(rb"(?!\.\.?$)[^/]+", name) is None:
            raise ProofError("invalid-tree-name")
        result[name] = (mode, data[end + 1 : end + 1 + width].hex())
        cursor = end + 1 + width
    return result


def _commit_tree_id(read: cabc.Callable[[str, str], bytes], commit: str) -> str:
    """Read the root tree ID from one already verified commit object.

    Returns
    -------
    str
        The root tree object identifier.

    Raises
    ------
    ProofError
        The commit header does not contain a valid tree identifier.
    """
    header = read(commit, "commit").split(b"\n", 1)[0]
    if not header.startswith(b"tree "):
        raise ProofError("missing-tree")
    try:
        return header[5:].decode("ascii")
    except UnicodeDecodeError:
        raise ProofError("invalid-tree") from None


def _collect_path(
    read: cabc.Callable[[str, str], bytes],
    tree: str,
    parts: list[str],
    width: int,
) -> str:
    """Follow tree nodes and return the final regular-file object ID.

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
        is_directory = index < len(parts) - 1
        expected_modes = {b"40000"} if is_directory else REGULAR_GIT_MODES
        if mode not in expected_modes:
            raise ProofError(
                "directory-required" if is_directory else "regular-file-required"
            )
    return tree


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
    if not canonical_path(path):
        raise ProofError("invalid-path")
    return path.split("/")


def _bounded_reader(
    source: ProofObjects,
    objects: dict[str, tuple[str, bytes]],
    verify: cabc.Callable[[str, str], bytes],
    bounds: tuple[int, int, int],
) -> cabc.Callable[[str, str], bytes]:
    """Memoize source objects within byte and count bounds.

    Returns
    -------
    Callable
        A reader enforcing per-object, aggregate and object-count limits.
    """
    object_limit, remaining, max_objects = bounds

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
            if len(objects) >= max_objects or remaining <= 0:
                raise ProofError("proof-limit")
            record = source.read_object(identifier, min(object_limit, remaining))
            if len(record[1]) > min(object_limit, remaining):
                raise ProofError("source-limit")
            objects[identifier] = record
            remaining -= len(record[1])
        return verify(identifier, expected)

    return read
