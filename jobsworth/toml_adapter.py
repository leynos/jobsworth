"""Decode and structurally admit versioned policy documents.

For example, ``check_documents(['schema_version = true'])`` returns a static
schema diagnostic without retaining parser excerpts or untrusted values.
"""

import tomllib
import typing as typ

from jobsworth import policy as domain
from jobsworth import policy_values as field_values
from jobsworth.policy_diagnostics import Diagnostic
from jobsworth.policy_diagnostics import at as domain_at
from jobsworth.policy_match import decode_match
from jobsworth.policy_values import InvalidDocumentError


def _scope_array(key: str, table: dict[str, object], at: str) -> tuple[str, ...]:
    """Return validated selectors, e.g. ``_scope_array('profiles', {}, '/')``.

    Returns
    -------
    tuple[str, ...]
        The validated selectors, or an empty tuple when the field is absent.
    """
    if key not in table:
        return ()
    selectors = field_values.texts(table[key], at)
    validator = {
        "target_paths": field_values.path,
        "repositories": field_values.repository,
    }.get(key)
    if validator is not None:
        for selector in selectors:
            validator(selector, at)
    return tuple(selectors)


def _scope(value: object, at: str) -> domain.Scope:
    """Decode a closed scope, e.g. ``_scope({'kind': 'global'}, '/')``.

    Returns
    -------
    domain.Scope
        The immutable scope after lexical and shape validation.
    """
    scope_table = field_values.table(
        value, {"kind"}, {"target_paths", "profiles", "repositories", "groups"}, at
    )
    kind = field_values.nonempty_text(scope_table["kind"], at + "/kind")
    with domain_at(at):
        return domain.Scope(
            kind=kind,
            target_paths=_scope_array(
                "target_paths", scope_table, at + "/target_paths"
            ),
            profiles=_scope_array("profiles", scope_table, at + "/profiles"),
            repositories=_scope_array(
                "repositories", scope_table, at + "/repositories"
            ),
            groups=_scope_array("groups", scope_table, at + "/groups"),
        )


def _withdrawals(ledger: dict[str, object]) -> tuple[str, ...]:
    """Decode optional local withdrawals, e.g. ``_withdrawals({})``.

    Returns
    -------
    tuple[str, ...]
        Validated qualified references in document order.

    Raises
    ------
    InvalidDocumentError
        If a reference is malformed.
    """
    if "withdrawals" not in ledger:
        return ()
    references = field_values.texts(ledger["withdrawals"], "/withdrawals")
    for reference in references:
        namespace, separator, identifier = reference.partition(":")
        if not separator:
            raise InvalidDocumentError("/withdrawals")
        for part in (namespace, identifier):
            field_values.identifier(part, "/withdrawals")
    return tuple(references)


def _metadata(record: dict[str, object], fields: set[str], at: str) -> None:
    """Validate metadata, e.g. ``_metadata(record, set(record), '/exceptions/0')``."""
    for key in sorted(
        fields - {"scope", "match", "created_at", "reviewed_at", "expires_at"}
    ):
        field_values.nonempty_text(record[key], at + "/" + key)
    for key in ("created_at", "reviewed_at", "expires_at"):
        field_values.timestamp(record[key], at + "/" + key)


def _record(value: object, at: str) -> domain.Grant:
    """Decode one grant, e.g. ``_record({}, '/')`` rejects missing metadata.

    Returns
    -------
    domain.Grant
        An immutable grant with its source-qualified match and exact scope.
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
    record = field_values.table(value, fields, at=at)
    _metadata(record, fields, at)
    with domain_at(at):
        return domain.Grant(
            identifier=field_values.identifier(record["id"], at + "/id"),
            state=typ.cast("str", record["state"]),
            category=typ.cast("str", record["category"]),
            owner=typ.cast("str", record["owner"]),
            reviewed_by=typ.cast("str", record["reviewed_by"]),
            issue=typ.cast("str", record["issue"]),
            rationale=typ.cast("str", record["rationale"]),
            removal_criteria=typ.cast("str", record["removal_criteria"]),
            created_at=typ.cast("str", record["created_at"]),
            reviewed_at=typ.cast("str", record["reviewed_at"]),
            expires_at=typ.cast("str", record["expires_at"]),
            scope=_scope(record["scope"], at + "/scope"),
            match=decode_match(record["match"], at + "/match"),
        )


def _ledger(document: dict[str, object]) -> domain.Ledger:
    """Decode a namespaced ledger, e.g. ``_ledger({})`` rejects missing schema.

    Returns
    -------
    domain.Ledger
        An immutable ledger containing decoded grants and withdrawals.

    Raises
    ------
    InvalidDocumentError
        If the document violates its structural contract.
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
    withdrawals = _withdrawals(ledger)
    records = ledger["exceptions"]
    if not isinstance(records, list):
        raise InvalidDocumentError("/exceptions", "expected_array")
    grants = tuple(
        _record(value, f"/exceptions/{index}") for index, value in enumerate(records)
    )
    with domain_at("/"):
        return domain.Ledger(namespace, local, grants, withdrawals)


def _authority(value: object) -> domain.Authority:
    """Decode authority, e.g. ``_authority({'mode': 'local-only'})`` admits local mode.

    Returns
    -------
    domain.Authority
        The immutable authority configuration after path and ref validation.

    """
    authority = field_values.table(
        value, {"mode"}, {"repository", "ref", "path"}, "/authority"
    )
    mode = field_values.nonempty_text(authority["mode"], "/authority/mode")
    with domain_at("/authority"):
        model = domain.Authority(
            mode=mode,
            repository=typ.cast("str | None", authority.get("repository")),
            ref=typ.cast("str | None", authority.get("ref")),
            path=typ.cast("str | None", authority.get("path")),
        )
    for key, text in authority.items():
        field_values.nonempty_text(text, "/authority/" + key)
    if "path" in authority:
        field_values.path(authority["path"], "/authority/path", is_file=True)
    return model


def _target(value: object, at: str) -> domain.Target:
    """Decode one target, e.g. ``_target({}, '/targets/0')`` rejects missing inventory.

    Returns
    -------
    domain.Target
        The admitted target whose display ID is not an authorization selector.
    """
    target = field_values.table(
        value, {"id", "path", "inputs", "profile", "required_capabilities"}, at=at
    )
    path = typ.cast("str", target["path"])
    field_values.path(path, at + "/path")
    inputs = field_values.texts(target["inputs"], at + "/inputs")
    for input_path in inputs:
        field_values.path(input_path, at + "/inputs", is_file=True)
    profile = field_values.nonempty_text(target["profile"], at + "/profile")
    capabilities = field_values.texts(
        target["required_capabilities"], at + "/required_capabilities"
    )
    return domain.Target(
        field_values.identifier(target["id"], at + "/id"),
        path,
        tuple(inputs),
        profile,
        tuple(capabilities),
    )


def _targets(value: object) -> tuple[domain.Target, ...]:
    """Decode nonempty unique targets, e.g. ``_targets([])`` rejects emptiness.

    Returns
    -------
    tuple[domain.Target, ...]
        Admitted targets in document order.

    Raises
    ------
    InvalidDocumentError
        If the document violates its structural contract.
    """
    if not isinstance(value, list):
        raise InvalidDocumentError("/targets", "empty_selector")
    return tuple(_target(item, f"/targets/{index}") for index, item in enumerate(value))


def _configuration(document: dict[str, object]) -> domain.Configuration:
    """Decode configuration, e.g. ``_configuration({})`` rejects missing fields.

    Returns
    -------
    domain.Configuration
        The immutable repository, authority and target inventory.
    """
    config = field_values.table(
        document,
        {"schema_version", "repository", "local_exceptions", "targets", "authority"},
    )
    repository = typ.cast("str", config["repository"])
    field_values.repository(repository, "/repository")
    local_exceptions = typ.cast("str", config["local_exceptions"])
    field_values.path(local_exceptions, "/local_exceptions", is_file=True)
    with domain_at("/"):
        return domain.Configuration(
            repository,
            local_exceptions,
            _authority(config["authority"]),
            _targets(config["targets"]),
        )


def _decode(text: str) -> dict[str, object]:
    """Decode TOML, e.g. ``_decode('x = 1')`` returns a root mapping.

    Returns
    -------
    dict[str, object]
        The decoded root mapping.

    Raises
    ------
    InvalidDocumentError
        If parsing fails, including an oversized integer conversion.
    """
    try:
        return typ.cast("dict[str, object]", tomllib.loads(text))
    except (ValueError, RecursionError) as error:
        raise InvalidDocumentError("/", "invalid_toml") from error


def decode_document(text: str) -> domain.Configuration | domain.Ledger:
    """Decode TOML; ``schema_version = true`` raises a static schema error.

    Parameters
    ----------
    text : str
        TOML source for one configuration or ledger.

    Returns
    -------
    domain.Configuration | domain.Ledger
        The structurally admitted configuration or ledger.

    Raises
    ------
    InvalidDocumentError
        If TOML syntax or the document schema is invalid.
    """
    document = _decode(text)
    if (
        type(document.get("schema_version")) is not int
        or document["schema_version"] != 1
    ):
        raise InvalidDocumentError("/schema_version", "unsupported_schema")
    admitted = (
        _ledger(document) if "document_type" in document else _configuration(document)
    )
    with domain_at("/"):
        domain.admit_document(admitted, set())
    return admitted


def check_documents(documents: list[str]) -> tuple[Diagnostic, ...]:
    """Return sorted diagnostics, e.g. ``check_documents(['bad ='])``.

    Parameters
    ----------
    documents : list[str]
        TOML sources in diagnostic document order.

    Returns
    -------
    tuple[Diagnostic, ...]
        Sorted diagnostics, or empty when every document is valid.
    """
    diagnostics: list[Diagnostic] = []
    seen: set[tuple[str, str]] = set()
    for index, text in enumerate(documents):
        try:
            with domain_at("/"):
                domain.admit_document(decode_document(text), seen)
        except InvalidDocumentError as error:
            diagnostics.append(Diagnostic(index, error.location, error.code))
    return tuple(sorted(diagnostics))
