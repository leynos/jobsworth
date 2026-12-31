"""Match selected Cargo identities independently of wire representations.

The lock adapter constructs validated selection values. Binding keeps source
peers distinct and never promotes unused patches or missing path evidence.
"""

import dataclasses as dc
import enum
import pathlib


@dc.dataclass(frozen=True, slots=True)
class Reference:
    """A literal package key, for example a local root with its manifest."""

    name: str
    version: str
    source: str | None = None
    manifest_path: str | None = None


@dc.dataclass(frozen=True, slots=True)
class Inventory:
    """Distinct version-four rows and the digest of the original lock bytes."""

    digest: str
    rows: frozenset[Reference]
    unused_patches: frozenset[Reference] = frozenset()


class State(enum.StrEnum):
    """Distinguish a known unselected source from insufficient evidence."""

    SELECTED = "selected"
    LOCK_ONLY = "lock-only"
    UNKNOWN = "unknown"


@dc.dataclass(frozen=True, slots=True)
class Binding:
    """A selected opaque identifier, or the reason no binding exists."""

    state: State
    identifier: str | None = None


UNKNOWN = Binding(State.UNKNOWN)


class InvalidIdentityError(ValueError):
    """A selected identity cannot be indexed without ambiguity."""


@dc.dataclass(frozen=True, slots=True)
class LocalManifest:
    """An exact Cargo manifest within one attested workspace."""

    path: str
    workspace: str

    def __post_init__(self) -> None:
        """Reject ambiguous paths, for example a dot segment.

        Raises
        ------
        InvalidIdentityError
            If the path is outside the workspace or noncanonical.
        """
        manifest = pathlib.PurePosixPath(self.path)
        valid = (
            manifest.is_absolute(),
            manifest.name == "Cargo.toml",
            manifest.is_relative_to(self.workspace),
            ".." not in manifest.parts,
            str(manifest) == self.path,
        )
        if not all(valid):
            raise InvalidIdentityError


@dc.dataclass(frozen=True, slots=True)
class SelectedPackage:
    """Bind the capture identifier to a lock key and any local path."""

    identifier: str
    key: Reference
    manifest: LocalManifest | None = None

    def __post_init__(self) -> None:
        """Require exactly one source of provenance.

        Raises
        ------
        InvalidIdentityError
            If the package has an ambiguous key or lacks provenance.
        """
        if not self.identifier or self.key.manifest_path is not None:
            raise InvalidIdentityError
        if (self.key.source is None) != (self.manifest is not None):
            raise InvalidIdentityError


@dc.dataclass(frozen=True, slots=True)
class Selection:
    """Packages with distinct keys, identifiers and local locations."""

    lock_digest: str
    packages: tuple[SelectedPackage, ...]

    def __post_init__(self) -> None:
        """Reject collisions before constructing a lookup table.

        Raises
        ------
        InvalidIdentityError
            If any package crowds out an earlier identity.
        """
        paths = [p.manifest.path for p in self.packages if p.manifest is not None]
        unique = (
            len({p.key for p in self.packages}) == len(self.packages),
            len({p.identifier for p in self.packages}) == len(self.packages),
            len(set(paths)) == len(paths),
        )
        if not all(unique):
            raise InvalidIdentityError


def select_reference(ref: Reference, lock: Inventory, selection: Selection) -> Binding:
    """Require a one-to-one mapping for all selected identities.

    Returns
    -------
    Binding
        An exact package, known absent source, or unresolved identity.
    """
    if selection.lock_digest != lock.digest or not lock.rows.isdisjoint(
        lock.unused_patches
    ):
        return UNKNOWN
    index = {item.key: item for item in selection.packages}
    if not index.keys() <= lock.rows:
        return UNKNOWN
    return _lookup(ref, lock, index)


def _local(ref: Reference, local: SelectedPackage | None) -> Binding:
    """Require the manifest as well as a unique local lock key.

    Returns
    -------
    Binding
        The local identifier or unknown.
    """
    if local is None or local.manifest is None:
        return UNKNOWN
    if local.manifest.path != ref.manifest_path:
        return UNKNOWN
    return Binding(State.SELECTED, local.identifier)


def _lookup(
    ref: Reference, lock: Inventory, index: dict[Reference, SelectedPackage]
) -> Binding:
    """Distinguish local manifests from external lock identities.

    Returns
    -------
    Binding
        A validated selected identity or an explicit absence.
    """
    key = dc.replace(ref, manifest_path=None)
    if ref.source is None:
        return _local(ref, index.get(key))
    if ref.manifest_path is not None or key not in lock.rows:
        return UNKNOWN
    if key not in index:
        return Binding(State.LOCK_ONLY)
    return Binding(State.SELECTED, index[key].identifier)
