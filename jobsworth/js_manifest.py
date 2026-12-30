"""Decode and validate shared package.json fields for js_npm and js_pnpm.

Use js_wire to decode mappings and js_values to validate field values.
Reject unsupported manifest and lock fields with supported and extract
dependency tables with bindings. Use check_workspace to derive owners from
manifests and call js_ownership.reconcile to match workspace patterns and
manifest paths against lock owners.
"""

from itertools import starmap

from jobsworth import js_wire
from jobsworth.js_graph import InventoryError, require
from jobsworth.js_ownership import reconcile
from jobsworth.js_values import Category, Owner, directory, package, text

CATEGORIES = {"dependencies": Category.RUNTIME, "devDependencies": Category.DEVELOPMENT}
UNSUPPORTED = {
    "optionalDependencies",
    "peerDependencies",
    "peerDependenciesMeta",
    "transitivePeerDependencies",
    "overrides",
    "resolutions",
    "os",
    "cpu",
    "libc",
    "bundledDependencies",
    "bundleDependencies",
    "pnpm",
    "patchedDependencies",
    "optional",
    "inBundle",
    "peer",
    "devOptional",
}


def supported(row: js_wire.Document) -> None:
    """Reject unresolved semantics such as optional platform edges.

    Parameters
    ----------
    row : js_wire.Document
        Manifest or lock record to check for unsupported features.
    """
    require(not UNSUPPORTED.intersection(row), "unsupported-feature")


def bindings(row: js_wire.Document, field: str) -> js_wire.Document:
    """Extract dependency names, for example the direct devDependencies.

    Parameters
    ----------
    row : js_wire.Document
        Manifest or package record.
    field : str
        Dependency category field to read.

    Returns
    -------
    js_wire.Document
        The dependency table or an empty mapping.
    """
    return js_wire.mapping(row.get(field, {}))


def _owner(path: str, manifest: js_wire.Document) -> Owner:
    """Translate a manifest to a workspace identity.

    Returns
    -------
    Owner
        An unnamed root or a named workspace member.
    """
    supported(manifest)
    if path != ".":
        directory(path)
        require("workspaces" not in manifest, "ownership")
    elif "name" not in manifest:
        return Owner(path, None)
    return Owner(path, package(manifest.get("name")))


def check_workspace(
    manifests: dict[str, js_wire.Document], patterns: object, owners: set[str]
) -> None:
    """Reconcile the lock owners and manifest identities.

    Raises
    ------
    InventoryError
        If selectors are absent or malformed, for example a scalar glob.
    """
    require("." in manifests and manifests.keys() == owners, "ownership")
    if not isinstance(patterns, list):
        raise InventoryError("ownership")
    reconcile(
        tuple(starmap(_owner, manifests.items())),
        tuple(text(p) for p in patterns),
        owners,
    )
