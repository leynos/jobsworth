"""Exercise the same authority invariants at construction and decoder handoff.

The deliberately corrupted frozen instance simulates a decoder that bypassed
construction. No ledger may be requested after a rejected index.
"""

import dataclasses
import typing as typ
from unittest import mock

import pytest

from jobsworth import authority_types as domain
from jobsworth.authority_transaction import SnapshotTransaction

if typ.TYPE_CHECKING:
    from tests.authority_support import MemoryAuthority

_REPO = "github.com/example/product"


def _index() -> domain.AuthorityIndex:
    """Create a fresh value so deliberate fault injection cannot affect other cases.

    Returns
    -------
    domain.AuthorityIndex
        A single-ledger index with an exact membership and positive ceilings.
    """
    return domain.AuthorityIndex(
        "central",
        ("first.toml",),
        (("team", (_REPO,)),),
        allow_local_exceptions=True,
        max_exception_days=90,
        max_local_exception_days=30,
    )


@pytest.mark.parametrize(
    "case",
    [
        ("exception_files", tuple(f"{i}.toml" for i in range(129)), "index-files"),
        ("exception_files", ("a", "a"), "duplicate-path"),
        ("exception_files", ("../outside",), "index-path"),
        ("exception_files", ("a//b",), "index-path"),
        ("exception_files", (), "invalid-index"),
        ("exception_files", ["a"], "invalid-index"),
        ("namespace", "", "invalid-index"),
        ("max_exception_days", -1, "guardrail-lifetime"),
        ("max_local_exception_days", 0, "guardrail-lifetime"),
        ("max_local_exception_days", True, "guardrail-lifetime"),
        ("allow_local_exceptions", 1, "guardrail-type"),
        ("groups", (("team", (_REPO, _REPO)),), "group-members"),
        ("groups", (("team", (_REPO + ".git",)),), "group-members"),
        ("groups", (("team", ("-host/a/b",)),), "invalid-index"),
        ("groups", (("team", ()),), "invalid-index"),
        ("groups", (("team", [_REPO]),), "invalid-index"),
        ("groups", (("team", (_REPO,)),) * 2, "index-groups"),
        ("groups", (("team",),), "index-groups"),
        ("groups", [], "index-groups"),
    ],
)
@pytest.mark.parametrize("boundary", ["constructor", "decoder"])
def test_index_rejection(
    case: tuple[str, object, str], boundary: str, authority: MemoryAuthority
) -> None:
    """Check exact rejection before ledger reads even for a forged decoder value."""
    field, value, code = case
    index = _index()
    if boundary == "constructor":
        with pytest.raises(domain.AuthorityError, match=rf"^{code}$"):
            dataclasses.replace(index, **{field: value})
        return
    object.__setattr__(index, field, value)
    _assert_index_failure(authority, index, code)


@pytest.mark.parametrize("decoded", [None, object.__new__(domain.AuthorityIndex)])
def test_missing_index_facts(decoded: object, authority: MemoryAuthority) -> None:
    """Normalize wrong port types and absent slots to a static index error."""
    _assert_index_failure(authority, decoded, "invalid-index")


def _assert_index_failure(
    authority: MemoryAuthority, decoded: object, code: str
) -> None:
    """Only the index may be read if the decoder violates its port contract."""
    decoder = mock.Mock(
        spec=domain.AuthorityDocumentDecoder,
        decode_index=mock.Mock(return_value=decoded),
    )
    transaction = SnapshotTransaction(authority, decoder)
    with pytest.raises(domain.AuthorityError, match=rf"^{code}$") as failure:
        transaction.collect("main", "index.toml", total_limit=4096)
    assert failure.value.document == 0, "invalid index lost its ordinal"
    assert len(authority.commits) == 1, "read objects beyond the invalid index"
    decoder.decode_ledger.assert_not_called()
