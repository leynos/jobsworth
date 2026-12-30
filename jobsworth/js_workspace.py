"""Adapt shared npm and pnpm manifest declarations to inventory inputs.

The js_npm and js_pnpm adapters share ownership, range and name checks
so a lock format cannot change the meaning of a workspace declaration.
"""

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
    """Reject unresolved semantics such as optional platform edges."""
    require(not UNSUPPORTED.intersection(row), "unsupported-feature")


def version(value: object) -> str:
    """Validate an exact SemVer value, for example 1.2.3.

    Returns
    -------
    The exact supplied version.
    """
    result = js_wire.text(value)
    require(semantic_version.validate(result), "unsupported-feature")
    return result


def selector(value: object) -> semantic_version.NpmSpec:
    """Admit bounded simple ranges, for example ^1.0.0.

    Returns
    -------
    A comparator for the declared range.
    """
    spec = js_wire.text(value)
    require(spec == "*" or spec[0] in "^~0123456789", "unsupported-feature")
    if spec != "*":
        version(spec.removeprefix("^").removeprefix("~"))
    return semantic_version.NpmSpec(spec)


def _members(pattern: str, supplied: set[str]) -> set[str]:
    """Expand a literal or one directory wildcard, for example apps/*.

    Returns
    -------
    The matching directory set.
    """
    if not pattern.endswith("/*"):
        return {js_wire.directory(pattern)}
    parent = js_wire.directory(pattern[:-2])
    return {path for path in supplied if path.rpartition("/")[0] == parent}


def reconcile(
    manifests: dict[str, js_wire.Document], patterns: object, owners: set[str]
) -> None:
    """Require one exact owner per member and one explicit root.

    Raises
    ------
    InventoryError
        If the supplied value violates the profile.
    """
    require("." in manifests and manifests.keys() == owners, "ownership")
    if not isinstance(patterns, list):
        raise InventoryError("ownership")
    expected = {"."}
    for pattern in patterns:
        matches = _members(js_wire.text(pattern), owners)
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

    Returns
    -------
    The dependency table or an empty mapping.
    """
    return js_wire.mapping(row.get(field, {}))


def satisfies(actual: str, spec: object) -> None:
    """Reject a pinned version outside its declared range."""
    require(selector(spec).match(semantic_version.Version(actual)), "conflict")
