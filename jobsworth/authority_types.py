"""Share immutable evidence, safety limits and the AuthorityObjects port.

The port defines the commit resolution and object reads needed by acquisition;
LocalGitAuthority implements it. PolicyDocument retains original bytes and
shares their digest identity with the transaction and its consumers.
"""

import dataclasses
import hashlib
import typing as typ

from jobsworth import policy_values as fields

if typ.TYPE_CHECKING:
    from jobsworth.policy import Ledger

OBJECT_LIMIT = 1024 * 1024
TOTAL_LIMIT = 8 * OBJECT_LIMIT
MAX_LEDGERS = 128
MAX_PATH_BYTES = 4096


class AuthorityError(ValueError):
    """Report a static code with an optional zero-based document position."""

    document: int | None = None


class AuthorityObjects(typ.Protocol):
    """Supply immutable Git objects to the pure snapshot transaction."""

    def resolve(self, ref: str) -> str:
        """Resolve a reference exactly once to a full commit object ID."""
        ...

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read a regular blob after enforcing its byte limit before capture."""
        ...


@dataclasses.dataclass(frozen=True, slots=True)
class AuthorityIndex:
    """Admitted index values with explicitly configured central guardrails."""

    namespace: str
    exception_files: tuple[str, ...]
    groups: tuple[tuple[str, tuple[str, ...]], ...]
    allow_local_exceptions: bool
    max_exception_days: int
    max_local_exception_days: int


class AuthorityDocumentDecoder(typ.Protocol):
    """Admit original bytes once per acquisition into immutable policy values."""

    def decode_index(self, content: bytes) -> AuthorityIndex:
        """Decode an index, for example original bytes from index.toml."""
        ...

    def decode_ledger(self, content: bytes) -> Ledger:
        """Decode a ledger, for example original bytes from grants.toml."""
        ...


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyDocument:
    """Preserve one original policy document and its reproducible digest."""

    path: str
    content: bytes

    @property
    def digest(self) -> str:
        """The SHA-256 identity of unchanged bytes, including terminators."""
        return "sha256:" + hashlib.sha256(self.content).hexdigest()


@dataclasses.dataclass(frozen=True, slots=True)
class AuthoritySnapshot:
    """Publish a complete validated policy transaction as one immutable value."""

    commit: str
    documents: tuple[PolicyDocument, ...]
    groups: tuple[tuple[str, tuple[str, ...]], ...]


def canonical_path(path: str) -> bool:
    """Accept only canonical relative Git paths, for example ``policy/a.toml``.

    Returns
    -------
    bool
    """
    try:
        fields.path(path, "/", is_file=True)
        return len(path.encode("utf-8")) <= MAX_PATH_BYTES
    except fields.InvalidDocumentError, UnicodeEncodeError:
        return False
