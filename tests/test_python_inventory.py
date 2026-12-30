"""Test typed inventory traversal without a lock or package parser.

Construct typed nodes and predicates directly to check python_inventory.select
without depending on manifest parsing or the caller's platform.
"""

import pytest

from jobsworth.python_inventory import (
    AdmissionError,
    Edge,
    GitSource,
    Node,
    RegistrySource,
    select,
)


def test_typed_graph() -> None:
    """A synthetic predicate and source values suffice for graph traversal."""
    git = GitSource("https://example.org/org/repo", "a" * 40)
    registry = RegistrySource("https://example.org/simple")
    child = Node("child", "1.0", registry, (), {})
    edge = Edge("child", frozenset(), lambda extra: extra == "sql")
    root = Node("root", "1.0", git, (edge,), {"sql": ()})
    nodes = {"root": root, "child": child}
    runtime = Edge("root", frozenset(), None)
    dev = Edge("root", frozenset({"sql"}), None)
    selected, parent = select(nodes, {"runtime": (runtime,), "dev": (dev,)})
    assert selected.source_identity == registry, "Registry identity changed"
    assert selected.groups == {"dev"}, "Predicate ignored extra"
    assert parent.source_identity == git, "Git revision lost"


def test_local_source_is_a_domain_failure() -> None:
    """A local root cannot appear in the selected package inventory."""
    root = Node("root", "1.0", None, (), {})
    with pytest.raises(AdmissionError, match=r"^local_dependency$"):
        select({"root": root}, {"runtime": (Edge("root", frozenset(), None),)})
