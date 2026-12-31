"""Shared Cargo selection and receipt builders for the binding tests."""

import hashlib
import json
from pathlib import PurePosixPath

from jobsworth.cargo_domain import Capture, CargoGraph, CargoPackage, CargoSelection
from jobsworth.cargo_graph import bind_metadata

ROOT = "path+file:///work#app@1.0.0"

_PUBLIC = "registry+https://public.example/index"

PRIVATE = "registry+https://private.example/index"

LEAVES = frozenset(f"{source}#lib@1.0.0" for source in (_PUBLIC, PRIVATE))

PACKAGES = (
    CargoPackage(ROOT, "app", "1.0.0", None, "/work/Cargo.toml", frozenset({"extra"})),
    *(
        CargoPackage(
            f"{source}#lib@1.0.0",
            "lib",
            "1.0.0",
            source,
            str(PurePosixPath("/cache") / str(index) / "lib" / "Cargo.toml"),
            frozenset(),
        )
        for index, source in enumerate((_PUBLIC, PRIVATE))
    ),
)

SELECTION = CargoSelection(
    "/work",
    frozenset({ROOT}),
    "x86_64-unknown-linux-gnu",
    frozenset({"extra"}),
    "a" * 64,
    frozenset(PACKAGES),
)


def document() -> dict[str, object]:
    """Build fresh independent package and resolution records.

    Returns
    -------
    dict
        The workspace document before encoding.
    """
    return {
        "version": 1,
        "workspace_root": "/work",
        "workspace_members": [ROOT],
        "packages": [
            {
                "id": item.identifier,
                "name": item.name,
                "version": item.version,
                "source": item.source,
                "manifest_path": item.manifest_path,
            }
            for item in PACKAGES
        ],
        "resolve": {
            "nodes": [
                {
                    "id": ROOT,
                    "features": ["extra"],
                    "dependencies": sorted(LEAVES),
                    "deps": [
                        {
                            "pkg": leaf,
                            "name": f"dep_{index}",
                            "dep_kinds": [{"kind": None, "target": None}],
                        }
                        for index, leaf in enumerate(sorted(LEAVES))
                    ],
                },
                *(
                    {"id": leaf, "features": [], "dependencies": [], "deps": []}
                    for leaf in sorted(LEAVES)
                ),
            ],
        },
    }


def receipt(raw: bytes, selection: CargoSelection = SELECTION) -> Capture:
    """Refresh the receipt even for malformed bytes to exercise validation.

    Returns
    -------
    Capture
        A receipt for the supplied bytes and selection.
    """
    return Capture(selection, hashlib.sha256(raw).hexdigest())


def workspace_bytes() -> bytes:
    """Encode the complete workspace with explicit leaves.

    Returns
    -------
    bytes
        The encoded format 1 document.
    """
    return json.dumps(document()).encode()


def bind_workspace(metadata: bytes) -> CargoGraph | None:
    """Use matching context and receipt.

    Returns
    -------
    CargoGraph or None
        The graph if the metadata passes structural checks.
    """
    return bind_metadata(metadata, SELECTION, receipt(metadata))
