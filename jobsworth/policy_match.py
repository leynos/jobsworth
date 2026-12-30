"""Translate exact finding identities using concrete ecosystem syntax adapters.

The TOML codec calls ``decode_match`` after selecting a ledger record. External
name/version parsers stay here, outside immutable domain construction.
"""

import re
import typing as typ

from packaging.utils import InvalidName, canonicalize_name
from packaging.version import Version
from semantic_version import Version as SemanticVersion

from jobsworth import policy as domain
from jobsworth import policy_values as values
from jobsworth.policy_diagnostics import at as domain_at
from jobsworth.policy_values import InvalidDocumentError


def _npm_name(name: str) -> bool:
    """Preserve legacy spelling, e.g. ``_npm_name('@Owner/Package')`` is true.

    Returns
    -------
    bool
        Whether the name has an exact legacy npm package or scoped identity.
    """
    if name.startswith((".", "_")) or name.lower() in {"node_modules", "favicon.ico"}:
        return False
    pattern = r"(?:@[A-Za-z0-9._~!()*'-]+/)?(?!\.)[A-Za-z0-9._~!()*'-]+"
    return re.fullmatch(pattern, name) is not None


_WINDOWS_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    f"{base}{n}" for base in ("COM", "LPT") for n in range(1, 10)
}


def _go_element(part: str, at: str) -> None:
    """Check one path element, e.g. ``_go_element('Owner', '/')``.

    Raises
    ------
    InvalidDocumentError
        If a module path element is empty, reserved or lexically invalid.
    """
    if not part:
        raise InvalidDocumentError(at, "invalid_name")
    values.matching_text(
        part,
        r"[A-Za-z0-9_~-](?:[A-Za-z0-9._~-]*[A-Za-z0-9_~-])?",
        at,
        code="invalid_name",
    )
    prefix = part.split(".", 1)[0]
    if prefix.upper() in _WINDOWS_NAMES or re.search(r"~[0-9]+$", prefix):
        raise InvalidDocumentError(at, "invalid_name")


def _go_name(name: str, at: str) -> None:
    """Check native spelling, e.g. ``_go_name('gopkg.in/yaml.v2', '/')``."""
    values.matching_text(name, r"[^-].*", at, code="invalid_name")
    for part in name.split("/"):
        _go_element(part, at)
    host = name.split("/", 1)[0]
    if "." in host:
        values.hostname(host, at, code="invalid_name")


def _python_name(name: str) -> bool:
    """Check canonical PyPA spelling, e.g. ``_python_name('friendly-bard')``.

    Returns
    -------
    bool
        Whether valid package spelling already equals its normalized identity.
    """
    try:
        return canonicalize_name(name, validate=True) == name
    except InvalidName:
        return False


def _name(name: str, ecosystem: str, at: str) -> None:
    """Reject noncanonical names, e.g. Cargo ``***`` or Python ``Foo_Bar``.

    Raises
    ------
    InvalidDocumentError
        If the exact name violates its ecosystem's identity grammar.
    """
    match ecosystem:
        case "python" | "pypi":
            valid = _python_name(name)
        case "cargo":
            valid = (
                name[:1].isidentifier()
                and name.translate(str.maketrans("-\u200c\u200d", "___")).isidentifier()
            )
        case "go":
            _go_name(name, at)
            return
        case _:
            valid = _npm_name(name)
    if not valid:
        raise InvalidDocumentError(at, "invalid_name")


def _package_subject(value: object, at: str) -> None:
    """Reject absent package identity with ``_package_subject({}, '/')``."""
    subject = values.table(
        value, {"type", "ecosystem", "name", "source", "versions"}, at=at
    )
    for key in ("ecosystem", "name", "source"):
        values.nonempty_text(subject[key], at + "/" + key)
    versions = values.texts(subject["versions"], at + "/versions")
    ecosystem = typ.cast("str", subject["ecosystem"])
    for version in versions:
        values.matching_text(version, r"[^<>=~^*,\s]+", at + "/versions")
        _exact_version(version, ecosystem, at + "/versions")
    _name(typ.cast("str", subject["name"]), ecosystem, at + "/name")


def _exact_version(version: str, ecosystem: str, at: str) -> None:
    """Reject npm ``1.x`` while preserving the exact prerelease ``1.2.3-x``.

    Raises
    ------
    InvalidDocumentError
        If the ecosystem cannot interpret the value as an exact version.
    """
    if ecosystem not in {"python", "pypi", "cargo", "go", "npm", "pnpm", "bun"}:
        raise InvalidDocumentError(
            at.rsplit("/", 1)[0] + "/ecosystem", "unsupported_ecosystem"
        )
    try:
        if ecosystem in {"python", "pypi"}:
            Version(version)
        else:
            SemanticVersion(version.removeprefix("v") if ecosystem == "go" else version)
    except ValueError as error:
        raise InvalidDocumentError(at, "invalid_version") from error


def _file_subject(value: object, identifier: str, at: str) -> None:
    """Reject absent file identity with ``_file_subject({}, 'checkov:X', '/')``."""
    subject = values.table(value, {"type", "path", "content_digest"}, at=at)
    values.path(subject["path"], at + "/path", is_file=True)
    values.matching_text(
        subject["content_digest"], r"sha256:[0-9a-f]{64}", at + "/content_digest"
    )
    values.matching_text(
        identifier, r"checkov:[A-Za-z0-9_]+", at.rsplit("/", 1)[0] + "/identifier"
    )


def decode_match(value: object, at: str) -> domain.Match:
    """Decode an exact identity, e.g. ``decode_match({}, '/match')`` rejects absence.

    Parameters
    ----------
    value : object
        Decoded TOML value to validate.
    at : str
        JSON pointer for diagnostics.

    Returns
    -------
    domain.Match
        A source-qualified package or complete-file identity with admitted syntax.

    Notes
    -----
    InvalidDocumentError propagates when the subject is incomplete, violates
    its field grammar or fails a domain invariant.
    """
    match = values.table(value, {"identifier", "subject"}, at=at)
    advisory = values.nonempty_text(match["identifier"], at + "/identifier")
    subject_at = at + "/subject"
    subject = values.table(
        match["subject"],
        {"type"},
        {"path", "content_digest", "ecosystem", "name", "source", "versions"},
        subject_at,
    )
    kind = values.choice(subject["type"], {"package", "file"}, subject_at + "/type")
    if kind == "file":
        _file_subject(subject, advisory, subject_at)
    else:
        _package_subject(subject, subject_at)
    with domain_at(at):
        return domain.Match(
            subject_type=kind,
            identifier=advisory,
            path=typ.cast("str", subject.get("path", "")),
            content_digest=typ.cast("str", subject.get("content_digest", "")),
            ecosystem=typ.cast("str", subject.get("ecosystem", "")),
            name=typ.cast("str", subject.get("name", "")),
            source=typ.cast("str", subject.get("source", "")),
            versions=tuple(typ.cast("list[str]", subject.get("versions", []))),
        )
