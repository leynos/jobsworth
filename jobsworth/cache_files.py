"""Publish bounded policy proofs in a private local cache directory.

For example, ``ProofCache(Path('/private/cache')).load(authority, pin, path)``
verifies the envelope before returning membership evidence.
"""

import base64
import binascii
import hashlib
import json
import os
import stat
import tempfile
from contextlib import suppress
from pathlib import Path

from jobsworth.policy_cache import (
    MAX_OBJECTS,
    OBJECT_LIMIT,
    PROOF_LIMIT,
    GitProof,
    ProofError,
)

ENCODED_LIMIT = 32 * OBJECT_LIMIT
PRIVATE_DIRECTORY_MODE = 0o700
PRIVATE_FILE_MODE = 0o600
BASE64_GROUP_BYTES = 3
BASE64_PADDING_BYTES = 2
OBJECT_RECORD_ITEMS = 2
CACHE_FORMAT_VERSION = 1


def _is_safe_cache_file(info: os.stat_result) -> bool:
    """Check regular-file ownership, permissions and encoded size.

    Returns
    -------
    bool
        Whether all cache entry metadata is safe.
    """
    is_regular_owned = stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
    has_private_mode = stat.S_IMODE(info.st_mode) == PRIVATE_FILE_MODE
    is_size_bounded = info.st_size <= ENCODED_LIMIT
    return is_regular_owned and has_private_mode and is_size_bounded


def _key(authority: str, commit: str, index: str) -> str:
    """Bind one cache entry to exact request metadata and format version.

    Returns
    -------
    str
        The stable hexadecimal cache key.
    """
    return hashlib.sha256(
        json.dumps([1, authority, commit, index]).encode()
    ).hexdigest()


def _validate(proof: GitProof) -> None:
    """Verify every retained object, including objects outside selected paths."""
    proof.verify()


class ProofCache:
    """Use a caller-selected private cache owned by the current account."""

    def __init__(self, root: Path) -> None:
        """Create a private cache, for example ``ProofCache(Path('cache'))``."""
        root.mkdir(mode=PRIVATE_DIRECTORY_MODE, exist_ok=True)
        self.root = root

    def _directory(self) -> int:
        """Pin a private directory inode before accessing relative entries.

        Returns
        -------
        int
            An open descriptor for the verified directory.

        Raises
        ------
        ProofError
            The directory is owned by another user or has unsafe permissions.
        """
        descriptor = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        info = os.fstat(descriptor)
        if (
            info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != PRIVATE_DIRECTORY_MODE
        ):
            os.close(descriptor)
            raise ProofError("unsafe-cache-directory")
        return descriptor

    def load(self, authority: str, commit: str, index: str) -> GitProof | None:
        """Read and validate a bounded complete generation or return absent.

        Returns
        -------
        GitProof | None
            Verified object evidence, or None when no entry exists.

        Raises
        ------
        ProofError
            The cache entry is malformed, unsafe or exceeds its bounds.
        """
        directory = self._directory()
        try:
            try:
                descriptor = os.open(
                    _key(authority, commit, index),
                    os.O_RDONLY | os.O_NOFOLLOW,
                    dir_fd=directory,
                )
            except FileNotFoundError:
                return None
            with os.fdopen(descriptor, "rb") as stream:
                info = os.fstat(stream.fileno())
                is_regular_owned = (
                    stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                )
                has_private_mode = stat.S_IMODE(info.st_mode) == PRIVATE_FILE_MODE
                is_size_bounded = info.st_size <= ENCODED_LIMIT
                is_private_and_bounded = has_private_mode and is_size_bounded
                if not is_regular_owned or not is_private_and_bounded:
                    raise ProofError("unsafe-cache-entry")
                data = stream.read(ENCODED_LIMIT + 1)
                if len(data) > ENCODED_LIMIT:
                    raise ProofError("cache-size")
            return _decode(data, authority, commit, index)
        finally:
            os.close(directory)

    def store(self, authority: str, index: str, proof: GitProof) -> None:
        """Atomically replace one complete generation with owner-only access.

        Raises
        ------
        ProofError
            The proof is invalid or the encoded entry exceeds its bound.
        """
        _validate(proof)
        value = {
            "version": CACHE_FORMAT_VERSION,
            "authority": authority,
            "commit": proof.commit,
            "index": index,
            "objects": {
                key: [kind, base64.b64encode(data).decode("ascii")]
                for key, (kind, data) in proof.objects.items()
            },
        }
        data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        if len(data) > ENCODED_LIMIT:
            raise ProofError("cache-size")
        directory = self._directory()
        temporary = None
        try:
            # The pinned directory is used for publication and temporary creation.
            descriptor, path = tempfile.mkstemp(dir=f"/proc/self/fd/{directory}")
            temporary = Path(path).name
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(
                temporary,
                _key(authority, proof.commit, index),
                src_dir_fd=directory,
                dst_dir_fd=directory,
            )
            temporary = None
            os.fsync(directory)
        finally:
            if temporary is not None:
                with suppress(FileNotFoundError):
                    os.unlink(temporary, dir_fd=directory)
            os.close(directory)


def _decode(data: bytes, authority: str, commit: str, index: str) -> GitProof:
    """Reject envelope substitution and malformed or excessive object data.

    Returns
    -------
    GitProof
        The decoded and independently verified proof.

    Raises
    ------
    ProofError
        The envelope, identity, object types or bounds are invalid.
    """
    try:
        value = json.loads(data, object_pairs_hook=_unique)
        wrong_fields = set(value) != {
            "version",
            "authority",
            "commit",
            "index",
            "objects",
        }
        wrong_version = (
            type(value["version"]) is not int
            or value["version"] != CACHE_FORMAT_VERSION
        )
        if wrong_fields or wrong_version:
            raise ProofError("cache-format")
        if (value["authority"], value["commit"], value["index"]) != (
            authority,
            commit,
            index,
        ):
            raise ProofError("cache-identity")
        objects = _decode_objects(value["objects"])
        proof = GitProof(commit, objects)
        _validate(proof)
    except (
        ValueError,
        TypeError,
        KeyError,
        UnicodeError,
        binascii.Error,
        RecursionError,
    ):
        raise ProofError("invalid-cache") from None
    else:
        return proof


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate envelope keys before object membership validation.

    Returns
    -------
    dict[str, object]
        The unique key/value pairs.

    Raises
    ------
    ProofError
        A key is present more than once.
    """
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProofError("duplicate-cache-key")
        result[key] = value
    return result


def _decode_objects(records: object) -> dict[str, tuple[str, bytes]]:
    """Decode the bounded raw Git object records from an envelope.

    Returns
    -------
    dict[str, tuple[str, bytes]]
        Object types and raw bytes indexed by Git object ID.

    Raises
    ------
    ProofError
        Object structure or any per-object or aggregate size is invalid.
    """
    if not isinstance(records, dict) or len(records) > MAX_OBJECTS:
        raise ProofError("cache-objects")
    objects = {}
    total = 0
    max_encoded = (OBJECT_LIMIT + BASE64_PADDING_BYTES) // BASE64_GROUP_BYTES * 4
    for key, record in records.items():
        is_pair = isinstance(record, list) and len(record) == OBJECT_RECORD_ITEMS
        contains_text = is_pair and all(isinstance(item, str) for item in record)
        if not contains_text:
            raise ProofError("cache-object")
        kind, encoded = record
        if len(encoded) > max_encoded:
            raise ProofError("cache-object-size")
        content = base64.b64decode(encoded, validate=True)
        total += len(content)
        if total > PROOF_LIMIT:
            raise ProofError("cache-total")
        objects[key] = (kind, content)
    return objects
