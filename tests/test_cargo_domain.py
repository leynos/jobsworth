"""Check admitted identities without using Cargo metadata or lock adapters.

The finite model assigns each generated peer an independent membership label.
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth import cargo_binding as binding

_DIGEST = "a" * 64


@given(
    st.lists(st.sampled_from(["selected", "locked", "unused"]), min_size=1, max_size=8)
)
def test_membership(labels: list[str]) -> None:
    """Identical versions at distinct sources retain independent statuses."""
    peers = [
        binding.Reference("lib", "1.0.0", f"registry+https://host{i}.example/index")
        for i in range(len(labels))
    ]
    unused = frozenset(
        p for p, label in zip(peers, labels, strict=True) if label == "unused"
    )
    lock = binding.Inventory(_DIGEST, frozenset(peers) - unused, unused)
    selected = tuple(
        binding.SelectedPackage(str(i), peers[i])
        for i, label in enumerate(labels)
        if label == "selected"
    )
    selection = binding.Selection(_DIGEST, selected)
    for i, label in enumerate(labels):
        expected = {
            "selected": binding.Binding(binding.State.SELECTED, str(i)),
            "locked": binding.Binding(binding.State.LOCK_ONLY),
            "unused": binding.Binding(binding.State.UNKNOWN),
        }[label]
        assert binding.select_reference(peers[i], lock, selection) == expected, (
            "Identity drift"
        )


@given(
    st.lists(st.sampled_from(["pkg", "src", ".", "..", ""]), max_size=4),
    st.sampled_from(["Cargo.toml", "cargo.toml", "README"]),
)
def test_manifest(parts: list[str], filename: str) -> None:
    """A path must consist only of admitted components and the manifest."""
    path = "/work/" + "/".join([*parts, filename])
    if filename == "Cargo.toml" and set(parts) <= {"pkg", "src"}:
        assert binding.LocalManifest(path, "/work").path == path, "Manifest changed"
    else:
        with pytest.raises(binding.InvalidIdentityError):
            binding.LocalManifest(path, "/work")


def test_duplicate_identity() -> None:
    """binding.Selection rejects duplicates before lookup can lose an identifier."""
    key = binding.Reference("lib", "1.0.0", "registry+https://example.com/index")
    with pytest.raises(binding.InvalidIdentityError):
        binding.Selection(
            _DIGEST,
            (binding.SelectedPackage("a", key), binding.SelectedPackage("b", key)),
        )


def test_package_invariants() -> None:
    """Reject missing local paths and contradictory external evidence."""
    local = binding.Reference("lib", "1.0.0")
    external = binding.Reference("lib", "1.0.0", "registry+https://example.com/index")
    path = binding.LocalManifest("/work/Cargo.toml", "/work")
    with pytest.raises(binding.InvalidIdentityError):
        binding.SelectedPackage("one", local)
    with pytest.raises(binding.InvalidIdentityError):
        binding.SelectedPackage("one", external, path)
    with pytest.raises(binding.InvalidIdentityError):
        binding.SelectedPackage("", external)
    with pytest.raises(binding.InvalidIdentityError):
        binding.SelectedPackage(
            "local", binding.Reference("lib", "1.0.0", None, path.path), path
        )
    with pytest.raises(binding.InvalidIdentityError):
        binding.Selection(
            _DIGEST,
            (
                binding.SelectedPackage("one", external),
                binding.SelectedPackage("one", local, path),
            ),
        )


def test_local_selection_requires_lock_membership() -> None:
    """A matching manifest cannot compensate for a missing local lock key."""
    local = binding.Reference("lib", "1.0.0")
    manifest = binding.LocalManifest("/work/Cargo.toml", "/work")
    package = binding.SelectedPackage("local", local, manifest)
    selection = binding.Selection(_DIGEST, (package,))
    ref = binding.Reference(local.name, local.version, None, manifest.path)
    other = binding.Reference("peer", "1.0.0")
    for key, expected in (
        (local, binding.State.SELECTED),
        (other, binding.State.UNKNOWN),
    ):
        lock = binding.Inventory(_DIGEST, frozenset({key}), frozenset())
        result = binding.select_reference(ref, lock, selection)
        assert result.state is expected, "Manifest identity bypassed lock membership"
