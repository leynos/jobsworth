"""Validate text, selector, timestamp and path primitives without I/O.

The TOML and match codecs apply these contracts during lexical admission.
For example, ``nonempty_text("local", "/")`` admits a namespace string.
"""

import datetime as dt
import re
import typing as typ
from pathlib import PurePosixPath


class InvalidDocumentError(ValueError):
    """Signal one structural rejection without retaining untrusted values."""

    def __init__(self, location: str, code: str = "invalid_field") -> None:
        """Build a rejection, for example ``InvalidDocumentError('/field')``."""
        super().__init__(code)
        self.location = location
        self.code = code


def table(
    value: object,
    required: set[str],
    optional: set[str] | frozenset[str] = frozenset(),
    at: str = "/",
) -> dict[str, object]:
    """Check a closed table, for example ``table({}, set(), set(), '/')``.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    required : set[str]
        Keys that must be present.
    optional : set[str] | frozenset[str]
        Additional permitted keys.
    at : str
        JSON pointer for diagnostics.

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

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    at : str
        JSON pointer for diagnostics.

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
    """Reject controls and blank or untrimmed text, e.g. ``' local'``.

    Returns
    -------
    str

    Raises
    ------
    InvalidDocumentError
    """
    if not value or value != value.strip():
        raise InvalidDocumentError(at, "expected_nonempty_text")
    if re.search(r"[\x00-\x1f\x7f-\x9f]", value):
        raise InvalidDocumentError(at, "invalid_text")
    return value


def choice(value: object, choices: set[str], at: str) -> str:
    """Admit a known value, for example ``choice('draft', {'draft'}, '/')``.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    choices : set[str]
        Permitted literal values.
    at : str
        JSON pointer for diagnostics.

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

    Parameters
    ----------
    value : object
        Selector array supplied by the ledger.
    at : str
        Pointer shared by the array and its elements.

    Returns
    -------
    list[str]
        The nonempty array of validated text selectors.

    Raises
    ------
    InvalidDocumentError
        If the array is absent, empty or contains invalid text.
    """
    if not isinstance(value, list) or not value:
        raise InvalidDocumentError(at, "empty_selector")
    return [nonempty_text(item, at) for item in value]


IDENTIFIER_PATTERN = r"[A-Za-z0-9][A-Za-z0-9_.-]*"


def identifier(value: object, at: str) -> str:
    """Admit a qualified-ID component, for example ``identifier('local', '/')``.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    at : str
        JSON pointer for diagnostics.

    Returns
    -------
    str
        The validated namespace or grant identifier component.

    Notes
    -----
    The text validator propagates InvalidDocumentError for noncanonical text
    or an invalid identifier component.
    """
    return matching_text(value, IDENTIFIER_PATTERN, at)


def repository(value: object, at: str) -> None:
    """Require canonical repository identity, for example github.com/owner/repo.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    at : str
        JSON pointer for diagnostics.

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
    hostname(text.split("/", 1)[0], at)


def hostname(value: object, at: str, *, code: str = "invalid_repository") -> None:
    """Admit DNS label and total lengths with ``hostname('github.com', '/')``.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    at : str
        JSON pointer for diagnostics.
    code : str
        Diagnostic code for an invalid value.

    Notes
    -----
    Invalid DNS labels or lengths propagate ``InvalidDocumentError`` from
    ``matching_text`` with the supplied diagnostic code.
    """
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    matching_text(value, rf"(?=.{{1,253}}\Z){label}(?:\.{label})*", at, code=code)


def path(value: object, at: str, *, is_file: bool = False) -> None:
    """Admit a canonical relative path, for example ``path('.', '/')``.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    at : str
        JSON pointer for diagnostics.
    is_file : bool
        Whether to require a file path instead of a target root.

    Raises
    ------
    InvalidDocumentError
        If a field violates its structural contract.
    """
    canonical = _relative_path(value, at)
    if is_file and not canonical.parts:
        raise InvalidDocumentError(at, "invalid_path")


def _relative_path(value: object, at: str) -> PurePosixPath:
    """Admit ``"src/x"`` via ``_relative_path("src/x", "/")`` without I/O.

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


def timestamp(value: object, at: str) -> dt.datetime:
    """Admit instants with ``timestamp('2026-01-01T00:00:00Z', '/')``.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    at : str
        JSON pointer for diagnostics.

    Returns
    -------
    dt.datetime
        The exact UTC instant.

    Raises
    ------
    InvalidDocumentError
        The wire value is malformed or cannot be represented in UTC.
    """
    pattern = (
        r"\d{4}-\d{2}-\d{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.\d{1,6})?"
        r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
    )
    text = matching_text(value, pattern, at, code="invalid_timestamp")
    try:
        instant = dt.datetime.fromisoformat(text)
    except ValueError as error:
        raise InvalidDocumentError(at, "invalid_timestamp") from error
    try:
        return instant.astimezone(dt.UTC)
    except (OverflowError, ValueError) as error:
        raise InvalidDocumentError(at, "invalid_timestamp") from error


def matching_text(
    value: object, expression: str, at: str, *, code: str = "invalid_field"
) -> str:
    """Return ``"4"`` from ``matching_text("4", r"[0-9]", "/")``, for example.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    expression : str
        Regular expression for the entire value.
    at : str
        JSON pointer for diagnostics.
    code : str
        Diagnostic code for an invalid value.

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
