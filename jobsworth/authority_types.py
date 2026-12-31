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


type IndexContents = tuple[
    str, tuple[str, ...], tuple[tuple[str, tuple[str, ...]], ...]
]


@dataclasses.dataclass(frozen=True, slots=True)
class AuthorityIndex:
    """Admitted index values with explicitly configured central guardrails."""

    namespace: str
    exception_files: tuple[str, ...]
    groups: tuple[tuple[str, tuple[str, ...]], ...]
    allow_local_exceptions: bool
    max_exception_days: int
    max_local_exception_days: int

    def __post_init__(self) -> None:
        """Normalize group order after checking every index invariant."""
        _, _, groups = self.validated_contents()
        object.__setattr__(self, "groups", groups)

    def validated_contents(self) -> IndexContents:
        """Check the complete index and freeze the facts needed for collection.

        Returns
        -------
        IndexContents
            Namespace, ledger paths in declaration order and canonical groups.

        Raises
        ------
        AuthorityError
            For example, a duplicate ledger path cannot identify two ledgers.
        """
        try:
            fields.identifier(self.namespace, "/namespace")
            self._validate_guardrails()
            _validate_files(self.exception_files)
            return self.namespace, self.exception_files, _ordered_groups(self.groups)
        except fields.InvalidDocumentError:
            raise AuthorityError("invalid-index") from None

    def _validate_guardrails(self) -> None:
        """Check both lifetime ceilings independently of local permission.

        Raises
        ------
        AuthorityError
            For example, Boolean true cannot stand for a one-day ceiling.
        """
        if type(self.allow_local_exceptions) is not bool:
            raise AuthorityError("guardrail-type")
        for days in (self.max_exception_days, self.max_local_exception_days):
            if type(days) is not int or days <= 0:
                raise AuthorityError("guardrail-lifetime")


def _require_sequence(values: tuple[str, ...]) -> None:
    """Require a non-empty immutable sequence for paths and members.

    Raises
    ------
    AuthorityError
        For example, a mutable list could change during collection.
    """
    if type(values) is not tuple or not values:
        raise AuthorityError("invalid-index")


def _require_unique(values: tuple[str, ...], code: str) -> None:
    """Check uniqueness only after all entries have been admitted as strings.

    Raises
    ------
    AuthorityError
        For example, repeated paths retain the duplicate-path diagnostic.
    """
    if len(set(values)) != len(values):
        raise AuthorityError(code)


def _validate_files(paths: tuple[str, ...]) -> None:
    """Bound the declared ledger sequence before any object reads.

    Raises
    ------
    AuthorityError
        For example, two entries cannot name the same ledger.
    """
    _require_sequence(paths)
    if len(paths) > MAX_LEDGERS:
        raise AuthorityError("index-files")
    for path in paths:
        fields.nonempty_text(path, "/exception_files")
        if not canonical_path(path):
            raise AuthorityError("index-path")
    _require_unique(paths, "duplicate-path")


def _ordered_members(members: tuple[str, ...]) -> tuple[str, ...]:
    """Admit exact repository identities, for example github.com/example/repo.

    Returns
    -------
    tuple[str, ...]
        Sorted unique members.

    Raises
    ------
    AuthorityError
        The collection is empty, mutable, duplicated or contains a Git suffix.
    """
    _require_sequence(members)
    for member in members:
        fields.repository(member, "/groups")
        if member.endswith(".git"):
            raise AuthorityError("group-members")
    _require_unique(members, "group-members")
    return tuple(sorted(members))


def _group_pair(pair: tuple[str, tuple[str, ...]]) -> tuple[str, tuple[str, ...]]:
    """Check a typed group declaration before unpacking it.

    Returns
    -------
    tuple[str, tuple[str, ...]]
        A group name and its declared members.

    Raises
    ------
    AuthorityError
        For example, a missing member sequence leaves an incomplete pair.
    """
    pair_size = 2
    if type(pair) is not tuple or len(pair) != pair_size:
        raise AuthorityError("index-groups")
    name, members = pair
    fields.identifier(name, "/groups")
    return name, members


def _ordered_groups(
    groups: tuple[tuple[str, tuple[str, ...]], ...],
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Normalize membership without changing ledger declaration order.

    Returns
    -------
    tuple[tuple[str, tuple[str, ...]], ...]
        Canonical groups, including the empty tuple for no groups.

    Raises
    ------
    AuthorityError
        A group entry is malformed or repeats an earlier identifier.
    """
    if type(groups) is not tuple:
        raise AuthorityError("index-groups")
    admitted: dict[str, tuple[str, ...]] = {}
    for pair in groups:
        name, members = _group_pair(pair)
        if name in admitted:
            raise AuthorityError("index-groups")
        admitted[name] = _ordered_members(members)
    return tuple(sorted(admitted.items()))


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
            Immutable index with bounded distinct canonical ledger paths,
            exact group identities and positive lifetime caps. The transaction
            rechecks these invariants before reading any ledger.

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
