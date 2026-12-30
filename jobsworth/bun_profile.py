"""Admit supplied Bun inventories independently of policy and coverage.

Call inventory with the original lock, manifest and optional patch bytes.
This adapter verifies the root with bun_document, binds packages through
bun_records and gives bun_graph typed records and root names. Its immutable
Inventory exposes classified Slot values and independent evidence gaps.
"""

import dataclasses
import hashlib
import typing as typ

from .bun_document import (
    MAX_BYTES,
    InvalidBunError,
    decode,
    mapping,
    optional_peers,
    require,
    strings,
)
from .bun_graph import Package, reachable
from .bun_records import records, satisfies

if typ.TYPE_CHECKING:
    from .bun_document import Document
    from .bun_graph import MissingEdges, Record

_CLASSES = (
    "dependencies",
    "devDependencies",
    "optionalDependencies",
    "peerDependencies",
)
_FIELDS = ("name", "optionalPeers", *_CLASSES)
_OPTIONS = ("patchedDependencies", "overrides")


@dataclasses.dataclass(frozen=True, slots=True)
class Slot(Package):
    """Retain both classes and independent patch identity for one slot."""

    registry: str
    integrity: str
    edges: tuple[tuple[str, bool | None], ...]
    runtime: bool
    development: bool
    patch_digest: str | None


@dataclasses.dataclass(frozen=True, slots=True)
class Inventory:
    """Preserve partial observations, e.g. known versions without registry."""

    slots: tuple[Slot, ...]
    gaps: tuple[str, ...]
    missing_edges: tuple[tuple[str, str], ...] = ()
    uncertain_peers: tuple[tuple[str, str], ...] = ()


def _expected_peers(root: Document, manifest: Document) -> set[str]:
    """Derive optional peers from the manifest metadata.

    Returns
    -------
    set[str]
    """
    meta = mapping(manifest.get("peerDependenciesMeta", {}))
    peers = strings(root.get("peerDependencies", {}))
    require(meta.keys() <= peers.keys(), "manifest")
    expected = set()
    for name, raw in meta.items():
        declaration = mapping(raw)
        require(declaration.keys() <= {"optional"}, "manifest")
        optional = declaration.get("optional", False)
        require(isinstance(optional, bool), "manifest")
        if optional:
            expected.add(name)
    return expected


def _optional_peers(root: Document, manifest: Document, lock: Document) -> list[str]:
    """Use manifest optionality, allowing Bun to list unresolved required peers.

    Returns
    -------
    list[str]
    """
    expected = _expected_peers(root, manifest)
    locked = optional_peers(root, "manifest")
    peers = strings(root.get("peerDependencies", {}))
    missing = peers.keys() - mapping(lock.get("packages")).keys()
    require(expected <= locked <= expected | missing, "manifest")
    return sorted(expected)


def _options(lock: Document, manifest: Document) -> None:
    """Map flat resolutions to Bun overrides without assuming precedence."""
    require(not {"resolutions", "overrides"} <= manifest.keys(), "manifest")
    effective = manifest.get("resolutions", manifest.get("overrides", {}))
    require(strings(lock.get("overrides", {})) == strings(effective), "manifest")
    key = "patchedDependencies"
    require(strings(lock.get(key, {})) == strings(manifest.get(key, {})), "manifest")


def _generation(lock: Document) -> None:
    """Reject other generations before interpreting workspace records."""
    for key in ("lockfileVersion", "configVersion"):
        require(type(lock.get(key)) is int and lock[key] == 1, "generation")
    require(
        lock.keys()
        <= {"lockfileVersion", "configVersion", "workspaces", "packages", *_OPTIONS},
        "generation",
    )


def _root(lock: Document, manifest: Document) -> Document:
    """Bind the sole workspace to its exact manifest declarations.

    Returns
    -------
    Document
    """
    _generation(lock)
    spaces = mapping(lock.get("workspaces"))
    require(list(spaces) == [""] and "workspaces" not in manifest, "ownership")
    root = mapping(spaces[""])
    require(root.keys() <= set(_FIELDS), "ownership")
    require(isinstance(root.get("name"), str) and bool(root["name"]), "manifest")
    for key in _CLASSES:
        require(root.get(key, {}) == manifest.get(key, {}), "manifest")
    _options(lock, manifest)
    return root | {"optionalPeers": _optional_peers(root, manifest, lock)}


def _patches(
    lock: Document, inputs: dict[str, bytes], slots: dict[str, Record], gaps: set[str]
) -> dict[str, str]:
    """Bind opaque patch bytes by exact relative path and unique identity.

    Returns
    -------
    dict[str, str]
    """
    require(sum(map(len, inputs.values())) <= MAX_BYTES, "limit")
    declarations = strings(lock.get("patchedDependencies", {}))
    require(inputs.keys() <= set(declarations.values()), "patch")
    result = {}
    for identity, path in declarations.items():
        require(all(p not in {"", ".", ".."} for p in path.split("/")), "patch")
        matches = [
            r.path for r in slots.values() if f"{r.name}@{r.version}" == identity
        ]
        if len(matches) != 1 or not inputs.get(path):
            gaps.add("patch")
        else:
            result[matches[0]] = hashlib.sha256(inputs[path]).hexdigest()
    return result


def _requests(root: Document, key: str, slots: dict[str, Record]) -> dict[str, str]:
    """Exclude optional root peers only when they have no slot.

    Returns
    -------
    dict[str,str]
    """
    names = strings(root.get(key, {}))
    if key == "optionalDependencies":
        return {name: spec for name, spec in names.items() if name in slots}
    if key != "peerDependencies":
        return names
    omitted = optional_peers(root, "manifest") - slots.keys()
    return {name: spec for name, spec in names.items() if name not in omitted}


def _versions(
    names: dict[str, str],
    slots: dict[str, Record],
    overrides: dict[str, str],
    gaps: set[str],
) -> None:
    """Check selected direct slots independently of absent-edge reporting."""
    for name in names.keys() & slots.keys():
        if not satisfies(slots[name].version, overrides.get(name, names[name])):
            gaps.add("version-request")


def _classes(
    root: Document, slots: dict[str, Record], overrides: dict[str, str], gaps: set[str]
) -> tuple[set[str], set[str], MissingEdges, MissingEdges]:
    """Check direct specifications before independent graph traversal.

    Returns
    -------
    tuple[set[str], set[str],MissingEdges, MissingEdges]
    """
    runtime: set[str] = set()
    development: set[str] = set()
    for key in _CLASSES:
        names = _requests(root, key, slots)
        _versions(names, slots, overrides, gaps)
        (development if key == "devDependencies" else runtime).update(names)
    require(any(root.get(key) for key in _CLASSES), "empty")
    return reachable(runtime, development, slots)


def _check_sources(
    slots: dict[str, Record], overrides: dict[str, str], gaps: set[str]
) -> None:
    """Keep unknown registry and ineffective overrides visible."""
    seen = set()
    for slot in slots.values():
        if slot.registry is None:
            gaps.add("unknown-registry")
        if slot.name in overrides and not satisfies(slot.version, overrides[slot.name]):
            gaps.add("override")
        seen.add(slot.name)
    if overrides.keys() - seen:
        gaps.add("unused-override")


def _admit(lock: Document, manifest: Document, patches: dict[str, bytes]) -> Inventory:
    """Classify a validated single root, e.g. the Bun 1.3.11 profile.

    Returns
    -------
    Inventory
    """
    root = _root(lock, manifest)
    slots = records(lock.get("packages"))
    gaps: set[str] = set()
    if root["name"] != manifest.get("name"):
        gaps.add("root-name")
    overrides = strings(lock.get("overrides", {}))
    _check_sources(slots, overrides, gaps)
    digests = _patches(lock, patches, slots, gaps)
    runtime, development, missing, uncertain = _classes(root, slots, overrides, gaps)
    if uncertain:
        gaps.add("uncertain-peer")
    if missing:
        gaps.add("missing-edge")
    if slots.keys() - runtime - development:
        gaps.add("unclassified")
    items = tuple(
        Slot(
            path=path,
            name=record.name,
            version=record.version,
            registry=record.registry or "",
            integrity=record.integrity,
            edges=tuple((name, status.value) for name, status in record.edges),
            package_url=record.package_url,
            runtime=path in runtime,
            development=path in development,
            patch_digest=digests.get(path),
        )
        for path, record in sorted(slots.items())
    )
    return Inventory(
        items, tuple(sorted(gaps)), tuple(sorted(missing)), tuple(sorted(uncertain))
    )


def inventory(
    name: str, lock: bytes, manifest: bytes, patches: dict[str, bytes] | None = None
) -> Inventory:
    """Classify supplied bytes, e.g. reject bun.lockb with an empty inventory.

    Returns
    -------
    Inventory
    """
    try:
        require(name == "bun.lock", "unsupported-lock")
        return _admit(decode(lock, lock=True), decode(manifest), patches or {})
    except InvalidBunError as error:
        return Inventory((), (str(error),))
