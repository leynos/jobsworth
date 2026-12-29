"""Policy field validation, independent of adapters.

For example, ``nonempty_text("local", "/namespace")`` admits a namespace string.
"""

import datetime as dt
import re
import typing as typ
import unicodedata
from pathlib import PurePosixPath


class InvalidDocumentError(ValueError):
    """Signal one structural rejection without retaining untrusted values."""

    def __init__(self, location: str, code: str = "invalid_field") -> None:
        """Build a rejection, for example ``InvalidDocumentError('/field')``."""
        super().__init__(code)
        self.location = location
        self.code = code


def table(
    value: object, required: set[str], optional: set[str], at: str
) -> dict[str, object]:
    """Check a closed table, for example ``table({}, set(), set(), '/')``.

    Returns
    -------
    dict[str, object]
        The closed table with all required fields.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    if not isinstance(value, dict):
        raise InvalidDocumentError(at, "expected_table")
    table = typ.cast("dict[str, object]", value)
    if set(table) - required - optional:
        raise InvalidDocumentError(at, "unknown_field")
    if required - set(table):
        raise InvalidDocumentError(at, "missing_field")
    return table


def nonempty_text(value: object, at: str) -> str:
    """Admit nonempty text, for example ``nonempty_text('local', '/')``.

    Returns
    -------
    str
        The original nonempty text without control characters.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    if not isinstance(value, str):
        raise InvalidDocumentError(at, "expected_nonempty_text")
    return _canonical_text(value, at)


def _canonical_text(value: str, at: str) -> str:
    """Reject blank, padded or control-bearing text before selector matching.

    For example, ``_canonical_text("local", "/")`` returns ``"local"``.

    Returns
    -------
    str
        The unchanged text satisfying canonical selector syntax.

    Raises
    ------
    InvalidDocumentError
        If whitespace or control characters make the selector ambiguous.
    """
    if not value or value != value.strip():
        raise InvalidDocumentError(at, "expected_nonempty_text")
    if any(unicodedata.category(char) == "Cc" for char in value):
        raise InvalidDocumentError(at, "invalid_text")
    return value


def choice(value: object, choices: set[str], at: str) -> str:
    """Admit a known value, for example ``choice('draft', {'draft'}, '/')``.

    Returns
    -------
    str
        The admitted member of the permitted vocabulary.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    text = nonempty_text(value, at)
    if text not in choices:
        raise InvalidDocumentError(at, "unsupported_value")
    return text


def texts(value: object, at: str) -> list[str]:
    """Admit nonempty text arrays, for example ``texts(['.'], '/')``.

    Returns
    -------
    list[str]
        The nonempty array of validated text selectors.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    if not isinstance(value, list) or not value:
        raise InvalidDocumentError(at, "empty_selector")
    return [nonempty_text(item, at) for item in value]


def identifier(value: object, at: str) -> str:
    """Admit a qualified-ID component, for example ``identifier('local', '/')``.

    Returns
    -------
    str
        The validated namespace or grant identifier component.
    """
    return matching_text(value, r"[A-Za-z0-9][A-Za-z0-9_.-]*", at)


def repository(value: object, at: str) -> None:
    """Require canonical repository identity, for example github.com/owner/repo.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    text = matching_text(
        value,
        r"[a-z0-9.-]+/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
        at,
        code="invalid_repository",
    )
    if any(part in {".", ".."} for part in text.split("/")):
        raise InvalidDocumentError(at, "invalid_repository")


def path(value: object, at: str, *, is_file: bool = False) -> None:
    """Admit a canonical relative path, for example ``path('.', '/')``.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    canonical = _relative_path(value, at)
    if is_file and not canonical.parts:
        raise InvalidDocumentError(at, "invalid_path")


def _relative_path(value: object, at: str) -> PurePosixPath:
    """Convert canonical relative text to a path without touching the filesystem.

    For example, ``_relative_path("src/config.toml", "/")`` preserves its parts.

    Returns
    -------
    PurePosixPath
        The admitted relative path, including ``.`` for a target root.

    Raises
    ------
    InvalidDocumentError
        If normalization changes the text or it contains parent traversal.
    """
    text = nonempty_text(value, at)
    canonical = PurePosixPath(text)
    if canonical.as_posix() != text or canonical.is_absolute():
        raise InvalidDocumentError(at, "invalid_path")
    if ".." in canonical.parts or "\\" in text:
        raise InvalidDocumentError(at, "invalid_path")
    return canonical


def timestamp(value: object, at: str) -> None:
    """Admit exact offset instants.

    For example, ``timestamp('2026-01-01T00:00:00Z', '/')`` succeeds.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    pattern = (
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?"
        r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
    )
    text = matching_text(value, pattern, at, code="invalid_timestamp")
    try:
        instant = dt.datetime.fromisoformat(text)
    except ValueError as error:
        raise InvalidDocumentError(at, "invalid_timestamp") from error
    try:
        instant.astimezone(dt.UTC)
    except (OverflowError, ValueError) as error:
        raise InvalidDocumentError(at, "invalid_timestamp") from error


def _package_subject(value: object, at: str) -> None:
    """Admit source-qualified package identity and exact version selectors.

    For example, ``_package_subject({}, "/")`` rejects missing identity.
    """
    subject = table(
        value, {"type", "ecosystem", "name", "source", "versions"}, set(), at
    )
    for key in ("ecosystem", "name", "source"):
        nonempty_text(subject[key], at + "/" + key)
    versions = texts(subject["versions"], at + "/versions")
    for version in versions:
        matching_text(version, r"[^<>=~^*,\s]+", at + "/versions")


def _file_subject(value: object, identifier: str, at: str) -> None:
    """Admit an exact file path, whole-file digest and qualified Checkov rule.

    For example, ``_file_subject({}, "checkov:CKV_GHA_2", "/")`` rejects
    a missing file digest.
    """
    subject = table(value, {"type", "path", "content_digest"}, set(), at)
    path(subject["path"], at + "/path", is_file=True)
    matching_text(
        subject["content_digest"], r"sha256:[0-9a-f]{64}", at + "/content_digest"
    )
    matching_text(
        identifier, r"checkov:[A-Za-z0-9_]+", at.rsplit("/", 1)[0] + "/identifier"
    )


def matching_text(
    value: object, expression: str, at: str, *, code: str = "invalid_field"
) -> str:
    """Admit text under one complete lexical grammar.

    For example, ``matching_text("42", r"[0-9]+", "/")`` returns ``"42"``.
    This shared field contract preserves nonempty text and safe error locations.

    Returns
    -------
    str
        The unchanged text matching the entire expression.

    Raises
    ------
    InvalidDocumentError
        If the text fails its field grammar.
    """
    text = nonempty_text(value, at)
    if re.fullmatch(expression, text) is None:
        raise InvalidDocumentError(at, code)
    return text


def match(value: object, at: str) -> None:
    """Admit a file or package match through its distinct identity contract.

    For example, ``match({}, "/")`` rejects an absent finding identity.
    """
    match_table = table(value, {"identifier", "subject"}, set(), at)
    advisory = nonempty_text(match_table["identifier"], at + "/identifier")
    subject = table(
        match_table["subject"],
        {"type"},
        {"path", "content_digest", "ecosystem", "name", "source", "versions"},
        at + "/subject",
    )
    kind = choice(subject["type"], {"package", "file"}, at + "/subject/type")
    if kind == "file":
        _file_subject(subject, advisory, at + "/subject")
    else:
        _package_subject(subject, at + "/subject")
