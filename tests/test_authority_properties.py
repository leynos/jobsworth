"""Generate inputs to check jobsworth.authority invariants.

Hypothesis cases verify exact identities, ordering, group membership and
bounded reads across varied inputs.
"""

import typing as typ

import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from jobsworth.authority import acquire_snapshot
from jobsworth.authority_types import (
    OBJECT_LIMIT,
    AuthorityError,
    AuthoritySnapshot,
    canonical_path,
)
from tests.authority_support import INDEX, LEDGER, MemoryAuthority, git

if typ.TYPE_CHECKING:
    from pathlib import Path

    from jobsworth.git_authority import LocalGitAuthority


def snapshot_for_index(content: bytes) -> AuthoritySnapshot:
    """Acquire an index variant with otherwise unchanged central ledgers.

    Returns
    -------
    AuthoritySnapshot
        A complete transaction for the generated index bytes.
    """
    source = MemoryAuthority({
        "index.toml": content,
        "first.toml": LEDGER,
        "second.toml": LEDGER,
    })
    return acquire_snapshot(source, "main", "index.toml")


@given(
    st.lists(
        st.from_regex(r"github\.com/example/[a-z][a-z0-9]{0,8}", fullmatch=True),
        min_size=1,
        max_size=5,
        unique=True,
    )
)
def test_group_order_never_changes_membership(members: list[str]) -> None:
    """Every generated member order normalizes to the same exact group."""
    literal = ", ".join('"' + member + '"' for member in members).encode()
    content = INDEX.replace(b'"github.com/example/product"', literal)
    snapshot = snapshot_for_index(content)
    expected = (("products", tuple(sorted(members))),)
    assert snapshot.groups == expected, "group order changed"


@given(st.from_regex("[a-z][a-z0-9_]{0,20}", fullmatch=True))
def test_path_identity_rejects_noncanonical_mutations(segment: str) -> None:
    """Generated names preserve canonicality and the exact UTF-8 byte limit."""
    assert canonical_path(segment), "valid name rejected"
    assert not canonical_path("../" + segment), "traversal admitted"
    assert not canonical_path(segment + "/./" + segment), "alias admitted"
    assert canonical_path(segment[0] * 4096), "exact byte limit rejected"
    assert not canonical_path(segment[0] * 4097), "byte limit bypassed"


@pytest.mark.parametrize(
    ("path", "size"),
    [
        pytest.param("é" * 2048, 4096, id="two-byte-limit"),
        pytest.param("é" * 2049, 4098, id="two-byte-overflow"),
        pytest.param("é" * 2047 + "/a", 4096, id="mixed-limit"),
        pytest.param("é" * 2047 + "/ab", 4097, id="mixed-one-byte-over"),
    ],
)
def test_multibyte_path_limit(path: str, size: int) -> None:
    """Distinguish the wire byte limit from a Unicode character count."""
    assert len(path) < 4096, "fixture exceeds the character limit"
    assert len(path.encode("utf-8")) == size, "incorrect fixture byte length"
    assert canonical_path(path) is (size <= 4096), "wrong UTF-8 path admission"


@given(
    st.lists(
        st.from_regex("g[a-z]{1,6}", fullmatch=True),
        min_size=2,
        max_size=5,
        unique=True,
    )
)
@example(names=["gb", "ga"])
def test_group_declarations_have_canonical_order(names: list[str]) -> None:
    """Generated group declarations normalize independently of their order."""
    declarations = b"\n".join(
        f'{name} = ["github.com/example/product"]'.encode() for name in names
    )
    content = INDEX.replace(b'products = ["github.com/example/product"]', declarations)
    groups = snapshot_for_index(content).groups
    actual_names = tuple(name for name, _ in groups)
    assert actual_names == tuple(sorted(names)), "declaration order leaked"
    expected = ("github.com/example/product",)
    assert all(members == expected for _, members in groups), "group membership changed"


@pytest.fixture
def empty_object(
    git_repository: Path, git_source: LocalGitAuthority
) -> tuple[LocalGitAuthority, str]:
    """Store one immutable empty blob for generated read-limit admission.

    Returns
    -------
    tuple[LocalGitAuthority, str]
        A local object store and the identity of its zero-byte blob.
    """
    path = git_repository / "empty"
    path.write_bytes(b"")
    return git_source, git(git_repository, "hash-object", "-w", str(path))


# Generated calls only read the immutable object; Git process latency varies.
@settings(deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(limit=st.integers())
@example(limit=0)
@example(limit=OBJECT_LIMIT)
def test_object_limit_admission(
    empty_object: tuple[LocalGitAuthority, str], limit: int
) -> None:
    """Admit precisely the supported integer range for a valid empty blob."""
    source, object_id = empty_object
    if 0 <= limit <= OBJECT_LIMIT:
        actual = source.read_object(object_id, limit)
        assert actual == ("blob", b""), "valid limit rejected"
    else:
        with pytest.raises(AuthorityError, match="invalid-object-limit"):
            source.read_object(object_id, limit)
