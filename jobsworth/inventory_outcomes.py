"""Connect inventory binding and selected package evaluation.

This application entry point fixes the version-one observation encoder.
Callers must independently verify authority acquisition and report mapping.
"""

import typing as typ

from jobsworth import inventory_binding, inventory_keys, package_outcomes
from jobsworth.inventory_binding import Evidence, InventoryResult

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.package_publication import SelectedPackagePolicy
    from jobsworth.policy import Configuration, Target


def coverage_key(repository: str, target: Target, capability: str) -> str:
    """Bind observations to an exact claim without exposing private paths.

    Returns
    -------
    str
        A versioned digest, unchanged for example by display ID changes.
    """
    return inventory_keys.encode(
        inventory_binding.identity(repository, target, capability)
    )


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
    inventory, batch = inventory_binding.bind(
        config, evidence, policy, inventory_keys.encode
    )
    result = package_outcomes.evaluate_batch(batch, policy.selection, policy.local, now)
    return InventoryResult(evidence, inventory, result)
