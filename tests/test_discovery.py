"""Inventory agreement and ownership regression witnesses."""

import dataclasses

import hypothesis as hp
import hypothesis.strategies as st
import pytest

from jobsworth import discovery as d
from jobsworth import policy

PAIR = ("Cargo.toml", "Cargo.lock")
TARGET = policy.Target(
    "root", ".", PAIR, "cargo-locked-v1", ("dependency-vulnerabilities",)
)


def result(*paths: str, targets: tuple[policy.Target, ...] = (TARGET,)) -> d.Inventory:
    """Evaluate an observed inventory.

    Returns
    -------
    d.Inventory
        For example, result(*PAIR) agrees.
    """
    return d.reconcile(targets, paths)


@hp.given(st.permutations((*PAIR, "other.txt")))
def test_order(paths: list[str]) -> None:
    """The canonical inventory excludes unrelated files."""
    actual = result(*paths)
    assert actual == d.Inventory(tuple(sorted(PAIR)), ()), "unexpected inventory"


@pytest.mark.parametrize(
    ("paths", "expected"),
    [
        (PAIR[:1], ("missing", "Cargo.lock")),
        ((*PAIR, "uv.lock"), ("unexpected", "uv.lock")),
        ((*PAIR, "bun.lockb"), ("unsupported", "bun.lockb")),
    ],
)
def test_gaps(paths: tuple[str, ...], expected: tuple[str, str]) -> None:
    """A missing declaration or an unowned observation fails precisely."""
    assert d.Gap(*expected) in result(*paths).diagnostics, "lost discrepancy"


def test_duplicate_ownership() -> None:
    """Separate display labels cannot make shared paths unambiguous."""
    other = dataclasses.replace(TARGET, identifier="second")
    actual = d.Gap("duplicate", "Cargo.lock")
    assert actual in result(*PAIR, targets=(TARGET, other)).diagnostics, (
        "duplicate owner lost"
    )


@pytest.mark.parametrize(
    ("profile", "inputs"),
    [
        ("go-mod-v1", ("go.mod", "go.sum")),
        ("terraform-v1", ("example.tf", "main.tf.json")),
        ("uv-locked-v1", ("pyproject.toml", "uv.lock")),
        ("bun-locked-v1", ("package.json", "bun.lock")),
        ("npm-locked-v1", ("package.json", "package-lock.json")),
        ("pnpm-locked-v1", ("package.json", "pnpm-lock.yaml")),
    ],
)
def test_profiles(profile: str, inputs: tuple[str, ...]) -> None:
    """Declared complete file sets reconcile."""
    target = dataclasses.replace(TARGET, inputs=inputs, profile=profile)
    has_gap = result(*inputs, targets=(target,)).diagnostics
    assert not has_gap, "accepted inputs rejected"


def test_workflows() -> None:
    """Direct workflow paths have exact ownership."""
    root = ".github/workflows"
    files = (root + "/a.yml", root + "/b.yaml")
    target = dataclasses.replace(
        TARGET, path=root, inputs=files, profile="github-actions-v1"
    )
    assert result(*files, targets=(target,)).observed == files, "workflow disappeared"
    assert not result(*files, targets=(target,)).diagnostics, "unexpected workflow gap"
    assert d.candidate("playbook.yaml") == "unsupported", "Ansible assumed supported"


def test_nested() -> None:
    """Ownership cannot be inferred for nested roots."""
    files = tuple("sub/" + p for p in PAIR)
    target = dataclasses.replace(TARGET, path="sub", inputs=files, identifier="sub")
    actual = d.Gap("workspace_unknown", "sub")
    assert actual in result(*PAIR, *files, targets=(TARGET, target)).diagnostics, (
        "nested ownership inferred"
    )


def test_missing_pair() -> None:
    """Deleting evidence and declaration together still leaves a gap."""
    target = dataclasses.replace(TARGET, inputs=PAIR[:1])
    actual = result(*PAIR[:1], targets=(target,)).diagnostics
    assert actual == (d.Gap("missing_pair", "Cargo.lock"),), "missing lock overlooked"


def test_wrong_profile() -> None:
    """Unsupported profile and incompatible root cannot pass."""
    target = dataclasses.replace(TARGET, profile="unknown")
    actual = result(*PAIR, targets=(target,)).diagnostics
    assert actual == (d.Gap("unknown_profile", "."),), "unknown profile overlooked"
    target = dataclasses.replace(TARGET, path="sub")
    actual = d.Gap("wrong_owner", "Cargo.toml")
    assert actual in result(*PAIR, targets=(target,)).diagnostics, (
        "wrong owner overlooked"
    )
    actual = result(targets=()).diagnostics
    assert actual == (d.Gap("empty_inventory"),), "empty inventory accepted"


def test_duplicate_project() -> None:
    """Different file lists do not make a canonical target distinct."""
    first = dataclasses.replace(TARGET, inputs=("a.tf",), profile="terraform-v1")
    second = dataclasses.replace(first, identifier="other", inputs=("b.tf",))
    inventory = result("a.tf", "b.tf", targets=(first, second))
    expected = (d.Gap("duplicate_target", "."),)
    assert inventory.diagnostics == expected, "target identity duplicated"
