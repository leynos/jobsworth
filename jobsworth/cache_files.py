"""Publish bounded policy proofs in a private local cache directory.

For example, ``ProofCache(Path('/private/cache')).load(authority, pin, path)``
verifies the envelope before returning membership evidence.
"""

import base64
import hashlib
import json
import os
import stat
import tempfile
from contextlib import suppress
from pathlib import Path

from jobsworth.cache_codec import _decode
from jobsworth.policy_cache import (
    OBJECT_LIMIT,
    GitProof,
    ProofError,
)

ENCODED_LIMIT = 32 * OBJECT_LIMIT
PRIVATE_DIRECTORY_MODE = 0o700
PRIVATE_FILE_MODE = 0o600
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
                if not _is_safe_cache_file(info):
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
        proof.verify()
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
