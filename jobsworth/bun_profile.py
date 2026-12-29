"""Admit supplied Bun inventories independently of policy and coverage."""

import dataclasses
import hashlib
import re
import typing as typ

from .bun_document import MAX_BYTES, InvalidBunError, decode, mapping, require, strings
from .bun_graph import Record, reachable, records, satisfies

if typ.TYPE_CHECKING:
    from .bun_document import Document

_CLASSES = (
    "dependencies",
    "devDependencies",
    "optionalDependencies",
    "peerDependencies",
)
_FIELDS = ("name", *_CLASSES)
_OPTIONS = ("patchedDependencies", "overrides")


@dataclasses.dataclass(frozen=True, slots=True)
class Slot(Record):
    """Retain both classes and independent patch identity for one slot."""

    runtime: bool
    development: bool
    patch_digest: str | None


@dataclasses.dataclass(frozen=True, slots=True)
class Inventory:
    """Preserve partial observations, e.g. known versions without registry."""

    slots: tuple[Slot, ...]
    gaps: tuple[str, ...]


def _root(lock: Document, manifest: Document) -> Document:
    """Bind the sole workspace to its exact manifest declarations.

    Returns
    -------
    Document
    """
    for key in ("lockfileVersion", "configVersion"):
        require(type(lock.get(key)) is int and lock[key] == 1, "generation")
    require(
        lock.keys()
        <= {"lockfileVersion", "configVersion", "workspaces", "packages", *_OPTIONS},
        "generation",
    )
    spaces = mapping(lock.get("workspaces"))
    require(list(spaces) == [""] and "workspaces" not in manifest, "ownership")
    root = mapping(spaces[""])
    require(root.keys() <= set(_FIELDS), "ownership")
    require(isinstance(root.get("name"), str) and bool(root["name"]), "manifest")
    for key in _CLASSES:
        require(root.get(key) == manifest.get(key), "manifest")
    for key in _OPTIONS:
        require(
            strings(lock.get(key, {})) == strings(manifest.get(key, {})), "manifest"
        )
    return root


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


def _classes(
    root: Document, slots: dict[str, Record], overrides: dict[str, str], gaps: set[str]
) -> tuple[set[str], set[str]]:
    """Check direct specifications before independent graph traversal.

    Returns
    -------
    tuple[set[str], set[str]]
    """
    runtime: set[str] = set()
    development: set[str] = set()
    for key in _CLASSES:
        names = strings(root.get(key, {}))
        for name, spec in names.items():
            if name in slots and not satisfies(
                slots[name].version, overrides.get(name, spec)
            ):
                gaps.add("version-request")
        (development if key == "devDependencies" else runtime).update(names)
    require(bool(runtime or development), "empty")
    return reachable(runtime, slots, gaps), reachable(development, slots, gaps)


def _check_sources(
    slots: dict[str, Record], overrides: dict[str, str], gaps: set[str]
) -> None:
    """Keep unknown registry and ineffective overrides visible."""
    seen = set()
    for slot in slots.values():
        if not re.fullmatch(r"https://[a-z0-9.-]+/?", slot.registry):
            gaps.add("unknown-registry")
        if slot.name in overrides and slot.version != overrides[slot.name]:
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
    runtime, development = _classes(root, slots, overrides, gaps)
    if slots.keys() - runtime - development:
        gaps.add("unclassified")
    items = tuple(
        Slot(
            **dataclasses.asdict(slots[path]),
            runtime=path in runtime,
            development=path in development,
            patch_digest=digests.get(path),
        )
        for path in sorted(slots)
    )
    return Inventory(items, tuple(sorted(gaps)))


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
