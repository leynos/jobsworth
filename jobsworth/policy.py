"""Immutable policy, e.g. ``admit_ids([('local', 'FIX')], set())``."""

import dataclasses

from jobsworth import policy_values as values
from jobsworth.policy_values import InvalidDocumentError


@dataclasses.dataclass(frozen=True, order=True, slots=True)
class Diagnostic:
    """A static rejection, such as ``Diagnostic(0, '/', 'invalid_toml')``."""

    document: int
    location: str
    code: str


@dataclasses.dataclass(frozen=True, slots=True)
class Scope:
    """Exact grant scope, for example ``Scope('global')``."""

    kind: str
    target_paths: tuple[str, ...] = ()
    profiles: tuple[str, ...] = ()
    repositories: tuple[str, ...] = ()
    groups: tuple[str, ...] = ()
    location: str = "/scope"

    def __post_init__(self) -> None:
        """Reject scope contradictions, for example a group without members.

        Raises
        ------
        InvalidDocumentError
            If the kind and selector dimensions disagree.
        """
        values.choice(
            self.kind,
            {"local", "global", "repository", "group"},
            self.location + "/kind",
        )
        required = {
            "local": bool(self.target_paths and self.profiles),
            "global": True,
            "repository": bool(self.repositories),
            "group": bool(self.groups),
        }
        forbidden = {
            "local": self.repositories + self.groups,
            "global": self.repositories + self.groups,
            "repository": self.groups,
            "group": self.repositories,
        }
        if not required[self.kind] or forbidden[self.kind]:
            raise InvalidDocumentError(self.location, "invalid_scope")


@dataclasses.dataclass(frozen=True, slots=True)
class Match:
    """Exact source-qualified package or unchanged-file identity."""

    subject_type: str
    identifier: str
    ecosystem: str = ""
    name: str = ""
    source: str = ""
    versions: tuple[str, ...] = ()
    path: str = ""
    content_digest: str = ""

    def __post_init__(self) -> None:
        """Reject unknown subjects, such as ``Match('unknown', 'CVE-1')``."""
        values.choice(self.subject_type, {"file", "package"}, "/match/subject/type")


@dataclasses.dataclass(frozen=True, slots=True)
class Grant:
    """Accountable metadata and exact selectors for a single grant."""

    identifier: str
    state: str
    category: str
    owner: str
    reviewed_by: str
    issue: str
    rationale: str
    removal_criteria: str
    created_at: str
    reviewed_at: str
    expires_at: str
    scope: Scope
    match: Match
    location: str

    def __post_init__(self) -> None:
        """Reject contradictory categories, for example file vulnerabilities.

        Raises
        ------
        InvalidDocumentError
            If a category disagrees with its subject.
        """
        values.choice(
            self.state, {"draft", "active", "withdrawn"}, self.location + "/state"
        )
        values.choice(
            self.category,
            {"misconfiguration", "vulnerability"},
            self.location + "/category",
        )
        if (self.category == "misconfiguration") != (self.match.subject_type == "file"):
            raise InvalidDocumentError(self.location + "/category")


@dataclasses.dataclass(frozen=True, slots=True)
class Authority:
    """Explicit trust mode, for example ``Authority('local-only')``."""

    mode: str
    repository: str = ""
    ref: str = ""
    path: str = ""

    def __post_init__(self) -> None:
        """Reject unknown modes before any Git lookup can occur."""
        values.choice(self.mode, {"live", "pinned", "local-only"}, "/authority/mode")


@dataclasses.dataclass(frozen=True, slots=True)
class Target:
    """An accepted inventory root with explicit inputs and capabilities."""

    identifier: str
    path: str
    inputs: tuple[str, ...]
    profile: str
    required_capabilities: tuple[str, ...]


@dataclasses.dataclass(frozen=True, slots=True)
class Configuration:
    """Repository identity, authority and an immutable target inventory."""

    repository: str
    local_exceptions: str
    authority: Authority
    targets: tuple[Target, ...]


@dataclasses.dataclass(frozen=True, slots=True)
class Ledger:
    """Namespaced grants and named withdrawals within one authority layer."""

    namespace: str
    is_local: bool
    grants: tuple[Grant, ...]
    withdrawals: tuple[str, ...]

    def __post_init__(self) -> None:
        """Reject local-only authority inside central policy.

        For example, central ledgers cannot withdraw another grant.

        Raises
        ------
        InvalidDocumentError
            If scope or withdrawals disagree with ledger authority.
        """
        if self.withdrawals and not self.is_local:
            raise InvalidDocumentError("/withdrawals", "invalid_scope")
        for grant in self.grants:
            if (grant.scope.kind == "local") != self.is_local:
                raise InvalidDocumentError(grant.location + "/scope", "invalid_scope")


def admit_ids(ids: list[tuple[str, str]], seen: set[tuple[str, str]]) -> None:
    """Atomically admit unique IDs with ``admit_ids([("local", "FIX")], set())``.

    Raises
    ------
    InvalidDocumentError
        If IDs repeat within this ledger or across earlier ledgers.
    """
    identifiers = set(ids)
    if len(identifiers) != len(ids) or identifiers & seen:
        raise InvalidDocumentError("/exceptions", "duplicate_id")
    seen.update(identifiers)


def admit_document(
    document: Configuration | Ledger, seen: set[tuple[str, str]]
) -> None:
    """Admit typed policy with ``admit_document(ledger, seen)`` extending grant IDs."""
    if isinstance(document, Ledger):
        admit_ids(
            [(document.namespace, grant.identifier) for grant in document.grants], seen
        )
