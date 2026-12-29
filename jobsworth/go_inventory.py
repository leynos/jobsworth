"""Build the declared inventory for one explicitly standalone Go module.

The documented public entry point inventory_go checks caller-supplied
ownership and consumes parse_manifest and parse_sums from jobsworth.go_manifest.
It applies one replacement and reports local_replacement or missing_archive
gaps so that absent evidence remains visible. This does not resolve the build
list or authenticate a source.
"""

import dataclasses as dc
import hashlib
import typing as typ

from jobsworth.go_manifest import (
    Coordinate,
    Manifest,
    Replacement,
    parse_manifest,
    parse_sums,
)


@dc.dataclass(frozen=True, slots=True)
class Declaration:
    """One declared coordinate and its optional redirect and checksum."""

    original: Coordinate
    indirect: bool
    replacement: Replacement | None
    archive: str | None
    manifest_sum: str | None

    @property
    def effective(self) -> Coordinate:
        """The single-hop destination, e.g. a fork at v1.0.0."""
        return self.original if self.replacement is None else self.replacement.new

    @property
    def gap(self) -> str | None:
        """Explain absent archive evidence, e.g. a local directory."""
        if self.effective.version is None:
            return "local_replacement"
        return "missing_archive" if self.archive is None else None


@dc.dataclass(frozen=True, slots=True)
class Inventory:
    """Exact input hashes and declarations, independent of resolution."""

    manifest_digest: str
    sum_digest: str | None
    manifest: Manifest
    declarations: tuple[Declaration, ...]


def _bind(
    original: Coordinate,
    redirects: dict[Coordinate, Replacement],
    sums: dict[tuple[Coordinate, str], str],
    *,
    indirect: bool,
) -> Declaration:
    """Select at most one replacement, e.g. exact before wildcard.

    Returns
    -------
    Declaration
        Original and effective requirement.
    """
    redirect = redirects.get(original) or redirects.get(Coordinate(original.path, None))
    selected = original if redirect is None else redirect.new
    return Declaration(
        original,
        indirect,
        redirect,
        sums.get((selected, "")),
        sums.get((selected, "/go.mod")),
    )


def inventory_go(
    manifest: bytes,
    sums: bytes | None,
    *,
    ownership: typ.Literal["standalone", "workspace", "vendor", "unknown"],
) -> Inventory:
    """Read declared requirements without consulting a filesystem or network.

    Returns
    -------
    Inventory
        All admitted declarations with evidence gaps.

    Raises
    ------
    ValueError
        If ownership is unsupported or either input fails admission.

    Examples
    --------
    With a single requirement and no sums,
    `inventory_go(data, None, ownership="standalone").declarations[0].gap`
    is `"missing_archive"`.
    """
    if ownership != "standalone":
        message = "unsupported_ownership"
        raise ValueError(message)
    parsed = parse_manifest(manifest)
    checksums = parse_sums(sums if sums is not None else b"")
    redirects = {item.old: item for item in parsed.replacements}
    return Inventory(
        hashlib.sha256(manifest).hexdigest(),
        None if sums is None else hashlib.sha256(sums).hexdigest(),
        parsed,
        tuple(
            _bind(item, redirects, checksums, indirect=indirect)
            for item, indirect in parsed.requirements
        ),
    )
