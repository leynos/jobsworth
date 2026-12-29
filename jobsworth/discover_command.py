"""Expose local file reconciliation as private deterministic JSON."""

import json
import pathlib

from jobsworth import discovery, discovery_files, policy, toml_adapter


def _configuration(path: str) -> policy.Configuration | None:
    """Admit only configuration documents.

    Returns
    -------
    policy.Configuration | None
        For example, a ledger returns None.
    """
    try:
        text = discovery_files.read_configuration(pathlib.Path(path))
        document = toml_adapter.decode_document(text)
    except OSError, ValueError, RecursionError, toml_adapter.InvalidDocumentError:
        return None
    return document if isinstance(document, policy.Configuration) else None


def discover(root: str = "", *, config: str = "") -> None:
    """Reconcile ROOT with --config FILE without verifying execution coverage.

    Run jobsworth discover . --config jobsworth.toml for JSON inventory.

    Raises
    ------
    SystemExit
        Return two for incomplete inventory and three for invalid configuration.
    """
    configuration = _configuration(config)
    if not root or configuration is None:
        inventory = discovery.Inventory((), (discovery.Gap("invalid_configuration"),))
        status = 3
    else:
        paths, traversal = discovery_files.enumerate_inputs(pathlib.Path(root))
        result = discovery.reconcile(configuration.targets, paths)
        inventory = result.with_traversal(traversal)
        status = 2 if inventory.diagnostics else 0
    print(json.dumps(discovery.document(inventory), sort_keys=True))
    if status:
        raise SystemExit(status)


def invalid_request() -> None:
    """Emit a private inventory response, for example after an unknown flag."""
    inventory = discovery.Inventory((), (discovery.Gap("invalid_request"),))
    print(json.dumps(discovery.document(inventory), sort_keys=True))
