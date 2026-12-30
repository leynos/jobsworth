"""Reconcile declared inputs against observed paths for discover_command.

The _PAIRS, _UNSUPPORTED and _WORKFLOWS tables define candidate names and
ownership rules. Compare those claims with regular paths from discovery_files
to expose missing, unexpected or ambiguous inputs. Execution coverage belongs
to a separate assessment.
"""

import collections
import dataclasses
import pathlib
import typing as typ

if typ.TYPE_CHECKING:
    from jobsworth.policy import Target

_PAIRS = {
    "cargo-locked-v1": ("Cargo.toml", "Cargo.lock"),
    "uv-locked-v1": ("pyproject.toml", "uv.lock"),
    "go-mod-v1": ("go.mod",),
    "bun-locked-v1": ("package.json", "bun.lock"),
    "npm-locked-v1": ("package.json", "package-lock.json"),
    "pnpm-locked-v1": ("package.json", "pnpm-lock.yaml"),
}
_NAMES = {name for pair in _PAIRS.values() for name in pair} | {"go.sum"}
_UNSUPPORTED = frozenset({
    "bun.lockb",
    "go.work",
    "go.work.sum",
    "yarn.lock",
    "pnpm-workspace.yaml",
    "npm-shrinkwrap.json",
    "poetry.lock",
    "Pipfile.lock",
})
_WORKFLOWS = pathlib.PurePosixPath(".github/workflows")


@dataclasses.dataclass(slots=True, frozen=True, order=True)
class Gap:
    """One bounded diagnostic containing only a relative path if available."""

    code: str
    path: str = ""


@dataclasses.dataclass(slots=True, frozen=True)
class Inventory:
    """Observed candidates and reasons reconciliation is incomplete."""

    observed: tuple[str, ...]
    diagnostics: tuple[Gap, ...]

    def with_traversal(self, gaps: tuple[Gap, ...]) -> Inventory:
        """Combine independently recorded traversal failures.

        Returns
        -------
        Inventory
            For example, an unreadable root retains missing input gaps too.
        """
        return Inventory(self.observed, tuple(sorted((*gaps, *self.diagnostics))))


# Claim rules and profile tables stay together so classification and
# ownership share one vocabulary. Only reconciliation uses these rules.
ROOT_METADATA = ".git"


def candidate(path: str) -> str:
    """Classify a canonical relative path.

    Returns
    -------
    str
        For example, Cargo.lock gives dependency and README gives empty text.
    """
    item = pathlib.PurePosixPath(path)
    workflow = item.parent == _WORKFLOWS and item.suffix.lower() in {".yml", ".yaml"}
    if item.name in _NAMES:
        return "ambiguous_kind" if workflow else "dependency"
    if item.name in _UNSUPPORTED:
        return "unsupported"
    if item.name.endswith((".tf", ".tf.json")):
        return "terraform-v1"
    if item.suffix.lower() in {".yml", ".yaml"}:
        return "github-actions-v1" if workflow else "unsupported"
    return ""


def _pair_claims(
    target: Target, root: pathlib.PurePosixPath, pair: tuple[str, ...]
) -> set[Gap]:
    """Compare claims against the profile's required and allowed files.

    Returns
    -------
    set[Gap]
        For example, Go permits a supplementary go.sum.
    """
    required = {str(root / name) for name in pair}
    allowed = required.copy()
    if target.profile == "go-mod-v1":
        allowed.add(str(root / "go.sum"))
    return {
        Gap("missing_pair", path) for path in required.difference(target.inputs)
    } | {Gap("wrong_owner", path) for path in set(target.inputs) - allowed}


def _claims(target: Target) -> set[Gap]:
    """Check declared profile and root relationships.

    Returns
    -------
    set[Gap]
        For example, a manifest without its required lock produces missing_pair.
    """
    root = pathlib.PurePosixPath(target.path)
    if pair := _PAIRS.get(target.profile):
        return _pair_claims(target, root, pair)
    if target.profile not in {"terraform-v1", "github-actions-v1"}:
        return {Gap("unknown_profile", target.path)}
    return {
        Gap("wrong_owner", path)
        for path in target.inputs
        if pathlib.PurePosixPath(path).parent != root
        or candidate(path) != target.profile
    }


def _nested(targets: tuple[Target, ...]) -> set[Gap]:
    """Find nested dependency roots whose workspace ownership is unknown.

    Returns
    -------
    set[Gap]
        For example, root and subdirectory Cargo pairs require workspace evidence.
    """
    roots = {
        (pathlib.PurePosixPath(target.path), pair[0])
        for target in targets
        if (pair := _PAIRS.get(target.profile))
    }
    return {
        Gap("workspace_unknown", str(root))
        for root, manifest in roots
        if any((parent, manifest) in roots for parent in root.parents)
    }


def _classify(paths: tuple[str, ...]) -> dict[str, str]:
    """Select recognized names without assuming ownership.

    Returns
    -------
    dict[str,str]
        For example, README contributes no item.
    """
    return {path: kind for path in paths if (kind := candidate(path))}


def _owners(targets: tuple[Target, ...]) -> collections.Counter[str]:
    """Count every declared claim independently of display identifiers.

    Returns
    -------
    collections.Counter[str]
        For example, two claims on one lock produce count two.
    """
    return collections.Counter(path for target in targets for path in target.inputs)


def _target_gaps(targets: tuple[Target, ...]) -> set[Gap]:
    """Enforce uniqueness of the canonical target.

    Returns
    -------
    set[Gap]
        For example, split Terraform lists at one root still duplicate it.
    """
    identities = collections.Counter((t.path, t.profile) for t in targets)
    return {
        Gap("duplicate_target", root) for (root, _), n in identities.items() if n > 1
    }


def unsafe_name(name: str) -> bool:
    """Check relative paths from both configuration and directory entries.

    Returns
    -------
    bool
        True for non-printing characters or a backslash.
    """
    return not name.isprintable() or "\\" in name


def _safe_target(target: Target) -> bool:
    """Require safe names before deriving diagnostics such as missing pairs.

    Returns
    -------
    bool
        False if even one input cannot be displayed safely.
    """
    return not any(unsafe_name(path) for path in (target.path, *target.inputs))


def reconcile(targets: tuple[Target, ...], paths: tuple[str, ...]) -> Inventory:
    """Compare unique regular paths with admitted targets.

    Returns
    -------
    Inventory
        For example, an extra Cargo.lock yields unexpected even with no grants.
    """
    safe_targets = tuple(filter(_safe_target, targets))
    safe_paths = tuple(path for path in paths if not unsafe_name(path))
    inventory = _reconcile_safe(safe_targets, safe_paths)
    if len(set(paths)) != len(paths):
        inventory = inventory.with_traversal((Gap("duplicate_path"),))
    if len(safe_targets) != len(targets) or len(safe_paths) != len(paths):
        return inventory.with_traversal((Gap("unsafe_name"),))
    return inventory


def _reconcile_safe(targets: tuple[Target, ...], paths: tuple[str, ...]) -> Inventory:
    """Compare only claims whose diagnostic paths are safe to publish.

    Returns
    -------
    Inventory
        For example, an unclaimed lock remains visible alongside unsafe names.
    """
    observed = _classify(paths)
    counts = _owners(targets)
    gaps = _nested(targets) | _target_gaps(targets)
    if not counts:
        gaps.add(Gap("empty_inventory"))
    for target in targets:
        gaps.update(_claims(target))
    gaps.update(Gap("missing", path) for path in counts.keys() - observed.keys())
    gaps.update(Gap("unexpected", path) for path in observed.keys() - counts.keys())
    gaps.update(Gap("duplicate", path) for path, count in counts.items() if count > 1)
    gaps.update(
        Gap(kind, path)
        for path, kind in observed.items()
        if kind in {"unsupported", "ambiguous_kind"}
    )
    return Inventory(tuple(sorted(observed)), tuple(sorted(gaps)))
