"""Map domain violations to stable document diagnostics at the adapter boundary.

The TOML and match codecs use ``at('/authority')`` around model construction.
Logical fields become schema-owned pointers without copying rejected values.
"""

import contextlib
import dataclasses
import typing as typ

if typ.TYPE_CHECKING:
    import collections.abc as cabc

from jobsworth.policy import PolicyViolationError
from jobsworth.policy_values import InvalidDocumentError

_FIELDS = {"grants": "exceptions", "identifier": "id", "subject_type": "subject/type"}


@dataclasses.dataclass(frozen=True, order=True, slots=True)
class Diagnostic:
    """A static rejection, such as ``Diagnostic(0, '/', 'invalid_toml')``."""

    document: int
    location: str
    code: str


@contextlib.contextmanager
def at(prefix: str) -> cabc.Generator[None]:
    """Attach source provenance, e.g. ``with at('/authority'): Authority(...)``.

    Parameters
    ----------
    prefix : str
        JSON pointer to the enclosing table, prepended to the failing field.

    Yields
    ------
    None
        A construction scope with a schema-owned source prefix.

    Raises
    ------
    InvalidDocumentError
        If a domain invariant fails, preserving its static code.
    """
    try:
        yield
    except PolicyViolationError as error:
        parts = [
            str(part) if isinstance(part, int) else _FIELDS.get(part, part)
            for part in error.field
        ]
        pointer = "/".join((prefix.rstrip("/"), *parts)) or "/"
        raise InvalidDocumentError(pointer, error.code) from error
