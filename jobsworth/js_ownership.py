"""Reconcile workspace paths and names independently of lock encoding.

Require one manifest per lock owner. Treat the root (.) as implicit. Cover
each other owner exactly once with literal paths or one-level /* patterns.
Reject empty matches, overlaps and repeated non-null names. The js_manifest
adapter supplies these identities to reconcile for both npm and pnpm.
"""

from pathlib import PurePosixPath

from jobsworth.js_graph import require
from jobsworth.js_values import Owner, directory


def _members(pattern: str, children: dict[str, set[str]]) -> set[str]:
    """Expand a literal or one directory wildcard, for example apps/*.

    Returns
    -------
    set[str]
        The matching directory set.
    """
    if not pattern.endswith("/*"):
        return {directory(pattern)}
    parent = directory(pattern[:-2])
    return children.get(parent, set())


def reconcile(
    manifests: tuple[Owner, ...], patterns: tuple[str, ...], owners: set[str]
) -> None:
    """Require one owner per directory, for example one apps/web under apps/*."""
    paths = {owner.path for owner in manifests}
    require(
        "." in paths and paths == owners and len(paths) == len(manifests), "ownership"
    )
    children: dict[str, set[str]] = {}
    for owner in owners:
        parent = PurePosixPath(owner).parent
        if parent.parts:
            children.setdefault(parent.as_posix(), set()).add(owner)
    expected = {"."}
    for pattern in patterns:
        matches = _members(pattern, children)
        require(bool(matches) and expected.isdisjoint(matches), "ownership")
        expected.update(matches)
    require(expected == owners, "ownership")
    _check_names(manifests)


def _check_names(manifests: tuple[Owner, ...]) -> None:
    """Reject duplicate names even when directories are distinct."""
    names: set[str] = set()
    for owner in manifests:
        if owner.name is None:
            require(owner.path == ".", "ownership")
            continue
        require(owner.name not in names, "ownership")
        names.add(owner.name)
