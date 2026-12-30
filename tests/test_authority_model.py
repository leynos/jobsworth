"""Exhaust the bounded authority transaction against the prefix-sum oracle.

The two object stores contain different bytes at every document position.
The decoder admits their opaque contents so Git and TOML never affect the
transition count. Real adapters have separate integration tests.
"""

import dataclasses as dc
import itertools

import pytest

from jobsworth.authority_transaction import SnapshotTransaction
from jobsworth.authority_types import AuthorityError, AuthorityIndex
from jobsworth.policy import Ledger
from tests.test_authority_transaction import prefix_oracle

_COMMITS = ("a" * 40, "b" * 40)
_LENGTHS = tuple(itertools.product((1, 2), repeat=3))
_MOVES = (
    "never",
    "before-resolve",
    "after-resolve",
    *(f"{when}-{i}" for i in range(3) for when in ("before", "after")),
)
_FAULTS = ((None, None), *((i, None) for i in range(3)), *((None, i) for i in range(3)))
_INDEX = AuthorityIndex(
    "central",
    ("first.toml", "nested/second.toml"),
    (),
    allow_local_exceptions=True,
    max_exception_days=90,
    max_local_exception_days=30,
)
_LEDGER = Ledger("central", is_local=False, grants=(), withdrawals=())


@dc.dataclass(slots=True)
class MovingStore:
    """Model a moving branch and a decoder with one optional injected fault."""

    current: int
    move: str
    blobs: dict[str, dict[str, bytes]]
    missing: int | None
    rejected: int | None
    resolutions: list[str] = dc.field(default_factory=list)
    reads: list[tuple[str, str, int]] = dc.field(default_factory=list)
    decoded: list[bytes] = dc.field(default_factory=list)

    def advance(self, event: str) -> None:
        """Switch the branch at the selected event, e.g. after reading the index."""
        if event == self.move:
            self.current = 1 - self.current

    def resolve(self, ref: str) -> str:
        """Resolve the branch at the linearization point.

        Returns
        -------
        str
        """
        self.resolutions.append(ref)
        self.advance("before-resolve")
        commit = _COMMITS[self.current]
        self.advance("after-resolve")
        return commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Read only the caller's pinned object.

        Returns
        -------
        bytes

        Raises
        ------
        AuthorityError
        """
        ordinal = len(self.reads)
        self.advance(f"before-{ordinal}")
        self.reads.append((commit, path, limit))
        if ordinal == self.missing:
            raise AuthorityError("missing-blob")
        content = self.blobs[commit][path]
        if len(content) > limit:
            raise AuthorityError("object-limit")
        self.advance(f"after-{ordinal}")
        return content

    def admit[T](self, content: bytes, result: T) -> T:
        """Record a decoding attempt before possible rejection.

        Returns
        -------
        T
            The typed fixture for the requested document.

        Raises
        ------
        AuthorityError
        """
        self.decoded.append(content)
        if len(self.decoded) - 1 == self.rejected:
            raise AuthorityError("decoder-rejection")
        return result

    def decode_index(self, content: bytes) -> AuthorityIndex:
        """Admit the two relative ledger names.

        Returns
        -------
        AuthorityIndex
        """
        return self.admit(content, _INDEX)

    def decode_ledger(self, content: bytes) -> Ledger:
        """Admit an empty ledger in the declared namespace.

        Returns
        -------
        Ledger
        """
        return self.admit(content, _LEDGER)


def _check_case(store: MovingStore, selected: str, budget: int) -> bool:
    """Compare the public transaction to the independent prefix calculation.

    Returns
    -------
    bool
        Whether a complete snapshot was published.
    """
    files = store.blobs[selected]
    limits, code = prefix_oracle(
        tuple(map(len, files.values())), budget, store.missing, store.rejected
    )
    transaction = SnapshotTransaction(store, store)
    index = next(iter(files))
    if code is None:
        snapshot = transaction.collect("main", index, total_limit=budget)
        assert snapshot.commit == selected, "published the moved head"
        evidence = [(doc.path, doc.content) for doc in snapshot.documents]
        assert evidence == list(files.items()), "published altered or partial evidence"
    else:
        with pytest.raises(AuthorityError, match=f"^{code}$") as rejection:
            transaction.collect("main", index, total_limit=budget)
        ordinal = len(limits) - int(code != "snapshot-limit-or-cycle")
        assert rejection.value.document == ordinal, "wrong rejection ordinal"
    assert store.resolutions == ["main"], "wrong resolution trace"
    assert store.reads == [
        (selected, path, cap) for path, cap in zip(files, limits, strict=False)
    ], "incorrect commit, path, bound or read count"
    attempts = len(limits) - int(code in {"missing-blob", "object-limit"})
    assert store.decoded == list(files.values())[:attempts], "wrong decoder prefix"
    return code is None


@pytest.mark.parametrize("initial", [0, 1])
@pytest.mark.parametrize("move", _MOVES)
def test_bounded_transaction(initial: int, move: str) -> None:
    """Exercise all 6,272 states for each starting commit and movement event."""
    selected = _COMMITS[1 - initial if move == "before-resolve" else initial]
    published = 0
    cases = 0
    for prefix, first, second in itertools.product(("", "policy/"), _LENGTHS, _LENGTHS):
        paths = ("index.toml", "first.toml", "nested/second.toml")
        versions = ((1, _COMMITS[0], first), (4, _COMMITS[1], second))
        blobs = {
            commit: {
                prefix + path: bytes([tag + pos]) * size
                for pos, (path, size) in enumerate(zip(paths, lengths, strict=True))
            }
            for tag, commit, lengths in versions
        }
        for budget, (missing, rejected) in itertools.product(range(1, 8), _FAULTS):
            store = MovingStore(initial, move, blobs, missing, rejected)
            published += _check_case(store, selected, budget)
            cases += 1
    assert cases == 6272, "bounded grid changed"
    assert published == 448, "only fault-free budgets covering all bytes can pass"
