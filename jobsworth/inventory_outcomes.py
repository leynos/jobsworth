"""Bind supplied package evidence to the configuration used for discovery.

Use evaluate_inventory before interpreting package outcomes. Reconciliation
establishes file ownership only. The caller must independently verify the
authority request, report mapping and completeness of supplied observations.
"""

import dataclasses as dc
import typing as typ
from collections import Counter

from jobsworth import discovery
from jobsworth import package_outcomes as packages
from jobsworth.authority_modes import PendingPublication
from jobsworth.explanation_json import canonical, digest
from jobsworth.outcomes import Diagnostic, Exit

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.authority_modes import AuthoritySelection
    from jobsworth.outcomes import Observation
    from jobsworth.package_evaluation import LocalPolicy
    from jobsworth.package_publication import SelectedPackagePolicy
    from jobsworth.policy import Configuration, Target

_PACKAGE = "dependency-vulnerabilities"
_ECOSYSTEMS = {
    "cargo-locked-v1": ("cargo",),
    "uv-locked-v1": ("python", "pypi"),
    "go-mod-v1": ("go",),
    "npm-locked-v1": ("npm",),
    "pnpm-locked-v1": ("pnpm", "npm"),
    "bun-locked-v1": ("bun", "npm"),
}


@dc.dataclass(frozen=True, slots=True)
class Evidence:
    """One immutable observation set including private traversal details."""

    paths: tuple[str, ...]
    traversal: tuple[discovery.Gap, ...]
    observations: tuple[Observation, ...]
    rows: tuple[packages.EvidenceRow, ...]
    diagnostics: tuple[Diagnostic, ...] = ()


@dc.dataclass(frozen=True, slots=True)
class InventoryResult:
    """Preserve even the rows withheld from package evaluation."""

    evidence: Evidence
    inventory: discovery.Inventory
    packages: packages.BatchResult


def coverage_key(repository: str, target: Target, capability: str) -> str:
    """Bind observations to an exact claim without exposing private paths.

    Returns
    -------
    str
        A versioned digest, unchanged for example by display ID changes.
    """
    identity = (
        repository,
        target.path,
        target.profile,
        sorted(target.inputs),
        capability,
    )
    return "inventory-v1:" + digest(canonical(identity))


def _authority_gaps(
    config: Configuration,
    selection: AuthoritySelection | PendingPublication,
    local: LocalPolicy,
) -> tuple[Diagnostic, ...]:
    """Reject observable conflicts with the caller's verified acquisition.

    Returns
    -------
    tuple[Diagnostic, ...]
        A local selection cannot satisfy a live request, for example.
    """
    gaps = []
    authority = config.authority
    if local.repository != config.repository:
        gaps.append(Diagnostic(Exit.INCOMPLETE, "local_repository_mismatch"))
    if isinstance(selection, PendingPublication):
        return tuple(gaps)
    if authority.mode != selection.mode:
        gaps.append(Diagnostic(Exit.INCOMPLETE, "authority_mode_mismatch"))
    if authority.mode == "pinned" and selection.commit != authority.ref:
        gaps.append(Diagnostic(Exit.INCOMPLETE, "authority_pin_mismatch"))
    return tuple(gaps)


type _Claim = tuple[str, str | None, str | None, str | None, str | None]


def _claim(row: packages.EvidenceRow) -> _Claim:
    """Project the reported scope without filling missing facts.

    Returns
    -------
    _Claim
        The exact key, repository, root, profile and ecosystem of one row.
    """
    key, facts = row
    return key, facts.repository, facts.target_path, facts.profile, facts.ecosystem


def _capabilities(config: Configuration) -> tuple[tuple[Target, str], ...]:
    """Pair each declared obligation with its owner.

    Returns
    -------
    tuple
        Two capabilities on the same target produce two entries.
    """
    return tuple(
        (target, name)
        for target in config.targets
        for name in target.required_capabilities
    )


def _requirements(
    config: Configuration,
) -> tuple[tuple[str, ...], set[_Claim], list[Diagnostic]]:
    """Preserve every required capability, including unsupported ones.

    Returns
    -------
    tuple
        Keys, unique package claims and gaps such as unsupported capabilities.
    """
    keys = []
    claims: set[_Claim] = set()
    diagnostics = []
    owners = Counter((item.path, item.profile) for item in config.targets)
    diagnostics.extend(
        Diagnostic(Exit.INCOMPLETE, "missing_capability")
        for target in config.targets
        if not target.required_capabilities
    )
    for target, capability in _capabilities(config):
        key = coverage_key(config.repository, target, capability)
        keys.append(key)
        if capability != _PACKAGE or target.profile not in _ECOSYSTEMS:
            diagnostics.append(
                Diagnostic(Exit.INCOMPLETE, "unsupported_capability", key)
            )
        elif owners[target.path, target.profile] == 1:
            claims.update(
                (key, config.repository, target.path, target.profile, ecosystem)
                for ecosystem in _ECOSYSTEMS[target.profile]
            )
    return tuple(keys), claims, diagnostics


def evaluate_inventory(
    config: Configuration,
    evidence: Evidence,
    policy: SelectedPackagePolicy,
    now: dt.datetime,
) -> InventoryResult:
    """Reconcile files and evaluate only packages bound to accepted claims.

    Returns
    -------
    InventoryResult
        An unexpected lock, for example, prevents a passing empty result.
    """
    inventory = discovery.reconcile(config.targets, evidence.paths).with_traversal(
        evidence.traversal
    )
    batch = _bound_batch(config, evidence, policy, inventory)
    result = packages.evaluate_batch(batch, policy.selection, policy.local, now)
    return InventoryResult(evidence, inventory, result)


def _bound_batch(
    config: Configuration,
    evidence: Evidence,
    policy: SelectedPackagePolicy,
    inventory: discovery.Inventory,
) -> packages.PackageBatch:
    """Keep unbound evidence out of grant evaluation.

    Returns
    -------
    PackageBatch
        For example, an unrelated repository contributes gaps but no decision.
    """
    required, claims, reasons = _requirements(config)
    reasons.extend(evidence.diagnostics)
    reasons.extend(
        Diagnostic(Exit.INCOMPLETE, "inventory_gap") for _ in inventory.diagnostics
    )
    conflicts = _authority_gaps(config, policy.selection, policy.local)
    reasons.extend(conflicts)
    bound = []
    withheld = []
    for row in evidence.rows:
        if _claim(row) not in claims:
            reasons.append(Diagnostic(Exit.INCOMPLETE, "unbound_occurrence", row[0]))
            withheld.append(row)
        elif conflicts:
            withheld.append(row)
        else:
            bound.append(row)
    rows = tuple(bound)
    unbound = packages.PackageBatch(required, evidence.observations, tuple(withheld))
    reasons.extend(packages.withheld_reasons(unbound, rows))
    return dc.replace(unbound, rows=rows, diagnostics=tuple(reasons))
