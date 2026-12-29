"""Exercise typed authority transactions and controlled command failures."""

from pathlib import Path
from unittest import mock

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from jobsworth import git_commands
from jobsworth.authority import acquire_snapshot
from jobsworth.authority_transaction import SnapshotTransaction
from jobsworth.authority_types import (
    AuthorityDocumentDecoder,
    AuthorityError,
    AuthorityIndex,
)
from jobsworth.policy import Ledger
from tests.test_authority import INDEX, LEDGER, MemoryAuthority
from tests.test_authority import authority as authority


@pytest.mark.parametrize("is_last_invalid", [False, True])
def test_transaction_uses_only_typed_ports(*, is_last_invalid: bool) -> None:
    """Opaque byte documents are each decoded once before atomic publication."""
    source = MemoryAuthority({"index": b"index", "first": b"first", "last": b"last"})
    index = AuthorityIndex(
        "central",
        ("first", "last"),
        (),
        allow_local_exceptions=True,
        max_exception_days=90,
        max_local_exception_days=30,
    )
    ledger = Ledger("central", is_local=False, grants=(), withdrawals=())
    decoder = mock.Mock(
        spec=AuthorityDocumentDecoder,
        decode_index=mock.Mock(return_value=index),
        decode_ledger=mock.Mock(
            side_effect=[
                ledger,
                AuthorityError("invalid-ledger") if is_last_invalid else ledger,
            ]
        ),
    )
    transaction = SnapshotTransaction(source, decoder)
    if is_last_invalid:
        with pytest.raises(AuthorityError, match="invalid-ledger") as rejected:
            transaction.collect("main", "index", total_limit=14)
        assert rejected.value.document == 2, "typed decoder failure lost ordinal"
    else:
        snapshot = transaction.collect("main", "index", total_limit=14)
        assert tuple(item.content for item in snapshot.documents) == (
            b"index",
            b"first",
            b"last",
        ), "typed transaction lost original evidence"
    assert decoder.mock_calls == [
        mock.call.decode_index(b"index"),
        mock.call.decode_ledger(b"first"),
        mock.call.decode_ledger(b"last"),
    ], "document decoded twice"


@pytest.mark.parametrize("count", [128, 129])
def test_distinct_ledger_count_boundary(count: int) -> None:
    """Distinct paths make the count ceiling independent of duplicate detection."""
    names = [f"{index}.toml" for index in range(count)]
    paths = ("[" + ", ".join(f'"{name}"' for name in names) + "]").encode()
    index = INDEX.replace(b'["first.toml", "second.toml"]', paths)
    source = MemoryAuthority({"index.toml": index, **dict.fromkeys(names, LEDGER)})
    if count == 128:
        snapshot = acquire_snapshot(
            source, "main", "index.toml", total_limit=len(index) + count * len(LEDGER)
        )
        assert len(snapshot.documents) == 129, "exact count or total boundary rejected"
    else:
        with pytest.raises(AuthorityError, match="index-files"):
            acquire_snapshot(source, "main", "index.toml")
        assert len(source.commits) == 1, "oversized index initiated ledger reads"


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        (b"schema_version = 1", b"schema_version = 2", "index-version"),
        (
            b"schema_version = 1",
            b"x = " + b"[" * 2000 + b"0" + b"]" * 2000,
            "invalid-toml",
        ),
        (b"schema_version = 1", b"x = " + b"1" * 5000, "invalid-toml"),
        (b"schema_version = 1", b"schema_version = [", "invalid-toml"),
        (b"schema_version = 1", b"\xff", "invalid-toml"),
        (b'["first.toml", "second.toml"]', b"[" + b'"a",' * 129 + b"]", "index-files"),
        (
            b'[groups]\nproducts = ["github.com/example/product"]',
            b"groups = []",
            "index-groups",
        ),
        (b"github.com/example/product", b"-host/example/product", "invalid-index"),
        (
            b"github.com/example/product",
            b"github.com/example/product.git",
            "group-members",
        ),
        (
            b"allow_local_exceptions = true",
            b"allow_local_exceptions = 1",
            "guardrail-type",
        ),
        (
            b"max_exception_days = 90",
            b"max_exception_days = true",
            "guardrail-lifetime",
        ),
        (b"max_exception_days = 90", b"max_exception_days = 0", "guardrail-lifetime"),
    ],
)
def test_invalid_index_cannot_publish(
    authority: MemoryAuthority, old: bytes, new: bytes, code: str
) -> None:
    """Malformed and incoherent index facts never publish a partial snapshot."""
    authority.files["index.toml"] = INDEX.replace(old, new)
    with pytest.raises(AuthorityError, match=code) as rejected:
        acquire_snapshot(authority, "main", "index.toml")
    assert rejected.value.document == 0, "index error lost document ordinal"


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (PermissionError("private fixture"), "git-execution-failed"),
        (TimeoutError("private fixture"), "git-execution-failed"),
        (
            UnicodeDecodeError("utf-8", b"\xff", 0, 1, "private fixture"),
            "invalid-git-metadata",
        ),
    ],
)
def test_command_faults_have_static_diagnostics(
    monkeypatch: pytest.MonkeyPatch, error: Exception, code: str
) -> None:
    """Controlled command faults cannot expose their private exception text."""
    monkeypatch.setattr(
        git_commands, "sh", mock.Mock(make=mock.Mock(side_effect=error))
    )
    with pytest.raises(AuthorityError, match=code) as rejected:
        git_commands.GitCommands(Path()).run("cat-file", "-t", "a" * 40)
    assert str(rejected.value) == code, "command fault exposed private text"


type Lengths = tuple[int, int, int]
_PATHS = ("index.toml", "first.toml", "second.toml")
_OBJECT_CAP = 1 << 20


def _prefix_oracle(
    lengths: tuple[int, ...], total: int, missing: int | None
) -> tuple[list[int], str | None]:
    """Predict read limits and the first rejection using independent prefixes.

    Returns
    -------
    The attempted limits and the first error code, if any.
    """
    limits = []
    for position, length in enumerate(lengths):
        available = total - sum(lengths[:position])
        if available <= 0:
            return limits, "snapshot-limit-or-cycle"
        limits.append(min(_OBJECT_CAP, available))
        if position == missing:
            return limits, "missing-blob"
        if length > limits[-1]:
            return limits, "object-limit"
    return limits, None


@given(
    padding=st.tuples(*(st.integers(0, 128) for _ in _PATHS)),
    offset=st.one_of(
        st.integers(-len(INDEX) - 2 * len(LEDGER) - 384, 128), st.just(_OBJECT_CAP)
    ),
    missing=st.one_of(st.none(), st.integers(0, 2)),
    commit=st.sampled_from(("a" * 40, "b" * 64)),
)
@example(padding=(0, 0, 0), offset=0, missing=None, commit="a" * 40)
@example(padding=(0, 1, 1), offset=-1, missing=None, commit="b" * 64)
@example(padding=(0, 0, 0), offset=-len(LEDGER), missing=2, commit="a" * 40)
@example(padding=(1, 0, 0), offset=0, missing=0, commit="a" * 40)
@example(padding=(0, 1, 0), offset=0, missing=1, commit="b" * 64)
@example(padding=(1, 2, 3), offset=_OBJECT_CAP, missing=2, commit="b" * 64)
def test_transaction_prefix(
    padding: Lengths, offset: int, missing: int | None, commit: str
) -> None:
    """Only a successful bounded prefix ending at the last ledger can publish."""
    files = {
        path: raw + b" " * extra
        for path, raw, extra in zip(
            _PATHS, (INDEX, LEDGER, LEDGER), padding, strict=True
        )
    }
    lengths = tuple(map(len, files.values()))
    total = max(1, sum(lengths) + offset)
    limits, code = _prefix_oracle(lengths, total, missing)
    if missing is not None:
        del files[_PATHS[missing]]
    source = mock.Mock(wraps=MemoryAuthority(files, commit=commit))
    if code is None:
        snapshot = acquire_snapshot(source, "main", _PATHS[0], total_limit=total)
        assert snapshot.commit == commit, "published commit changed"
        evidence = tuple(item.content for item in snapshot.documents)
        assert evidence == tuple(files.values()), "published a prefix or altered bytes"
        assert sum(map(len, evidence)) <= total, "published beyond the aggregate limit"
    else:
        with pytest.raises(AuthorityError, match=f"^{code}$") as rejection:
            acquire_snapshot(source, "main", _PATHS[0], total_limit=total)
        ordinal = len(limits) - int(code != "snapshot-limit-or-cycle")
        assert rejection.value.document == ordinal, "wrong first rejection"
    reads = [
        mock.call.read_blob(commit, _PATHS[i], cap) for i, cap in enumerate(limits)
    ]
    assert source.mock_calls == [mock.call.resolve("main"), *reads], (
        "incorrect read prefix"
    )
