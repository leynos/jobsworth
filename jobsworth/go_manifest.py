"""Parse bounded, unquoted Go declarations and checksum records.

Convert go.mod requirements, indirect markers and replacements to Coordinate,
Replacement and Manifest values for jobsworth.go_inventory. Index go.sum by
exact module version and record kind. Reuse jobsworth.policy_match._go_name
to keep module spelling consistent with selectors and translate
jobsworth.policy_values.InvalidDocumentError to the parser's path diagnostic.
This parser does not resolve a build list, authenticate sources or verify
archive bytes against checksums.
"""

import base64
import dataclasses as dc
import re
import typing as typ

import semantic_version

from jobsworth.policy_match import _go_name
from jobsworth.policy_values import InvalidDocumentError

if typ.TYPE_CHECKING:
    import collections.abc as cabc

_PAIR = 2
_SUM_COLUMNS = 3
_MAX_BYTES = 1 << 20
_MAX_LINES = 8192
_MAX_WIDTH = 4096
_SHA256_BYTES = 32


@dc.dataclass(frozen=True, slots=True)
class Coordinate:
    """Case-sensitive module or local path with optional exact version."""

    path: str
    version: str | None


@dc.dataclass(frozen=True, slots=True)
class Replacement:
    """A wildcard or version-specific replacement and its destination."""

    old: Coordinate
    new: Coordinate


@dc.dataclass(frozen=True, slots=True)
class Manifest:
    """All admitted declarations including unused replacements."""

    module: str
    go: str
    requirements: tuple[tuple[Coordinate, bool], ...]
    replacements: tuple[Replacement, ...]


def _check(code: str, *, condition: bool) -> None:
    """Reject unsupported inputs, e.g. a duplicated requirement.

    Raises
    ------
    ValueError
        On failure, carrying only the specified diagnostic.
    """
    if not condition:
        raise ValueError(code)


def _lines(data: bytes) -> list[str]:
    """Bound ASCII records, e.g. translate CRLF before parsing.

    Returns
    -------
    list[str]
        Validated input lines.
    """
    _check("input_limit", condition=len(data) <= _MAX_BYTES)
    _check(
        "line_limit",
        condition=data.count(b"\n") + int(not data.endswith(b"\n")) <= _MAX_LINES,
    )
    _check("encoding", condition=re.fullmatch(rb"[\t\r\n -~]*", data) is not None)
    text = data.replace(b"\r\n", b"").find(b"\r")
    _check("encoding", condition=text == -1)
    lines = data.decode("ascii").splitlines()
    _check("width_limit", condition=all(len(line) <= _MAX_WIDTH for line in lines))
    return lines


def _validate_suffix(suffix: str) -> None:
    """Reject noncanonical major suffixes such as v01."""
    if re.fullmatch(r"v[0-9.]+", suffix):
        _check(
            "path", condition=re.fullmatch(r"v(?:[2-9]|[1-9]\d+)", suffix) is not None
        )


def _path(path: str) -> str:
    """Validate a domain-qualified module path such as example.org/lib.

    Returns
    -------
    str
        Original spelling.

    Raises
    ------
    ValueError
        If lexical conventions or major suffix rules fail.
    """
    host = path.partition("/")[0]
    _check(
        "path", condition="." in host and host == host.lower() and (host != "gopkg.in")
    )
    try:
        _go_name(path, "/")
    except InvalidDocumentError:
        message = "path"
        raise ValueError(message) from None
    suffix = path.rpartition("/")[2]
    _validate_suffix(suffix)
    return path


def _module(path: str, version: str) -> Coordinate:
    """Bind canonical semantic versions to major suffixes, e.g. /v2.

    Returns
    -------
    Coordinate
        Validated path and version.

    Raises
    ------
    ValueError
        If a module version is invalid or inconsistent.
    """
    _path(path)
    _check("version", condition=version.startswith("v") and "+" not in version)
    try:
        parsed = semantic_version.Version(version[1:])
    except ValueError:
        message = "version"
        raise ValueError(message) from None
    suffix = re.search(r"/v([0-9]+)$", path)
    expected = str(parsed.major) if parsed.major not in {0, 1} else None
    _check("major", condition=(suffix.group(1) if suffix else None) == expected)
    return Coordinate(path, version)


def _validate_digest(digest: str) -> None:
    """Check h1 spelling, including canonical padding bits."""
    _check(
        "sum_digest",
        condition=re.fullmatch(r"h1:[a-zA-Z0-9+/]{43}=", digest) is not None,
    )
    decoded = base64.b64decode(digest[3:], validate=True)
    _check(
        "sum_digest",
        condition=len(decoded) == _SHA256_BYTES
        and base64.b64encode(decoded).decode() == digest[3:],
    )


def parse_sums(data: bytes) -> dict[tuple[Coordinate, str], str]:
    """Index literal archive and /go.mod h1 records, e.g. empty bytes yield {}.

    Returns
    -------
    dict[tuple[Coordinate, str], str]
        Checksums by module, version and suffix.
    """
    result: dict[tuple[Coordinate, str], str] = {}
    for line in _lines(data):
        fields = line.split()
        _check("sum_fields", condition=len(fields) == _SUM_COLUMNS)
        path, token, digest = fields
        version = token.removesuffix("/go.mod")
        key = (_module(path, version), token[len(version) :])
        _check("duplicate_sum", condition=key not in result)
        _validate_digest(digest)
        result[key] = digest
    return result


def _replacement(fields: list[str]) -> Replacement:
    """Parse one redirect, e.g. example.org/lib => ../local.

    Returns
    -------
    Replacement
        Declared substitution.
    """
    _check("replace_fields", condition=fields.count("=>") == 1)
    split = fields.index("=>")
    left, right = fields[:split], fields[split + 1 :]
    _check("replace_fields", condition=len(left) in {1, 2} and len(right) in {1, 2})
    old = (
        Coordinate(_path(left[0]), None)
        if len(left) == 1
        else _module(left[0], left[1])
    )
    if len(right) == 1:
        _check(
            "local_path",
            condition=re.fullmatch(r"\.{1,2}/[\w./-]+", right[0]) is not None,
        )
        return Replacement(old, Coordinate(right[0], None))
    return Replacement(old, _module(right[0], right[1]))


def _directives(data: bytes) -> cabc.Iterator[tuple[str, list[str], bool]]:
    """Expand require and replace blocks, e.g. one row per dependency.

    Yields
    ------
    tuple
        Directive, arguments and indirect flag.
    """
    block = ""
    for line in _lines(data):
        content, _, comment = line.partition("//")
        words = content.split()
        if not words:
            continue
        if block and words == [")"]:
            block = ""
            continue
        directive = block or words.pop(0)
        if not block and (directive, tuple(words)) in {
            ("require", ("(",)),
            ("replace", ("(",)),
        }:
            block = directive
            continue
        yield (
            directive,
            words,
            re.fullmatch(r"indirect(?:;\s+.+)?", comment.strip()) is not None,
        )
    _check("unclosed_block", condition=not block)


def _validate_headers(headers: dict[str, str]) -> None:
    """Reject missing directives and unsupported generations such as 1.16."""
    _check("missing_header", condition=len(headers) == _PAIR)
    _check(
        "go_version",
        condition=re.fullmatch(
            r"1\.(?:1[7-9]|20|2[1-6](?:\.(?:0|[1-9][0-9]*))?)", headers["go"]
        )
        is not None,
    )


def parse_manifest(data: bytes) -> Manifest:
    """Parse one standalone module, e.g. a go 1.24 declaration.

    Returns
    -------
    Manifest
        Complete set of declarations.
    """
    headers: dict[str, str] = {}
    requirements: dict[str, tuple[Coordinate, bool]] = {}
    replacements: dict[Coordinate, Replacement] = {}
    for key, fields, indirect in _directives(data):
        match key:
            case "require":
                _check("require_fields", condition=len(fields) == _PAIR)
                _check("duplicate_requirement", condition=fields[0] not in requirements)
                requirements[fields[0]] = (_module(fields[0], fields[1]), indirect)
            case "replace":
                redirect = _replacement(fields)
                _check("duplicate_replace", condition=redirect.old not in replacements)
                replacements[redirect.old] = redirect
            case _:
                _check("unsupported_directive", condition=key in {"module", "go"})
                _check("header", condition=key not in headers and len(fields) == 1)
                headers[key] = fields[0]
    _validate_headers(headers)
    return Manifest(
        _path(headers["module"]),
        headers["go"],
        tuple(requirements[key] for key in sorted(requirements)),
        tuple(
            sorted(
                replacements.values(),
                key=lambda item: (item.old.path, item.old.version or ""),
            )
        ),
    )
