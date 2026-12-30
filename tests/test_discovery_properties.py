"""Check discovery against independent set and byte-count oracles.

The domain sees only valid Terraform targets here. The traversal adapter sees
a virtual entry stream backed by real files for readability checks.
"""

import contextlib
import os
import pathlib
import tempfile
import types

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from jobsworth import discovery, discovery_files, policy

_STEM = st.text(alphabet="abcde", min_size=1, max_size=6)


@given(
    roots=st.lists(_STEM, min_size=1, max_size=8, unique=True),
    data=st.data(),
)
def test_inventory_differences(roots: list[str], data: st.DataObject) -> None:
    """Compare arbitrary missing and extra files regardless of traversal order."""
    declared = [f"{root}/main.tf" for root in roots]
    targets = tuple(
        policy.Target(root, root, (path,), "terraform-v1", ("configuration",))
        for root, path in zip(roots, declared, strict=True)
    )
    choices = declared + [f"{root}/other.tf" for root in roots]
    selected = data.draw(st.lists(st.sampled_from(choices), unique=True))
    observed = tuple(selected)
    actual = discovery.reconcile(targets, observed)
    missing = set(declared).difference(selected)
    extra = set(selected).difference(declared)
    expected = [discovery.Gap("missing", path) for path in missing]
    expected.extend(discovery.Gap("unexpected", path) for path in extra)
    assert actual.diagnostics == tuple(sorted(expected)), "incorrect set differences"
    assert actual.observed == tuple(sorted(selected)), "observation drift"
    assert bool(actual.diagnostics) == (set(selected) != set(declared)), (
        "false agreement"
    )
    permutation = tuple(data.draw(st.permutations(selected)))
    assert discovery.reconcile(targets, permutation) == actual, "order dependence"


def test_repeated_observations() -> None:
    """Repeating one input must not yield an apparently exact inventory."""
    path = "app/main.tf"
    target = policy.Target("app", "app", (path,), "terraform-v1", ("configuration",))
    result = discovery.reconcile((target,), (path, path))
    assert result.diagnostics == (discovery.Gap("duplicate_path"),), "duplicate lost"


@settings(max_examples=12, deadline=None)
@given(
    names=st.lists(
        st.text(alphabet="abé猫", min_size=1, max_size=18),
        min_size=1,
        max_size=5,
        unique=True,
    ),
    wide=st.booleans(),
    overflow=st.booleans(),
)
def test_generated_budgets(names: list[str], *, wide: bool, overflow: bool) -> None:
    """Check independent count and byte caps with heterogeneous entry names."""
    batch = [name + ("é" * 48 if wide else "") for name in names]
    size = sum(len(os.fsencode(name)) for name in batch)
    repetitions = min(20_000 // len(batch), (1 << 20) // size) + int(overflow)
    stream = batch * repetitions
    exceeds = len(stream) > 20_000 or sum(len(os.fsencode(n)) for n in stream) > 1 << 20
    entries = [types.SimpleNamespace(name=name) for name in batch] * repetitions
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        for name in batch:
            (root / name).touch()
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(os, "scandir", lambda _: contextlib.nullcontext(entries))
            result = discovery_files.enumerate_inputs(root)
    if exceeds:
        assert result == ((), (discovery.Gap("inventory_limit"),)), "prefix escaped"
    else:
        assert result == (tuple(sorted(stream)), ()), "valid entries lost"
