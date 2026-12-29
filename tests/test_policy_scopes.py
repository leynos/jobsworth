"""Exact scope matching rejects unrelated repository identities."""

import itertools
import types

import hypothesis
import pytest
from hypothesis import strategies as st

from jobsworth.policy_scopes import ScopeContext, combine_statuses, match_scope


def test_repository_scope_excludes_unrelated_repository() -> None:
    """An exact repository selector cannot include another repository."""
    scope = types.SimpleNamespace(
        kind="repository",
        repositories=("github.com/example/one",),
        target_paths=(),
        profiles=(),
    )
    context = ScopeContext("github.com/example/two", ".", "cargo-locked-v1")
    assert match_scope(scope, context).status == "unmatched", (
        "Unrelated repository matched"
    )


@pytest.mark.parametrize(
    "statuses", list(itertools.product(("matched", "unmatched", "unknown"), repeat=3))
)
def test_conjunction_truth_table(statuses: tuple[str, ...]) -> None:
    """Every conjunction class has an explicit independent oracle."""
    expected = "matched"
    for value in statuses:
        if value == "unmatched":
            expected = "unmatched"
            break
        if value == "unknown":
            expected = "unknown"
    assert combine_statuses(statuses) == expected, "Conjunction differs from oracle"


@pytest.mark.parametrize(
    ("kind", "repository", "groups", "expected"),
    [
        ("global", "github.com/a/b", (), "matched"),
        ("repository", "github.com/a/b", (), "matched"),
        ("repository", "github.com/a/c", (), "unmatched"),
        ("group", "github.com/a/b", (("team", ("github.com/a/b",)),), "matched"),
        ("group", "github.com/a/c", (("team", ("github.com/a/b",)),), "unmatched"),
        ("group", "github.com/a/c", (), "unknown"),
        ("local", "github.com/a/b", (), "matched"),
        ("local", "github.com/a/c", (), "unmatched"),
    ],
)
def test_scope_classes(
    kind: str, repository: str, groups: tuple, expected: str
) -> None:
    """Positive and negative witnesses exercise each supported scope kind."""
    scope = types.SimpleNamespace(
        kind=kind,
        repositories=("github.com/a/b",),
        groups=("team",),
        target_paths=(".",),
        profiles=("cargo",),
    )
    result = match_scope(
        scope, ScopeContext(repository, ".", "cargo", "github.com/a/b"), groups
    )
    assert result.status == expected, "Scope class contract differs"


@pytest.mark.parametrize(
    ("root", "profile", "status"),
    [(None, "cargo", "unknown"), ("other", None, "unmatched"), (".", None, "unknown")],
)
def test_missing_facts_preserve_known_mismatch(
    root: str | None, profile: str | None, status: str
) -> None:
    """A false dimension dominates a missing independent dimension."""
    scope = types.SimpleNamespace(
        kind="global", target_paths=(".",), profiles=("cargo",)
    )
    assert (
        match_scope(scope, ScopeContext("github.com/a/b", root, profile)).status
        == status
    ), "Missing context incorrectly matches"


@hypothesis.given(
    st.lists(
        st.sampled_from(["github.com/a/b", "github.com/a/c"]), min_size=1, max_size=10
    )
)
def test_repository_selector_order_is_irrelevant(repositories: list[str]) -> None:
    """Exact set membership is independent of ordering and duplication."""
    scope = types.SimpleNamespace(
        kind="repository",
        repositories=tuple(repositories),
        target_paths=(),
        profiles=(),
    )
    result = match_scope(scope, ScopeContext("github.com/a/b", ".", "cargo"))
    expected = "matched" if "github.com/a/b" in set(repositories) else "unmatched"
    assert result.status == expected, "Scope differs from set membership"
    scope.repositories = tuple(reversed(repositories))
    assert match_scope(scope, ScopeContext("github.com/a/b", ".", "cargo")) == result, (
        "Selector permutation changed result"
    )


def test_unknown_only_context_cannot_match_global_scope() -> None:
    """All three dimensions remain visible when context is missing."""
    scope = types.SimpleNamespace(kind="global", target_paths=(), profiles=())
    result = match_scope(scope, ScopeContext(None, None, None))
    assert result.status == "unknown", "Global scope admitted absent facts"
    assert result.reasons == (
        "repository:unknown",
        "target:unknown",
        "profile:unknown",
    ), "Missing dimensions were hidden"


def test_known_group_alternative_wins_over_missing_definition() -> None:
    """One known alternative establishes OR membership without guesswork."""
    scope = types.SimpleNamespace(
        kind="group", groups=("missing", "team"), target_paths=(), profiles=()
    )
    context = ScopeContext("github.com/a/b", ".", "cargo")
    groups = (("team", ("github.com/a/b",)),)
    assert match_scope(scope, context, groups).status == "matched", (
        "Known alternative member did not match"
    )
