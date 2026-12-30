"""Verify inventory agreement and ownership rules in discovery.reconcile."""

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
    inventory = result(*inputs, targets=(target,))
    assert not inventory.diagnostics, "accepted inputs rejected"
    assert inventory.observed == tuple(sorted(inputs)), "profile inventory changed"


def workflow_target(profile: str, *names: str) -> policy.Target:
    """Claim direct workflow-directory inputs using the requested profile.

    Returns
    -------
    policy.Target
        A target rooted at the workflow directory, for example for a.yml.
    """
    root = ".github/workflows"
    files = tuple(f"{root}/{name}" for name in names)
    return dataclasses.replace(TARGET, path=root, inputs=files, profile=profile)


def test_workflows() -> None:
    """Direct workflow paths have exact ownership."""
    target = workflow_target("github-actions-v1", "a.yml", "b.yaml")
    files = target.inputs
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


def test_overlapping_workflow_dependency() -> None:
    """Rooting a dependency profile in workflows cannot hide YAML ownership."""
    target = workflow_target("pnpm-locked-v1", "package.json", "pnpm-lock.yaml")
    files = target.inputs
    inventory = result(*files, targets=(target,))
    assert inventory.diagnostics == (d.Gap("ambiguous_kind", files[1]),), (
        "Workflow role hidden"
    )


@pytest.mark.parametrize("root", [".", "folder\u202e"])
def test_unsafe_declarations(root: str) -> None:
    """Declared paths must be safe after JSON decoding."""
    inputs = ("bad\u202e/Cargo.lock",) if root == "." else PAIR
    _assert_private_declaration(root, inputs, "\u202e")


def _assert_private_declaration(
    root: str, inputs: tuple[str, ...], private: str
) -> None:
    """Check that unsafe declarations fail without disclosing their names."""
    target = dataclasses.replace(TARGET, path=root, inputs=inputs)
    inventory = result(*PAIR, targets=(target,))
    assert d.Gap("unsafe_name") in inventory.diagnostics, "Unsafe name overlooked"
    assert all(private not in gap.path for gap in inventory.diagnostics), (
        "Unsafe path disclosed"
    )


def test_unsafe_input_preserves_safe_gaps() -> None:
    """An unsafe observation should not conceal an unrelated missing lock."""
    actual = result("Cargo.toml", "bad\u202e/package.json")
    assert actual.observed == ("Cargo.toml",), "Unsafe observation disclosed"
    assert d.Gap("unsafe_name") in actual.diagnostics, "Unsafe observation lost"
    assert d.Gap("missing", "Cargo.lock") in actual.diagnostics, (
        "Missing lock concealed"
    )


@pytest.mark.parametrize(
    ("manager", "lock", "extra"),
    [
        ("npm", "package-lock.json", "pnpm-lock.yaml"),
        ("pnpm", "pnpm-lock.yaml", "bun.lock"),
        ("bun", "bun.lock", "package-lock.json"),
    ],
)
def test_mixed_package_managers(manager: str, lock: str, extra: str) -> None:
    """The same manifest cannot establish ownership of an alternative lock."""
    pair = ("package.json", lock)
    target = dataclasses.replace(TARGET, inputs=pair, profile=f"{manager}-locked-v1")
    assert not result(*pair, targets=(target,)).diagnostics, "Valid pair rejected"
    actual = result(*pair, extra, targets=(target,))
    assert actual.diagnostics == (d.Gap("unexpected", extra),), (
        "Alternative lock accepted"
    )


def test_competing_manager_targets() -> None:
    """Two complete pairs cannot share their manifest even if all files exist."""
    npm = dataclasses.replace(
        TARGET, inputs=("package.json", "package-lock.json"), profile="npm-locked-v1"
    )
    bun = dataclasses.replace(
        TARGET,
        identifier="other",
        inputs=("package.json", "bun.lock"),
        profile="bun-locked-v1",
    )
    actual = result(*npm.inputs, "bun.lock", targets=(npm, bun))
    assert d.Gap("duplicate", "package.json") in actual.diagnostics, (
        "Shared manifest admitted"
    )


def test_distinct_nested_families() -> None:
    """Keep explicit, disjoint Python and Cargo claims independent."""
    files = ("sub/pyproject.toml", "sub/uv.lock")
    target = dataclasses.replace(
        TARGET, path="sub", inputs=files, profile="uv-locked-v1", identifier="sub"
    )
    actual = result(*PAIR, *files, targets=(TARGET, target))
    assert actual.observed == tuple(sorted((*PAIR, *files))), "lost declared file"
    assert not actual.diagnostics, "disjoint manifest families conflated"
    omitted = result(*PAIR, *files)
    expected = tuple(d.Gap("unexpected", name) for name in files)
    assert omitted.diagnostics == expected, "unowned Python inputs missed"


def test_backslash_declaration() -> None:
    """Reject ambiguous separators before echoing policy paths."""
    name = r"sub\Cargo.lock"
    assert d.unsafe_name(name), "backslash accepted"
    _assert_private_declaration(".", (name,), name)


@pytest.mark.parametrize(
    ("profile", "root", "path"),
    [
        ("terraform-v1", "app", "other/main.tf"),
        ("github-actions-v1", ".", ".github/workflows/a.yml"),
        ("github-actions-v1", "app", "app/main.tf.json"),
        ("terraform-v1", ".github/workflows", ".github/workflows/a.yml"),
    ],
)
def test_configuration_ownership(profile: str, root: str, path: str) -> None:
    """Reject wrong roots independently of wrong configuration kinds."""
    target = dataclasses.replace(TARGET, path=root, inputs=(path,), profile=profile)
    actual = result(path, targets=(target,))
    assert actual.diagnostics == (d.Gap("wrong_owner", path),), "owner accepted"


@pytest.mark.parametrize(
    "name",
    [
        "bun.lockb",
        "go.work",
        "go.work.sum",
        "yarn.lock",
        "pnpm-workspace.yaml",
        "npm-shrinkwrap.json",
        "poetry.lock",
        "Pipfile.lock",
    ],
)
def test_unsupported_names(name: str) -> None:
    """An unsupported lock or workspace marker needs its own diagnostic."""
    expected = (d.Gap("unexpected", name), d.Gap("unsupported", name))
    assert result(*PAIR, name).diagnostics == expected, (
        "unsupported input misclassified"
    )


@pytest.mark.parametrize(
    ("path", "kind"),
    [(".github/workflows/CI.YML", "github-actions-v1"), ("ci.YAML", "unsupported")],
)
def test_uppercase_yaml(path: str, kind: str) -> None:
    """Recognize YAML regardless of suffix case without changing path identity."""
    assert d.candidate(path) == kind, "upper-case YAML ignored"


def test_workspace_marker_in_workflows() -> None:
    """The workspace marker takes precedence over workflow suffix detection."""
    path = ".github/workflows/pnpm-workspace.yaml"
    assert d.candidate(path) == "unsupported", "Workspace marker became a workflow"
