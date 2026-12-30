"""Define immutable policy records and qualified-ID admission.

The TOML adapter constructs records while checking lexical admission. Constructors
own authority, scope and inventory invariants without document coordinates.
For example, ``admit_ids([('local', 'FIX')], set())`` admits one grant.
"""

import dataclasses
import re
from pathlib import PurePosixPath


class PolicyViolationError(ValueError):
    """Reject a domain invariant using static code and logical field coordinates."""

    def __init__(self, code: str, field: tuple[str | int, ...] = ()) -> None:
        """Describe a violation, e.g. ``PolicyViolationError('invalid_scope')``."""
        super().__init__(code)
        self.code = code
        self.field = field


def _known(value: str, choices: set[str], field: str) -> None:
    """Check vocabulary with ``_known('draft', {'draft'}, 'state')``.

    Raises
    ------
    PolicyViolationError
        If a required text value is outside the domain vocabulary.
    """
    if value not in choices:
        raise PolicyViolationError("unsupported_value", (field,))


@dataclasses.dataclass(frozen=True, slots=True)
class Scope:
    """Exact grant scope, for example ``Scope('global')``."""

    kind: str
    target_paths: tuple[str, ...] = ()
    profiles: tuple[str, ...] = ()
    repositories: tuple[str, ...] = ()
    groups: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Reject scope contradictions, for example a group without members.

        Raises
        ------
        PolicyViolationError
            If the kind and selector dimensions disagree.
        """
        _known(self.kind, {"local", "global", "repository", "group"}, "kind")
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
            raise PolicyViolationError("invalid_scope")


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
        _known(self.subject_type, {"file", "package"}, "subject_type")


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

    def __post_init__(self) -> None:
        """Reject contradictory categories, for example file vulnerabilities.

        Raises
        ------
        PolicyViolationError
            If a category disagrees with its subject.
        """
        _known(self.state, {"draft", "active", "withdrawn"}, "state")
        _known(self.category, {"misconfiguration", "vulnerability"}, "category")
        if (self.category == "misconfiguration") != (self.match.subject_type == "file"):
            raise PolicyViolationError("invalid_field", ("category",))


@dataclasses.dataclass(frozen=True, slots=True)
class Authority:
    """Explicit trust mode, for example ``Authority('local-only')``."""

    mode: str
    repository: str | None = None
    ref: str | None = None
    path: str | None = None

    def __post_init__(self) -> None:
        """Reject incoherent authority, such as a pinned branch ref.

        Raises
        ------
        PolicyViolationError
            If selectors disagree with the mode or a pinned ref is mutable.
        """
        _known(self.mode, {"live", "pinned", "local-only"}, "mode")
        selectors = (self.repository, self.ref, self.path)
        valid, code = (
            (selectors == (None, None, None), "unknown_field")
            if self.mode == "local-only"
            else (all(selectors), "missing_field")
        )
        if not valid:
            raise PolicyViolationError(code)
        match self.mode, self.ref:
            case ("pinned", str() as reference):
                if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", reference) is None:
                    raise PolicyViolationError("invalid_commit", ("ref",))
            case ("pinned", _):
                raise PolicyViolationError("expected_nonempty_text", ("ref",))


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

    def __post_init__(self) -> None:
        """Reject empty or ambiguous inventories, e.g. a repeated target ID.

        Raises
        ------
        PolicyViolationError
            If the admitted target inventory is empty or ambiguous.
        """
        if not self.targets:
            raise PolicyViolationError("empty_selector", ("targets",))
        identifiers: set[str] = set()
        for index, target in enumerate(self.targets):
            if target.identifier in identifiers:
                raise PolicyViolationError(
                    "duplicate_id", ("targets", index, "identifier")
                )
            identifiers.add(target.identifier)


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
        PolicyViolationError
            If scope or withdrawals disagree with ledger authority.
        """
        if self.withdrawals and not self.is_local:
            raise PolicyViolationError("invalid_scope", ("withdrawals",))
        for index, grant in enumerate(self.grants):
            if (grant.scope.kind == "local") != self.is_local:
                raise PolicyViolationError("invalid_scope", ("grants", index, "scope"))

    @property
    def qualified_ids(self) -> tuple[tuple[str, str], ...]:
        """Expose immutable grant identities, e.g. ``(('local', 'FIX'),)``.

        Returns
        -------
        tuple[tuple[str, str], ...]
            Namespace and grant-ID pairs in ledger order for atomic admission.
        """
        return tuple((self.namespace, grant.identifier) for grant in self.grants)


def admit_ids(ids: list[tuple[str, str]], seen: set[tuple[str, str]]) -> None:
    """Atomically admit unique IDs with ``admit_ids([('local', 'FIX')], set())``.

    Raises
    ------
    PolicyViolationError
        If IDs repeat within this ledger or across earlier ledgers.
    """
    identifiers = set(ids)
    if len(identifiers) != len(ids) or identifiers & seen:
        raise PolicyViolationError("duplicate_id", ("grants",))
    seen.update(identifiers)


def admit_document(
    document: Configuration | Ledger, seen: set[tuple[str, str]]
) -> None:
    """Admit typed policy with ``admit_document(ledger, seen)`` extending grant IDs."""
    if isinstance(document, Ledger):
        admit_ids(list(document.qualified_ids), seen)


CHECKOV_RULE = r"checkov:[A-Za-z0-9_]+"


def text_error(value: str) -> str | None:
    """Identify noncanonical text, for example trailing whitespace in a path.

    Returns
    -------
    str | None
        A static reason for rejection, or None for canonical text.
    """
    if not value or value != value.strip():
        return "expected_nonempty_text"
    if re.search(r"[\x00-\x1f\x7f-\x9f]", value):
        return "invalid_text"
    return None


def relative_path(text: str) -> PurePosixPath | None:
    """Check path syntax after text admission, e.g. reject "a/../b".

    Returns
    -------
    PurePosixPath | None
        A relative spelling preserved exactly, or None for an alias.
    """
    canonical = PurePosixPath(text)
    if canonical.as_posix() != text or canonical.is_absolute():
        return None
    if ".." in canonical.parts or "\\" in text:
        return None
    return canonical
