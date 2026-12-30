"""Bind supplied package evidence to the configuration used for discovery.

The inventory_outcomes entry point supplies the key encoder. Reconciliation
establishes file ownership only. The caller must independently verify the
authority request, report mapping and completeness of supplied observations.
"""

import dataclasses as dc
import typing as typ
from collections import Counter

from jobsworth import authority_modes, discovery, outcomes
from jobsworth import package_outcomes as packages

if typ.TYPE_CHECKING:
    import collections.abc as cabc

    from jobsworth import package_evaluation, package_publication
    from jobsworth import policy as policy_model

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
    observations: tuple[outcomes.Observation, ...]
    rows: tuple[packages.EvidenceRow, ...]
    diagnostics: tuple[outcomes.Diagnostic, ...] = ()


@dc.dataclass(frozen=True, slots=True)
class InventoryResult:
    """Preserve even the rows withheld from package evaluation."""

    evidence: Evidence
    inventory: discovery.Inventory
    packages: packages.BatchResult


class CoverageIdentity(typ.NamedTuple):
    """Identify one obligation independently of its serialized observation key."""

    repository: str
    root: str
    profile: str
    inputs: tuple[str, ...]
    capability: str


def identity(
    repository: str, target: policy_model.Target, capability: str
) -> CoverageIdentity:
    """Derive a stable obligation without consulting supplied observations.

    Returns
    -------
    CoverageIdentity
        For example, changing the display label preserves the identity.
    """
    return CoverageIdentity(
        repository,
        target.path,
        target.profile,
        tuple(sorted(target.inputs)),
        capability,
    )


def _authority_gaps(
    config: policy_model.Configuration,
    selection: authority_modes.AuthoritySelection | authority_modes.PendingPublication,
    local: package_evaluation.LocalPolicy,
) -> tuple[outcomes.Diagnostic, ...]:
    """Reject observable conflicts with the caller's verified acquisition.

    Returns
    -------
    tuple[outcomes.Diagnostic, ...]
        A local selection cannot satisfy a live request, for example.
    """
    gaps = []
    authority = config.authority
    if local.repository != config.repository:
        gaps.append(
            outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "local_repository_mismatch")
        )
    if isinstance(selection, authority_modes.PendingPublication):
        return tuple(gaps)
    if authority.mode != selection.mode:
        gaps.append(
            outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "authority_mode_mismatch")
        )
    if authority.mode == "pinned" and selection.commit != authority.ref:
        gaps.append(
            outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "authority_pin_mismatch")
        )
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


def _capabilities(
    config: policy_model.Configuration,
) -> tuple[tuple[policy_model.Target, str], ...]:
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
    config: policy_model.Configuration,
    encode: cabc.Callable[[CoverageIdentity], str],
) -> tuple[tuple[str, ...], set[_Claim], list[outcomes.Diagnostic]]:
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
        outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "missing_capability")
        for target in config.targets
        if not target.required_capabilities
    )
    for target, capability in _capabilities(config):
        key = encode(identity(config.repository, target, capability))
        keys.append(key)
        if capability != _PACKAGE or target.profile not in _ECOSYSTEMS:
            diagnostics.append(
                outcomes.Diagnostic(
                    outcomes.Exit.INCOMPLETE, "unsupported_capability", key
                )
            )
        elif owners[target.path, target.profile] == 1:
            claims.update(
                (key, config.repository, target.path, target.profile, ecosystem)
                for ecosystem in _ECOSYSTEMS[target.profile]
            )
    return tuple(keys), claims, diagnostics


def bind(
    config: policy_model.Configuration,
    evidence: Evidence,
    policy: package_publication.SelectedPackagePolicy,
    encode: cabc.Callable[[CoverageIdentity], str],
) -> tuple[discovery.Inventory, packages.PackageBatch]:
    """Keep unbound evidence out of grant evaluation.

    Returns
    -------
    tuple[discovery.Inventory, packages.PackageBatch]
        For example, an unrelated repository contributes gaps but no decision.
    """
    inventory = discovery.reconcile(config.targets, evidence.paths).with_traversal(
        evidence.traversal
    )
    required, claims, reasons = _requirements(config, encode)
    reasons.extend(evidence.diagnostics)
    reasons.extend(
        outcomes.Diagnostic(outcomes.Exit.INCOMPLETE, "inventory_gap")
        for _ in inventory.diagnostics
    )
    conflicts = _authority_gaps(config, policy.selection, policy.local)
    reasons.extend(conflicts)
    bound = []
    withheld = []
    for row in evidence.rows:
        if _claim(row) not in claims:
            reasons.append(
                outcomes.Diagnostic(
                    outcomes.Exit.INCOMPLETE, "unbound_occurrence", row[0]
                )
            )
            withheld.append(row)
        elif conflicts:
            withheld.append(row)
        else:
            bound.append(row)
    rows = tuple(bound)
    unbound = packages.PackageBatch(required, evidence.observations, tuple(withheld))
    reasons.extend(packages.withheld_reasons(unbound, rows))
    return inventory, dc.replace(unbound, rows=rows, diagnostics=tuple(reasons))
