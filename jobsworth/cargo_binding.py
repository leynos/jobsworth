"""Select exact package identities from previously admitted Cargo evidence.

The cargo_lock adapter supplies an inventory and a caller-attested selection
validated by cargo_graph. Use select_reference to distinguish a selected
package from a known unselected source and an unresolved identity. Callers
must validate the capture and manifest spelling before using this function.
"""

import dataclasses as dc
import enum
import typing as typ

if typ.TYPE_CHECKING:
    from jobsworth.cargo_graph import CargoPackage, CargoSelection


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


_UNKNOWN = Binding(State.UNKNOWN)


def _key(package: CargoPackage) -> Reference:
    """Project the fields Cargo.lock can represent, excluding local paths.

    Returns
    -------
    Reference
        A comparable lock key.
    """
    return Reference(package.name, package.version, package.source)


def select_reference(
    ref: Reference, lock: Inventory, selection: CargoSelection
) -> Binding:
    """Require a one-to-one mapping for all selected identities.

    Returns
    -------
    Binding
        An exact package, known absent source, or unresolved identity.
    """
    if selection.lock_digest != lock.digest or not lock.rows.isdisjoint(
        lock.unused_patches
    ):
        return _UNKNOWN
    index = {_key(item): item for item in selection.packages}
    if len(index) != len(selection.packages) or not index.keys() <= lock.rows:
        return _UNKNOWN
    paths = [item.manifest_path for item in selection.packages if item.source is None]
    if len(set(paths)) != len(paths):
        return _UNKNOWN
    return _lookup(ref, lock, index)


def _local(ref: Reference, local: CargoPackage | None) -> Binding:
    """Require the manifest as well as a unique local lock key.

    Returns
    -------
    Binding
        The local identifier or unknown.
    """
    if local is None or local.manifest_path != ref.manifest_path:
        return _UNKNOWN
    return Binding(State.SELECTED, local.identifier)


def _lookup(
    ref: Reference, lock: Inventory, index: dict[Reference, CargoPackage]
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
        return _UNKNOWN
    if key not in index:
        return Binding(State.LOCK_ONLY)
    return Binding(State.SELECTED, index[key].identifier)
