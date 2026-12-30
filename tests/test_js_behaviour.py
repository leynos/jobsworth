"""Demonstrate workspace admission through the public npm entry point.

Drive the npm adapter through behavioural scenarios and reordered wire
records, checking both evidence gaps and reachability.
"""

import json

from pytest_bdd import given, parsers, scenarios, then, when

from jobsworth.js_graph import Inventory
from jobsworth.js_inventory import admit_npm

scenarios("features/js_inventory.feature")

type Inputs = tuple[dict[str, bytes], bytes]


@given(
    "a workspace with runtime app and development tool both using shared",
    target_fixture="inputs",
)
def shared_workspace() -> Inputs:
    """Construct an installed graph with one shared dependency.

    Returns
    -------
    Inputs
        The manifest and matching lock bytes.
    """
    root = {"dependencies": {"app": "*"}, "devDependencies": {"tool": "*"}}
    rows: dict[str, object] = {"": root, "node_modules/shared": {"version": "1.0.0"}}
    for name in ("app", "tool"):
        rows[f"node_modules/{name}"] = {
            "version": "1.2.0",
            "dependencies": {"shared": "*"},
        }
    return {".": json.dumps(root).encode()}, json.dumps({
        "lockfileVersion": 3,
        "packages": rows,
    }).encode()


@given(parsers.parse("an invalid workspace with {problem}"), target_fixture="inputs")
def invalid_workspace(problem: str) -> Inputs:
    """Select the specified invalid workspace.

    Parameters
    ----------
    problem : str
        Scenario label selecting an invalid declaration.

    Returns
    -------
    Inputs
        Manifest and lock bytes for one rejection.
    """
    if problem == "missing owner":
        return {
            ".": b'{"workspaces":["web"]}'
        }, b'{"lockfileVersion":3,"packages":{"":{}}}'
    return {".": b"{}"}, b'{"lockfileVersion":2}'


@when("the supported lock is admitted", target_fixture="outcome")
def admit(inputs: Inputs) -> Inventory:
    """Apply the supported profile to supplied bytes.

    Parameters
    ----------
    inputs : Inputs
        Supplied manifest map and lock bytes.

    Returns
    -------
    Inventory
        The observed decision.
    """
    return admit_npm(*inputs)


@then("shared at 1.0.0 belongs to both categories of that owner")
def shared(outcome: Inventory) -> None:
    """Prove both root categories retain the same exact installed version.

    Parameters
    ----------
    outcome : Inventory
        Inventory produced by the scenario.
    """
    assert {
        (row.owner, row.category, row.package.version)
        for row in outcome.rows
        if row.package.name == "shared"
    } == {(".", "runtime", "1.0.0"), (".", "development", "1.0.0")}, (
        "shared dependency lost a category"
    )


@then(parsers.parse("no package rows survive the {reason} failure"))
def atomic_error(outcome: Inventory, reason: str) -> None:
    """Check atomic structural rejection.

    Parameters
    ----------
    outcome : Inventory
        Inventory produced by the scenario.
    reason : str
        Expected diagnostic code.
    """
    assert outcome == Inventory(errors=(reason,)), "unexpected structural result"


def test_replay_with_reordered_records() -> None:
    """Check exact missing metadata and row counts under reordered input."""
    fixtures = [
        (shared_workspace(), ("missing-integrity", "missing-source"), 4),
        (invalid_workspace("missing owner"), ("ownership",), 0),
        (invalid_workspace("legacy lock"), ("unsupported-version",), 0),
    ]
    for (manifests, lock), codes, count in fixtures:
        raw = json.loads(lock)
        replay = json.dumps(raw, sort_keys=True, indent=2).encode()
        original = dict(reversed(manifests.items()))
        expected = admit_npm(manifests, lock)
        assert expected.errors == codes, "incorrect evidence gaps"
        assert len(expected.rows) == count, "unexpected reachable package count"
        assert replay != lock, "replay did not change serialization"
        assert admit_npm(original, replay) == expected, "ordering changed inventory"
