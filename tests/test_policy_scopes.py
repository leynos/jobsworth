"""Check exact identities, the conjunction truth table and selector order.

Admitted scope fixtures exercise missing group definitions, unreferenced
memberships and the complete three-dimensional reason order.
"""

import dataclasses
import itertools

import hypothesis
import pytest
from hypothesis import strategies as st

from jobsworth.policy_scopes import (
    ScopeContext,
    ScopeResult,
    combine_statuses,
    match_scope,
)
from tests import test_authority, test_authority_properties
from tests.scope_support import admitted_scope


def test_repository_scope_excludes_unrelated_repository() -> None:
    """An exact repository selector cannot include another repository."""
    scope = admitted_scope(
        kind="repository",
        repositories=("github.com/example/one",),
        target_paths=(),
        profiles=(),
    )
    context = ScopeContext("github.com/example/two", ".", "cargo-locked-v1")
    assert match_scope(scope, context).status == "unmatched", "Wrong repo"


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
    scope = admitted_scope(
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
    scope = admitted_scope(kind="global", target_paths=(".",), profiles=("cargo",))
    context = ScopeContext("github.com/a/b", root, profile)
    assert match_scope(scope, context).status == status, "Wrong context"


@hypothesis.given(
    st.lists(
        st.sampled_from(["github.com/a/b", "github.com/a/c"]), min_size=1, max_size=10
    )
)
def test_repository_selector_order_is_irrelevant(repositories: list[str]) -> None:
    """Exact set membership is independent of ordering and duplication."""
    scope = admitted_scope(
        kind="repository",
        repositories=tuple(repositories),
        target_paths=(),
        profiles=(),
    )
    result = match_scope(scope, ScopeContext("github.com/a/b", ".", "cargo"))
    expected = "matched" if "github.com/a/b" in set(repositories) else "unmatched"
    assert result.status == expected, "Scope differs from set membership"
    scope = dataclasses.replace(scope, repositories=tuple(reversed(repositories)))
    context = ScopeContext("github.com/a/b", ".", "cargo")
    assert match_scope(scope, context) == result, "Wrong permutation"


def test_unknown_only_context_cannot_match_global_scope() -> None:
    """All three dimensions remain visible when context is missing."""
    scope = admitted_scope(kind="global", target_paths=(), profiles=())
    result = match_scope(scope, ScopeContext(None, None, None))
    assert result.status == "unknown", "Global scope admitted absent facts"
    expected = ("repository:unknown", "target:unknown", "profile:unknown")
    assert result.reasons == expected, "Missing reasons"


def test_known_group_alternative_wins_over_missing_definition() -> None:
    """One known alternative establishes OR membership without guesswork."""
    scope = admitted_scope(
        kind="group", groups=("missing", "team"), target_paths=(), profiles=()
    )
    context = ScopeContext("github.com/a/b", ".", "cargo")
    groups = (("team", ("github.com/a/b",)),)
    assert match_scope(scope, context, groups).status == "matched", "Wrong group"


def test_admitted_fixture_preserves_target_dimensions() -> None:
    """The real codec bridge preserves exact restricted dimensions."""
    scope = admitted_scope("global", target_paths=("service",), profiles=("cargo",))
    assert scope.target_paths == ("service",), "Bridge changed target root"
    assert scope.profiles == ("cargo",), "Bridge changed selected profile"
    other_root = ScopeContext("github.com/a/b", "other", "cargo")
    other_profile = ScopeContext("github.com/a/b", "service", "other")
    assert match_scope(scope, other_root).status == "unmatched", "Wrong root"
    assert match_scope(scope, other_profile).status == "unmatched", "Wrong profile"


def test_local_scope_requires_trusted_local_repository() -> None:
    """Local scope cannot infer an absent repository authority binding."""
    scope = admitted_scope("local", target_paths=(".",), profiles=("cargo",))
    result = match_scope(scope, ScopeContext("github.com/a/b", ".", "cargo"))
    assert result.status == "unknown", "Missing local authority matched"
    assert result.reasons == ("repository:unknown",), "Wrong local reason"


@pytest.mark.parametrize("kind", ["repository", "global"])
def test_bridge_rejects_invalid_policy_or_decoded_type(
    kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The typed bridge enforces both policy and decoder contracts."""
    if kind == "global":
        monkeypatch.setattr("tests.scope_support.decode_document", lambda _: None)
    with pytest.raises(ValueError, match="Scope fixture"):
        admitted_scope(kind)


_REPOSITORY = "github.com/a/b"
_OTHER = "github.com/a/c"


@pytest.mark.parametrize("kind", ["global", "repository", "local", "group"])
@pytest.mark.parametrize("root", [".", "service"])
def test_scope_context_product(kind: str, root: str) -> None:
    """Compare every dimension and the ordered failure reasons independently."""
    scope = admitted_scope(
        kind=kind,
        repositories=(_REPOSITORY,),
        groups=("team",),
        target_paths=(root,),
        profiles=("cargo",),
    )
    selectors = (_REPOSITORY, root, "cargo")
    names = ("repository", "target", "profile")
    for facts in itertools.product(
        (_REPOSITORY, _OTHER, _REPOSITORY + "c", _REPOSITORY + "/sub", None),
        (root, "crate", "service/sub", "service2", None),
        ("cargo", "uv", None),
    ):
        result = match_scope(
            scope, ScopeContext(*facts, _REPOSITORY), (("team", (_REPOSITORY,)),)
        )
        expected = []
        for name, fact, selector in zip(names, facts, selectors, strict=True):
            if fact is None:
                expected.append(name + ":unknown")
            elif fact != selector and (name, kind) != ("repository", "global"):
                expected.append(name + ":unmatched")
        assert result.reasons == tuple(expected), "wrong dimension order or reason"
        veto = any(reason.endswith(":unmatched") for reason in expected)
        status = "unmatched" if veto else "unknown" if expected else "matched"
        assert result.status == status, "missing or contradictory evidence mishandled"


@pytest.mark.parametrize("names", [("one",), ("two",), ("one", "two"), ("two", "one")])
def test_referenced_membership_product(names: tuple[str, ...]) -> None:
    """Only referenced group facts may prove membership or complete exclusion."""
    scope = admitted_scope("group", groups=names)
    context = ScopeContext(_REPOSITORY, ".", "cargo")
    alternatives = (None, (_OTHER,), (_REPOSITORY,))
    for first, second in itertools.product(alternatives, repeat=2):
        table = {"one": first, "two": second, "outside": (_REPOSITORY,)}
        groups = tuple((k, v) for k, v in table.items() if v is not None)
        selected = {table[name] for name in names}
        if (_REPOSITORY,) in selected:
            expected = "matched"
        elif None in selected:
            expected = "unknown"
        else:
            expected = "unmatched"
        result = match_scope(scope, context, groups)
        assert result.status == expected, "unreferenced or undefined group mishandled"
        reasons = () if expected == "matched" else ("repository:" + expected,)
        assert result.reasons == reasons, "incorrect repository diagnostic"


@pytest.mark.parametrize("targets", list(itertools.permutations((".", "crate"))))
@pytest.mark.parametrize("profiles", list(itertools.permutations(("cargo", "uv"))))
@pytest.mark.parametrize("members", list(itertools.permutations((_REPOSITORY, _OTHER))))
def test_acquired_scope_order(
    targets: tuple[str, ...], profiles: tuple[str, ...], members: tuple[str, ...]
) -> None:
    """Compare every ordering with a fixed set of eligible identity triples."""
    literal = ", ".join(f'"{member}"' for member in members).encode()
    snapshot = test_authority_properties.snapshot_for_index(
        test_authority.INDEX.replace(b'"github.com/example/product"', literal)
    )
    scope = admitted_scope(
        "group", groups=("products",), target_paths=targets, profiles=profiles
    )
    eligible = set(
        itertools.product((_REPOSITORY, _OTHER), (".", "crate"), ("cargo", "uv"))
    )
    for facts in itertools.product(
        (*members, "github.com/example/outside"),
        (*targets, "elsewhere"),
        (*profiles, "bun"),
    ):
        context = ScopeContext(*facts)
        reasons = tuple(
            reason
            for excluded, reason in (
                (facts[0] == "github.com/example/outside", "repository:unmatched"),
                (facts[1] == "elsewhere", "target:unmatched"),
                (facts[2] == "bun", "profile:unmatched"),
            )
            if excluded
        )
        expected = ScopeResult("matched" if facts in eligible else "unmatched", reasons)
        # Acquisition sorts members. Also pass each permutation unchanged.
        direct = match_scope(scope, context, (("products", members),))
        acquired = match_scope(scope, context, snapshot.groups)
        assert direct == expected, "member order changed the matcher result"
        assert acquired == expected, "index order changed the acquired result"


@pytest.mark.parametrize(
    ("repository", "root", "reason"),
    [
        ("github.com/a/bc", "service", "repository:unmatched"),
        ("github.com/a/b/sub", "service", "repository:unmatched"),
        ("github.com/a/b", "service/sub", "target:unmatched"),
        ("github.com/a/b", "service2", "target:unmatched"),
    ],
)
def test_scope_prefix_siblings(repository: str, root: str, reason: str) -> None:
    """A shared prefix or nested root never widens an exact selector."""
    scope = admitted_scope(
        "repository", repositories=("github.com/a/b",), target_paths=("service",)
    )
    result = match_scope(scope, ScopeContext(repository, root, "cargo"))
    assert result.status == "unmatched", "Prefix accepted as an exact match"
    assert result.reasons == (reason,), "Wrong dimension rejected"
