"""Adapt shared npm and pnpm manifest declarations to inventory inputs.

The js_npm and js_pnpm adapters share ownership, range and name checks
so a lock format cannot change the meaning of a workspace declaration.
"""

from pathlib import PurePosixPath

import semantic_version

from jobsworth import js_wire
from jobsworth.js_graph import InventoryError, require

CATEGORIES = {"dependencies": "runtime", "devDependencies": "development"}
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


def version(value: object) -> str:
    """Validate an exact SemVer value, for example 1.2.3.

    Parameters
    ----------
    value : object
        Candidate full semantic version.

    Returns
    -------
    str
        The exact supplied version.
    """
    result = js_wire.text(value)
    require(semantic_version.validate(result), "unsupported-feature")
    return result


def selector(value: object) -> semantic_version.NpmSpec:
    """Admit bounded simple ranges, for example ^1.0.0.

    Parameters
    ----------
    value : object
        Dependency request in the supported range subset.

    Returns
    -------
    semantic_version.NpmSpec
        A comparator for the declared range.
    """
    spec = js_wire.text(value)
    require(spec == "*" or spec[0] in "^~0123456789", "unsupported-feature")
    if spec != "*":
        version(spec.removeprefix("^").removeprefix("~"))
    return semantic_version.NpmSpec(spec)


def _members(pattern: str, children: dict[str, set[str]]) -> set[str]:
    """Expand a literal or one directory wildcard, for example apps/*.

    Returns
    -------
    set[str]
        The matching directory set.
    """
    if not pattern.endswith("/*"):
        return {js_wire.directory(pattern)}
    parent = js_wire.directory(pattern[:-2])
    return children.get(parent, set())


def reconcile(
    manifests: dict[str, js_wire.Document], patterns: object, owners: set[str]
) -> None:
    """Require one exact owner per member and one explicit root.

    Parameters
    ----------
    manifests : dict[str, js_wire.Document]
        Complete directory to manifest map including root dot.
    patterns : object
        Literal directories or terminal wildcard selectors.
    owners : set[str]
        Root and workspace paths reported by the lock.

    Raises
    ------
    InventoryError
        If the supplied value violates the profile.
    """
    require("." in manifests and manifests.keys() == owners, "ownership")
    if not isinstance(patterns, list):
        raise InventoryError("ownership")
    children: dict[str, set[str]] = {}
    for owner in owners:
        parent = PurePosixPath(owner).parent
        if parent.parts:
            children.setdefault(parent.as_posix(), set()).add(owner)
    expected = {"."}
    for pattern in patterns:
        matches = _members(js_wire.text(pattern), children)
        require(bool(matches) and expected.isdisjoint(matches), "ownership")
        expected.update(matches)
    require(expected == owners, "ownership")
    _check_names(manifests)


def _check_names(manifests: dict[str, js_wire.Document]) -> None:
    """Reject duplicate names even when directories are distinct."""
    names: set[str] = set()
    for path, manifest in manifests.items():
        supported(manifest)
        if path != ".":
            js_wire.directory(path)
            require("workspaces" not in manifest, "ownership")
        elif "name" not in manifest:
            continue
        name = js_wire.package(manifest.get("name"))
        require(name not in names, "ownership")
        names.add(name)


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


def satisfies(actual: str, spec: object) -> None:
    """Reject a pinned version outside its declared range.

    Parameters
    ----------
    actual : str
        Exact version from the selected slot.
    spec : object
        Declared dependency request.
    """
    require(selector(spec).match(semantic_version.Version(actual)), "conflict")
