"""Publish bounded policy proofs in a private local cache directory.

For example, ``ProofCache(Path('/private/cache')).load(authority, pin, path)``
verifies the envelope before returning membership evidence.
"""

import base64
import collections.abc as cabc
import dataclasses
import hashlib
import json
import os
import stat
import tempfile
from contextlib import contextmanager, suppress
from pathlib import Path

from jobsworth.authority import acquire_snapshot
from jobsworth.authority_types import AuthorityObjects, AuthoritySnapshot
from jobsworth.cache_codec import _decode
from jobsworth.policy_cache import (
    OBJECT_LIMIT,
    GitProof,
    ProofError,
    git_membership,
)

ENCODED_LIMIT = 32 * OBJECT_LIMIT
PRIVATE_DIRECTORY_MODE = 0o700
PRIVATE_FILE_MODE = 0o600
CACHE_FORMAT_VERSION = 1


def _is_safe_cache_file(info: os.stat_result) -> bool:
    """Return whether entry type, ownership, permissions and size are safe.

    Returns
    -------
    bool
    """
    is_regular_owned = stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
    has_private_mode = stat.S_IMODE(info.st_mode) == PRIVATE_FILE_MODE
    is_size_bounded = info.st_size <= ENCODED_LIMIT
    return is_regular_owned and has_private_mode and is_size_bounded


def _key(authority: str, commit: str, index: str) -> str:
    """Return a hexadecimal cache key bound to exact request and format version.

    Returns
    -------
    str
    """
    return hashlib.sha256(
        json.dumps([1, authority, commit, index]).encode()
    ).hexdigest()


type Admission = cabc.Callable[[AuthorityObjects, str, str], AuthoritySnapshot]


type Collector = cabc.Callable[[AuthorityObjects, AuthoritySnapshot], AuthorityObjects]


@dataclasses.dataclass(frozen=True, slots=True)
class MembershipServices:
    """Wire TOML admission and Git membership at the application boundary."""

    admit: Admission = acquire_snapshot
    collect: Collector = git_membership


def membership_services(
    admit: Admission | MembershipServices | None,
) -> MembershipServices:
    """Wire defaults for callers supplying just a decoder, e.g. a TOML reader.

    Returns
    -------
    MembershipServices
        The supplied services or an adapter pair with default Git collection.
    """
    if isinstance(admit, MembershipServices):
        return admit
    if admit is None:
        return MembershipServices()
    return MembershipServices(admit)


@contextmanager
def translate_filesystem_errors(code: str) -> cabc.Generator[None]:
    """Convert file errors to a static label, e.g. cache-load-failed.

    Yields
    ------
    None
        A single bounded adapter interaction.

    Raises
    ------
    ProofError
        Filesystem access failed.
    """
    try:
        yield
    except OSError:
        raise ProofError(code) from None


@dataclasses.dataclass(frozen=True, slots=True)
class EnvelopeStorage:
    """Inject opaque envelope reads and writes, e.g. for a private directory."""

    read: cabc.Callable[[str], bytes | None]
    write: cabc.Callable[[str, bytes], None]


class VerifiedCache:
    """Admit policy proofs independently of envelope persistence."""

    def __init__(self, storage: EnvelopeStorage, admit: Admission) -> None:
        """Supply byte storage and policy admission, e.g. the TOML boundary."""
        self._storage = storage
        self._admit = admit

    def load(self, authority: str, commit: str, index: str) -> GitProof | None:
        """Read a verified generation, e.g. for a previously selected commit.

        Returns
        -------
        GitProof | None
            Verified policy membership or absence.

        ProofError, OSError and AuthorityError propagate for malformed
        evidence, failed file access and rejected policy respectively.
        """
        data = self._storage.read(_key(authority, commit, index))
        if data is None:
            return None
        proof = _decode(data, authority, commit, index)
        self._admit(proof, commit, index)
        return proof

    def store(self, authority: str, index: str, proof: AuthorityObjects) -> None:
        """Validate before replacing an entry, e.g. after cold admission.

        Raises
        ------
        ProofError
            Invalid proof or oversized envelope.
        """
        if not isinstance(proof, GitProof):
            raise ProofError("unsupported-membership")
        proof.verify()
        self._admit(proof, proof.commit, index)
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
        self._storage.write(_key(authority, proof.commit, index), data)


def _directory(root: Path) -> int:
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
    descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    info = os.fstat(descriptor)
    if (
        info.st_uid != os.getuid()
        or stat.S_IMODE(info.st_mode) != PRIVATE_DIRECTORY_MODE
    ):
        os.close(descriptor)
        raise ProofError("unsafe-cache-directory")
    return descriptor


def _read_envelope(root: Path, key: str) -> bytes | None:
    """Read bounded bytes for a hashed key, e.g. a warm generation.

    Returns
    -------
    bytes | None
        The raw envelope or absence.

    Raises
    ------
    ProofError
        Unsafe entry or size.
    """
    try:
        directory = _directory(root)
    except FileNotFoundError:
        return None
    try:
        try:
            descriptor = os.open(
                key,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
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
        return data
    finally:
        os.close(directory)


def _write_envelope(root: Path, key: str, data: bytes) -> None:
    """Replace one generation atomically, e.g. a verified envelope."""
    root.mkdir(mode=PRIVATE_DIRECTORY_MODE, exist_ok=True)
    directory = _directory(root)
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
            key,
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


class ProofCache(VerifiedCache):
    """Wire a verified policy cache to private local storage."""

    def __init__(self, root: Path, *, admit: Admission = acquire_snapshot) -> None:
        """Configure without I/O, e.g. ProofCache(private_directory)."""
        self.root = root
        storage = EnvelopeStorage(
            lambda key: _read_envelope(root, key),
            lambda key, data: _write_envelope(root, key, data),
        )
        super().__init__(storage, admit)
