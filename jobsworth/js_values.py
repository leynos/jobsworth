"""Validate package identities independently of the lock serialization.

Keep the workspace path and name in Owner. Pair each Dependency name and
requested range with a runtime or development Category. Use text to bound
nonempty strings to MAX_TEXT characters. Check relative paths with directory
and names with package. Preserve absent registry evidence in source and
integrity while rejecting invalid declarations.

The js_manifest, js_npm and js_pnpm adapters use these records and checks.
The lock adapters pass validated slots and category values into js_graph.
The js_workspace range checks share the same bounded text rule.
"""

import dataclasses
import enum
import re
from pathlib import PurePosixPath

from jobsworth.js_graph import InventoryError, require


class Category(enum.StrEnum):
    """Distinguish development roots from runtime roots."""

    RUNTIME = "runtime"
    DEVELOPMENT = "development"


@dataclasses.dataclass(frozen=True, slots=True)
class Dependency:
    """One named dependency declaration, for example app at ^1.0.0."""

    name: str
    spec: str
    category: Category


@dataclasses.dataclass(frozen=True, slots=True)
class Owner:
    """One workspace directory and its declared package name."""

    path: str
    name: str | None


MAX_TEXT = 1024


def text(value: object) -> str:
    """Require a bounded nonempty string, for example text("app").

    Parameters
    ----------
    value : object
        Candidate nonempty string within the profile limit.

    Returns
    -------
    str
        The bounded nonempty input.

    Raises
    ------
    InventoryError
        If the supplied value violates the profile.
    """
    if not isinstance(value, str) or not 0 < len(value) <= MAX_TEXT:
        raise InventoryError("malformed")
    return value


def directory(path: str) -> str:
    """Allow safe relative workspace directories, for example apps/web.

    Parameters
    ----------
    path : str
        Repository-relative workspace path with literal segments.

    Returns
    -------
    str
        The unchanged canonical directory.
    """
    require(
        bool(
            re.fullmatch(
                r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*(?:/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*)*",
                text(path),
            )
        ),
        "ownership",
    )
    require("node_modules" not in PurePosixPath(path).parts, "ownership")
    return path


def package(value: object) -> str:
    """Check a canonical package name, for example @team/web.

    Parameters
    ----------
    value : object
        Candidate scoped or unscoped package identifier.

    Returns
    -------
    str
        The canonical name.
    """
    name = text(value)
    require(
        bool(re.fullmatch(r"(?:@[a-z0-9-][a-z0-9._-]*/)?[a-z0-9-][a-z0-9._-]*", name)),
        "unsupported-feature",
    )
    return name


def _optional(raw: object, pattern: str) -> str | None:
    """Distinguish absent metadata from unsupported syntax.

    Returns
    -------
    str | None
        The validated field, or None for absent evidence.

    Raises
    ------
    InventoryError
        If the declaration does not match the admitted format.
    """
    if raw is None:
        return None
    if not isinstance(raw, str) or not re.fullmatch(pattern, raw):
        raise InventoryError("unsupported-feature")
    return raw


def source(raw: object) -> str | None:
    """Accept an exact HTTPS tarball URL without user info or query data.

    Parameters
    ----------
    raw : object
        Optional registry tarball URL.

    Returns
    -------
    str | None
        The original URL or None when absent.
    """
    url = _optional(raw, r"https://[A-Za-z0-9.-]+/[A-Za-z0-9._~@/+-]+")
    if url is not None:
        require(not {"..", "."}.intersection(url.split("/")), "unsupported-feature")
    return url


def integrity(raw: object) -> str | None:
    """Retain single SHA-512 SRI declarations without asserting verification.

    Parameters
    ----------
    raw : object
        Optional SHA-512 integrity declaration.

    Returns
    -------
    str | None
        The integrity declaration or None when absent.
    """
    return _optional(raw, r"sha512-[a-zA-Z0-9+/]{86}==")
