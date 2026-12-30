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
        """Resolve a reference exactly once to a full commit object ID.

        Parameters
        ----------
        ref : str
            Branch name, explicit ref, HEAD or full commit identifier.

        Returns
        -------
        str
            Full identifier of the immutable commit.

        Raises
        ------
        AuthorityError
            The ref is invalid, unavailable or does not resolve to a commit.
        """
        ...

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read a regular blob after enforcing its byte limit before capture.

        Parameters
        ----------
        commit : str
            Full commit identifier fixed by the initial resolution.
        path : str
            Canonical repository-relative regular file name.
        limit : int
            Maximum byte count, inclusive. Zero permits only empty content.

        Returns
        -------
        bytes
            Original bytes without newline conversion.

        Raises
        ------
        AuthorityError
            The request is invalid or the bounded regular blob is unavailable.
        """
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
        """Decode an index, for example original bytes from index.toml.

        Parameters
        ----------
        content : bytes
            Original bytes of the selected index at the resolved commit.

        Returns
        -------
        AuthorityIndex
            Immutable index after structural admission.

        Raises
        ------
        AuthorityError
            The index cannot be decoded or violates its document schema.
        """
        ...

    def decode_ledger(self, content: bytes) -> Ledger:
        """Decode a ledger, for example original bytes from grants.toml.

        Parameters
        ----------
        content : bytes
            Original bytes of the selected ledger at the resolved commit.

        Returns
        -------
        Ledger
            Immutable ledger after structural admission.

        Raises
        ------
        AuthorityError
            The ledger cannot be decoded or violates its document schema.
        """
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

    Parameters
    ----------
    path : str
        Candidate file path relative to the repository root.

    Returns
    -------
    bool
        Whether the path is canonical and fits the UTF-8 byte limit.
    """
    try:
        fields.path(path, "/", is_file=True)
        return len(path.encode("utf-8")) <= MAX_PATH_BYTES
    except fields.InvalidDocumentError, UnicodeEncodeError:
        return False
