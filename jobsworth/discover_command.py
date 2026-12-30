"""Connect the discovery command registered in cli.py to inventory queries.

Use toml_adapter to admit policy configuration and discovery_files to supply
observations to discovery. Render the private envelope and choose discovery
exit status here so the domain does not depend on the command protocol.
"""

import collections.abc as cabc
import dataclasses
import json
import pathlib
import typing as typ

from jobsworth import discovery, discovery_files, discovery_io, policy, toml_adapter


def _document(inventory: discovery.Inventory) -> dict[str, object]:
    """Prepare the private inventory contract.

    Returns
    -------
    dict[str,object]
        Even exact agreement leaves coverage unverified.
    """
    return {
        "schema_version": 1,
        "coverage": "unverified",
        **dataclasses.asdict(inventory),
    }


type Reader = cabc.Callable[[pathlib.Path], str]
type Source = cabc.Callable[
    [pathlib.Path], tuple[tuple[str, ...], tuple[discovery.Gap, ...]]
]


type ConfigurationFailure = (
    discovery_io.ReadFailure | typ.Literal["io", "parse", "wrong_kind"]
)


def admit_configuration(
    path: str, reader: Reader
) -> policy.Configuration | ConfigurationFailure:
    """Return a precise internal reason for callers diagnosing admission.

    Returns
    -------
    policy.Configuration | ConfigurationFailure
        A validated configuration or a fixed reason, e.g. wrong_kind for a ledger.
    """
    try:
        text = reader(pathlib.Path(path))
        document = toml_adapter.decode_document(text)
    except discovery_io.ConfigurationReadError as error:
        return error.reason
    except OSError:
        return "io"
    except ValueError, RecursionError, toml_adapter.InvalidDocumentError:
        return "parse"
    return document if isinstance(document, policy.Configuration) else "wrong_kind"


def discover(
    root: str,
    *,
    config: str,
    reader: Reader | None = None,
    source: Source | None = None,
) -> tuple[discovery.Inventory, int]:
    """Reconcile a supplied inventory without emitting output.

    Returns
    -------
    tuple[discovery.Inventory, int]
        For example, an unreadable configuration yields an empty result and 3.
    """
    configuration = admit_configuration(
        config, discovery_io.read_configuration if reader is None else reader
    )
    if not root or not isinstance(configuration, policy.Configuration):
        # The public protocol conceals even whether a private file exists.
        inventory = discovery.Inventory((), (discovery.Gap("invalid_configuration"),))
        status = 3
    else:
        enumerate_paths = discovery_files.enumerate_inputs if source is None else source
        paths, traversal = enumerate_paths(pathlib.Path(root))
        result = discovery.reconcile(configuration.targets, paths)
        inventory = result.with_traversal(traversal)
        status = 2 if inventory.diagnostics else 0
    return inventory, status


def run_discovery(root: str = "", *, config: str = "") -> None:
    """Reconcile ROOT with --config FILE without verifying execution coverage.

    Run jobsworth discover . --config jobsworth.toml for JSON inventory.

    Raises
    ------
    SystemExit
        Return two for incomplete inventory and three for invalid configuration.
    """
    inventory, status = discover(root, config=config)
    print(json.dumps(_document(inventory), sort_keys=True))
    if status:
        raise SystemExit(status)


def emit_failure(code: str) -> None:
    """Emit a private inventory response, for example after an unknown flag."""
    inventory = discovery.Inventory((), (discovery.Gap(code),))
    print(json.dumps(_document(inventory), sort_keys=True))
