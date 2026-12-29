"""Pure structural admission of versioned policy documents.

For example, ``check_documents(['schema_version = true'])`` returns a
schema diagnostic. Validation never authorizes an exception.
"""

import dataclasses
import re
import tomllib
import typing as typ

from jobsworth import policy_values as field_values
from jobsworth.policy_values import InvalidDocumentError


@dataclasses.dataclass(frozen=True, order=True, slots=True)
class Diagnostic:
    """A safe location and static reason within a numbered document.

    For example, ``Diagnostic(0, '/', 'invalid_toml')`` identifies the first
    document without retaining a parser excerpt.
    """

    document: int
    location: str
    code: str


def _scope_array(key: str, value: object, at: str) -> None:
    """Validate one scope dimension using its canonical identity rules.

    For example, ``_scope_array("profiles", ["cargo-locked-v1"], "/")``
    admits a nonempty profile selector.
    """
    selectors = field_values.texts(value, at)
    validator = {
        "target_paths": field_values.path,
        "repositories": field_values.repository,
    }.get(key)
    if validator is None:
        return
    for selector in selectors:
        validator(selector, at)


def _scope(value: object, at: str, *, local: bool) -> None:
    """Admit exact local, global, repository or group scope dimensions.

    For example, ``_scope({"kind": "global"}, "/", local=False)`` admits
    a global scope.

    Raises
    ------
    InvalidDocumentError
        If selector fields disagree with the scope kind.
    """
    scope_table = field_values.table(
        value, {"kind"}, {"target_paths", "profiles", "repositories", "groups"}, at
    )
    kind = field_values.choice(
        scope_table["kind"],
        {"local"} if local else {"global", "repository", "group"},
        at + "/kind",
    )
    required = {
        "local": {"target_paths", "profiles"},
        "global": set(),
        "repository": {"repositories"},
        "group": {"groups"},
    }[kind]
    allowed = required | {"kind", "target_paths", "profiles"}
    if set(scope_table) - allowed or required - set(scope_table):
        raise InvalidDocumentError(at, "invalid_scope")
    for key in sorted(set(scope_table) - {"kind"}):
        _scope_array(key, scope_table[key], at + "/" + key)


QUALIFIED_ID_PARTS = 2


def _withdrawals(ledger: dict[str, object], *, local: bool) -> None:
    """Validate named withdrawal references, for example namespace and grant ID.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    if "withdrawals" not in ledger:
        return
    if not local:
        raise InvalidDocumentError("/withdrawals", "invalid_scope")
    for withdrawal in field_values.texts(ledger["withdrawals"], "/withdrawals"):
        _withdrawal_reference(withdrawal)


def _withdrawal_reference(reference: str) -> None:
    """Admit one qualified withdrawal, such as ``central:GRANT-1``.

    Raises
    ------
    InvalidDocumentError
        If namespace or grant ID cannot identify exactly one record.
    """
    parts = reference.split(":")
    if len(parts) != QUALIFIED_ID_PARTS:
        raise InvalidDocumentError("/withdrawals")
    for part in parts:
        field_values.identifier(part, "/withdrawals")


def _timestamps(record: dict[str, object], at: str) -> None:
    """Validate the three lifecycle timestamp fields without evaluating time.

    For example, ``_timestamps(record, "/exceptions/0")`` checks all three
    timestamp fields of an already shaped record.
    """
    for key in ("created_at", "reviewed_at", "expires_at"):
        field_values.timestamp(record[key], at + "/" + key)


def _metadata(record: dict[str, object], fields: set[str], at: str) -> None:
    """Validate accountable ownership and lifecycle metadata before selectors.

    For example, ``_metadata(record, set(record), "/exceptions/0")`` checks
    metadata after the record shape has been admitted.
    """
    for key in sorted(
        fields - {"scope", "match", "created_at", "reviewed_at", "expires_at"}
    ):
        field_values.nonempty_text(record[key], at + "/" + key)
    field_values.choice(
        record["state"], {"draft", "active", "withdrawn"}, at + "/state"
    )
    field_values.choice(
        record["category"], {"vulnerability", "misconfiguration"}, at + "/category"
    )
    _timestamps(record, at)


def _record(value: object, at: str, *, local: bool) -> str:
    """Admit one complete record and return its unqualified ID.

    For example, ``_record({}, "/", local=True)`` rejects missing metadata.

    Returns
    -------
    str
        The admitted grant ID within its ledger namespace.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    fields = {
        "id",
        "state",
        "category",
        "owner",
        "reviewed_by",
        "issue",
        "rationale",
        "removal_criteria",
        "created_at",
        "reviewed_at",
        "expires_at",
        "scope",
        "match",
    }
    record = field_values.table(value, fields, set(), at)
    _metadata(record, fields, at)
    _scope(record["scope"], at + "/scope", local=local)
    field_values.match(record["match"], at + "/match")
    match = typ.cast("dict[str, object]", record["match"])
    subject = typ.cast("dict[str, object]", match["subject"])
    if (record["category"] == "misconfiguration") != (subject["type"] == "file"):
        raise InvalidDocumentError(at + "/category")
    return field_values.identifier(record["id"], at + "/id")


def _ledger(document: dict[str, object]) -> list[tuple[str, str]]:
    """Validate a ledger and return its qualified identifiers.

    For example, ``_ledger({})`` rejects missing ledger fields.

    Returns
    -------
    list[tuple[str, str]]
        Namespace and grant ID pairs in document order.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    ledger = field_values.table(
        document,
        {"schema_version", "document_type", "namespace", "exceptions"},
        {"withdrawals"},
        "/",
    )
    local = (
        field_values.choice(
            ledger["document_type"],
            {"local-exceptions", "central-exceptions"},
            "/document_type",
        )
        == "local-exceptions"
    )
    namespace = field_values.identifier(ledger["namespace"], "/namespace")
    _withdrawals(ledger, local=local)
    records = ledger["exceptions"]
    if not isinstance(records, list):
        raise InvalidDocumentError("/exceptions", "expected_array")
    ids = []
    for index, value in enumerate(records):
        ids.append((namespace, _record(value, f"/exceptions/{index}", local=local)))
    return ids


def _authority(value: object) -> None:
    """Validate explicit trust mode and immutable pinned authority references.

    For example, ``_authority({"mode": "local-only"})`` admits local mode.

    Raises
    ------
    InvalidDocumentError
        If pinned mode names a mutable ref instead of a full commit ID.
    """
    authority = field_values.table(
        value, {"mode"}, {"repository", "ref", "path"}, "/authority"
    )
    mode = field_values.choice(
        authority["mode"], {"live", "pinned", "local-only"}, "/authority/mode"
    )
    if mode == "local-only":
        field_values.table(authority, {"mode"}, set(), "/authority")
    else:
        field_values.table(
            authority, {"mode", "repository", "ref", "path"}, set(), "/authority"
        )
        field_values.nonempty_text(authority["repository"], "/authority/repository")
        field_values.nonempty_text(authority["ref"], "/authority/ref")
        if (
            mode == "pinned"
            and re.fullmatch(
                r"(?:[0-9a-f]{40}|[0-9a-f]{64})", typ.cast("str", authority["ref"])
            )
            is None
        ):
            raise InvalidDocumentError("/authority/ref", "invalid_commit")
        field_values.path(authority["path"], "/authority/path", is_file=True)


def _target(value: object, at: str) -> str:
    """Validate target files and capabilities, returning its display identifier.

    For example, ``_target({}, "/targets/0")`` rejects a missing inventory.

    Returns
    -------
    str
        The admitted display ID, independently of authorization selectors.
    """
    target = field_values.table(
        value,
        {"id", "path", "inputs", "profile", "required_capabilities"},
        set(),
        at,
    )
    field_values.path(target["path"], at + "/path")
    for path in field_values.texts(target["inputs"], at + "/inputs"):
        field_values.path(path, at + "/inputs", is_file=True)
    field_values.nonempty_text(target["profile"], at + "/profile")
    field_values.texts(target["required_capabilities"], at + "/required_capabilities")
    return field_values.identifier(target["id"], at + "/id")


def _targets(targets: object) -> None:
    """Require a nonempty target inventory and unique display identifiers.

    For example, ``_targets([])`` rejects an empty accepted inventory.

    Raises
    ------
    InvalidDocumentError
        If the inventory is empty, malformed or repeats an identifier.
    """
    if not isinstance(targets, list) or not targets:
        raise InvalidDocumentError("/targets", "empty_selector")
    ids: set[str] = set()
    for index, value in enumerate(targets):
        identifier = _target(value, f"/targets/{index}")
        if identifier in ids:
            raise InvalidDocumentError(f"/targets/{index}/id", "duplicate_id")
        ids.add(identifier)


def _configuration(document: dict[str, object]) -> None:
    """Validate explicit consumer targets without probing their files.

    For example, ``_configuration({})`` rejects a missing configuration.
    """
    config = field_values.table(
        document,
        {"schema_version", "repository", "local_exceptions", "targets", "authority"},
        set(),
        "/",
    )
    field_values.repository(config["repository"], "/repository")
    field_values.path(config["local_exceptions"], "/local_exceptions", is_file=True)
    _authority(config["authority"])
    _targets(config["targets"])


def _admit_ids(ids: list[tuple[str, str]], seen: set[tuple[str, str]]) -> None:
    """Admit a document's identifiers atomically into the validation inventory.

    For example, an identifier already in ``seen`` rejects the document.

    Raises
    ------
    InvalidDocumentError
        If IDs repeat within this ledger or across earlier ledgers.
    """
    identifiers = set(ids)
    if len(identifiers) != len(ids) or identifiers & seen:
        raise InvalidDocumentError("/exceptions", "duplicate_id")
    seen.update(identifiers)


def _document(document: dict[str, object], seen: set[tuple[str, str]]) -> None:
    """Validate document fields and shared identifiers after TOML decoding.

    For example, ``_document({"schema_version": True}, set())`` rejects
    a boolean version.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    if (
        type(document.get("schema_version")) is not int
        or document["schema_version"] != 1
    ):
        raise InvalidDocumentError("/schema_version", "unsupported_schema")
    if "document_type" in document:
        ids = _ledger(document)
        _admit_ids(ids, seen)
    else:
        _configuration(document)


def check_documents(documents: list[str]) -> tuple[Diagnostic, ...]:
    """Return sorted safe diagnostics, for example ``check_documents(['bad ='])``.

    Each ledger's namespace and ID pair must be unique across the invocation.
    A valid document contributes no diagnostic and makes no authorization claim.

    Returns
    -------
    tuple[Diagnostic, ...]
        Sorted diagnostics, or an empty tuple when all documents are valid.
    """
    diagnostics: list[Diagnostic] = []
    seen: set[tuple[str, str]] = set()
    for index, text in enumerate(documents):
        try:
            document = tomllib.loads(text)
            _document(document, seen)
        except tomllib.TOMLDecodeError, RecursionError:
            diagnostics.append(Diagnostic(index, "/", "invalid_toml"))
        except InvalidDocumentError as error:
            diagnostics.append(Diagnostic(index, error.location, error.code))
    return tuple(sorted(diagnostics))
