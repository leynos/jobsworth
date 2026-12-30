"""Compare the Python selector with repeated relational closure per group.

The oracle operates on generated requirements before conversion to inventory
nodes, so neither the selector's marker dispatch nor its queue defines truth.
"""

import typing as typ
from functools import partial

from hypothesis import given
from hypothesis import strategies as st

from jobsworth.python_inventory import Edge, Node, Package, RegistrySource, select


class Rule(typ.NamedTuple):
    """One direct dependency of a node or of its optional SQL partition."""

    owner: str
    target: str
    requested: str
    marker: str
    optional: bool = False


_ROOTS = {"runtime": "app", "dev": "tool", "docs": "manual"}
_NAMES = (*_ROOTS.values(), "shared", "leaf", "plugin")
_RULES = st.builds(
    Rule,
    st.sampled_from(_NAMES),
    st.sampled_from(("shared", "leaf", "plugin")),
    st.sampled_from(("", "sql")),
    st.sampled_from(("", "linux", "sql")),
    optional=st.booleans(),
)


def _matches(marker: str, platform: str, extra: str) -> bool:
    """Bind the platform at graph construction and the extra at traversal.

    Returns
    -------
    bool
        Whether a platform or extra requirement holds for this activation.
    """
    if marker == "linux":
        return platform == "linux"
    return extra == marker


def _graph(rules: list[Rule], platform: str) -> dict[str, Node]:
    """Build the selector input with typed edges and bound predicates.

    Returns
    -------
    dict[str, Node]
        All nodes, including unreachable packages.
    """
    edges: dict[tuple[str, bool], list[Edge]] = {}
    for rule in rules:
        predicate = partial(_matches, rule.marker, platform) if rule.marker else None
        extras = frozenset({rule.requested}) if rule.requested else frozenset()
        edge = Edge(rule.target, extras, predicate)
        edges.setdefault((rule.owner, rule.optional), []).append(edge)
    source = RegistrySource("https://example.org/simple")
    return {
        name: Node(
            name,
            "1.0",
            source,
            tuple(edges.get((name, False), ())),
            {"sql": tuple(edges.get((name, True), ()))},
        )
        for name in _NAMES
    }


def _closure(rules: list[Rule], platform: str, root: str) -> dict[str, set[str]]:
    """Saturate raw requirements for just one root until no activation changes.

    Returns
    -------
    dict[str, set[str]]
        Each reachable name and its requested extras.
    """
    reached: dict[str, set[str]] = {root: set()}
    while True:
        previous = {name: extras.copy() for name, extras in reached.items()}
        for rule in rules:
            if rule.owner in previous:
                _follow(rule, platform, previous[rule.owner], reached)
        if previous == reached:
            return reached


def _follow(
    rule: Rule, platform: str, active: set[str], reached: dict[str, set[str]]
) -> None:
    """Propagate a reachable owner's raw requirement when its conditions hold."""
    needs_sql = rule.optional or rule.marker == "sql"
    if needs_sql and "sql" not in active:
        return
    if rule.marker == "linux" and platform != "linux":
        return
    extras = reached.setdefault(rule.target, set())
    if rule.requested:
        extras.add(rule.requested)


def _assert_membership(
    package: Package, expected: dict[str, dict[str, set[str]]]
) -> None:
    """Compare direct and transitive origins independently of extras."""
    groups = {g for g, items in expected.items() if package.name in items}
    direct = {g for g, name in _ROOTS.items() if package.name == name}
    extras = {e for g in groups for e in expected[g][package.name]}
    assert package.groups == groups, "Group membership leaked across roots"
    assert package.direct_groups == direct, "Direct membership changed"
    assert package.extras == extras, "Requested extras differ"
    if package.name == "tool":
        assert "runtime" not in package.groups, "Development-only node reached"


@given(st.lists(_RULES, max_size=16), st.sampled_from(("linux", "win32")))
def test_group_closure(generated: list[Rule], platform: str) -> None:
    """Independent group closures determine every membership in the union."""
    rules = [
        Rule("app", "shared", "", ""),
        Rule("tool", "shared", "sql", ""),
        Rule("shared", "plugin", "", "sql", optional=True),
        Rule("plugin", "shared", "", ""),
        Rule("manual", "leaf", "", "linux"),
        *generated,
    ]
    nodes = _graph(rules, platform)
    roots: dict[str, tuple[Edge, ...]] = {
        group: (Edge(name, frozenset(), None),) for group, name in _ROOTS.items()
    }
    expected: dict[str, dict[str, set[str]]] = {}
    for group, root in _ROOTS.items():
        expected[group] = _closure(rules, platform, root)
        alone = select(nodes, {group: roots[group]})
        assert {p.name: p.extras for p in alone} == expected[group], (
            "Isolated closure differs"
        )
    combined = select(nodes, roots)
    names = sorted(set().union(*expected.values()))
    assert [p.name for p in combined] == names, "Combined inventory differs"
    for package in combined:
        _assert_membership(package, expected)
