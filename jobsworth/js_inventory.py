"""Admit supplied JavaScript workspace inventories without external resolution.

Public entry points admit_npm and admit_pnpm decode the supplied manifests
and lock bytes, then translate adapter failures into atomic inventory errors.
"""

from jobsworth.js_graph import Inventory, InventoryError, require
from jobsworth.js_npm import npm_inventory
from jobsworth.js_pnpm import pnpm_inventory
from jobsworth.js_wire import MAX_BYTES, Document, decode


def _read(files: dict[str, bytes], size: int) -> dict[str, Document]:
    """Decode explicitly selected workspace directories, including root '.'.

    Returns
    -------
    A manifest per supplied directory.
    """
    require(sum(map(len, files.values())) + size <= MAX_BYTES, "limit")
    return {path: decode(raw) for path, raw in files.items()}


def admit_npm(manifests: dict[str, bytes], lock: bytes) -> Inventory:
    """Admit npm v3, for example admit_npm({}, b'{}') reports unsupported-version.

    Returns
    -------
    Rows and diagnostics for the supplied npm lock.
    """
    try:
        return npm_inventory(_read(manifests, len(lock)), decode(lock))
    except InventoryError as exc:
        return Inventory(errors=(str(exc),))
    except ValueError:
        return Inventory(errors=("malformed",))


def admit_pnpm(
    manifests: dict[str, bytes], lock: bytes, workspace: bytes = b"{}"
) -> Inventory:
    """Admit pnpm v9, for example admit_pnpm({}, b'{}') reports unsupported-version.

    Returns
    -------
    Rows and diagnostics for the supplied pnpm lock.
    """
    try:
        return pnpm_inventory(
            _read(manifests, len(lock) + len(workspace)),
            decode(lock, is_yaml=True),
            decode(workspace, is_yaml=True),
        )
    except InventoryError as exc:
        return Inventory(errors=(str(exc),))
    except ValueError:
        return Inventory(errors=("malformed",))
