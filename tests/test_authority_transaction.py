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
def test_command_faults_have_static_diagnostics(error: Exception, code: str) -> None:
    """Controlled command faults cannot expose their private exception text."""
    execute = mock.Mock(side_effect=error)
    with pytest.raises(AuthorityError, match=code) as rejected:
        git_commands.GitCommands(Path(), execute=execute).run(
            "cat-file", "-t", "a" * 40
        )
    execute.assert_called_once()
    assert str(rejected.value) == code, "command fault exposed private text"


type Lengths = tuple[int, int, int]
_PATHS = ("index.toml", "first.toml", "second.toml")
_OBJECT_CAP = 1 << 20


def prefix_oracle(
    lengths: tuple[int, ...],
    total: int,
    missing: int | None,
    rejected: int | None = None,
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
        if position == rejected:
            return limits, "decoder-rejection"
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
    limits, code = prefix_oracle(lengths, total, missing)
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


def test_bound_runner_needs_no_repository(tmp_path: Path) -> None:
    """One injected runner handles reference, metadata and byte capture."""
    from jobsworth.git_authority import LocalGitAuthority

    commit = "1" * 40
    runner = mock.Mock(spec=git_commands.GitCommands)
    blob = "2" * 40

    def metadata(*args: str) -> str:
        """Read fixture metadata independently of invocation order.

        Returns
        -------
        str
        """
        if args[0] == "rev-parse":
            return commit
        if args[1] == "-s":
            return "3"
        return "commit" if args[-1] == commit else "blob"

    runner.run = mock.Mock(side_effect=metadata)
    runner.capture = mock.Mock(return_value=b"abc")
    source = LocalGitAuthority(tmp_path / "absent", runner=runner)
    assert source.resolve("main") == commit, "Resolve only through injected runner"
    assert source.read_object(blob, 3) == ("blob", b"abc"), "Exact capture"
    runner.capture.assert_called_once_with("blob", blob, 3)
    assert not list(tmp_path.iterdir()), "No repository or temporary outputs"


def test_query_preserves_repository(tmp_path: Path) -> None:
    """A complete acquisition preserves refs, object inventory and worktree bytes."""
    from jobsworth.git_authority import LocalGitAuthority
    from tests.test_authority import commit_changes, git

    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "user.email", "fixture@example.invalid")
    (tmp_path / "index.toml").write_bytes(INDEX)
    for name in ("first.toml", "second.toml"):
        (tmp_path / name).write_bytes(LEDGER)
    commit_changes(tmp_path, "Read-only fixture")
    (tmp_path / "first.toml").write_bytes(b"uncommitted")
    (tmp_path / "untracked").write_bytes(b"untracked")

    def state() -> tuple[str, str, str, dict[str, bytes]]:
        """Record repository state independently of the object adapter.

        Returns
        -------
        tuple[str, str, str, dict[str, bytes]]
        """
        return (
            git(tmp_path, "show-ref"),
            git(tmp_path, "count-objects", "-v"),
            git(tmp_path, "status", "--porcelain"),
            {
                path.name: path.read_bytes()
                for path in tmp_path.iterdir()
                if path.is_file()
            },
        )

    original = git(tmp_path, "rev-parse", "HEAD:first.toml")
    substitute = git(tmp_path, "rev-parse", "HEAD:index.toml")
    git(tmp_path, "replace", original, substitute)
    assert git(tmp_path, "cat-file", "blob", original) == INDEX.decode().strip(), (
        "ordinary Git did not apply the replacement"
    )
    before = state()
    source = LocalGitAuthority(tmp_path / ".git")
    result = acquire_snapshot(source, "HEAD", "index.toml")
    assert len(result.documents) == 3, "The query must actually read both ledgers"
    assert result.documents[1].content == LEDGER, "published replacement bytes"
    assert state() == before, "Acquisition changed the repository"


def test_capture_rejects_mismatched_output(tmp_path: Path) -> None:
    """A short capture cannot publish even when Git reports success."""

    def short_capture(invocation: git_commands.GitInvocation) -> bool:
        """Simulate a successful subprocess with incomplete bytes.

        Returns
        -------
        bool
        """
        assert invocation.output is not None, "Use a private destination"
        invocation.output.write_bytes(b"x")
        return True

    runner = git_commands.GitCommands(tmp_path, execute=short_capture)
    with pytest.raises(AuthorityError, match="object-size-mismatch"):
        runner.capture("blob", "a" * 40, 2)


def test_nested_index_acquisition() -> None:
    """Resolve both ledger paths relative to the index and publish those paths."""
    paths = ("policy/index.toml", "policy/first.toml", "policy/second.toml")
    files = dict(zip(paths, (INDEX, LEDGER, LEDGER), strict=True))
    source = mock.Mock(wraps=MemoryAuthority(files))
    snapshot = acquire_snapshot(source, "main", paths[0])
    requested = tuple(call.args[1] for call in source.read_blob.call_args_list)
    assert requested == paths, "requests escaped the index directory"
    assert tuple(item.path for item in snapshot.documents) == paths, (
        "published paths differ from the requested paths"
    )


def test_missing_capture_rejects_ledger(tmp_path: Path) -> None:
    """Missing output must fail at the first ledger without leaking its path."""
    runner = git_commands.GitCommands(tmp_path, execute=mock.Mock(return_value=True))

    def capture_ledger(commit: str, path: str, limit: int) -> bytes:
        """Read the index normally and exercise capture for its ledger.

        Returns
        -------
        bytes
        """
        if path == "index.toml":
            return INDEX
        return runner.capture("blob", commit, min(limit, len(LEDGER)))

    source = mock.Mock(
        wraps=MemoryAuthority({}), read_blob=mock.Mock(side_effect=capture_ledger)
    )
    with pytest.raises(AuthorityError, match=r"^git-execution-failed$") as rejection:
        acquire_snapshot(source, "main", "index.toml")
    assert rejection.value.document == 1, "lost ledger ordinal"
    assert source.read_blob.call_count == 2, "read past the first failed capture"
    assert rejection.value.__suppress_context__, "filesystem details visible"


def test_trusted_environment(tmp_path: Path) -> None:
    """Pin global config exclusion and lazy fetch independently of transport."""
    execute = mock.Mock(return_value=True)
    git_commands.GitCommands(tmp_path, execute=execute).run("version")
    env = dict(execute.call_args.args[0].settings.environment)
    assert env["GIT_CONFIG_GLOBAL"] == "/dev/null", "ambient global configuration"
    assert env["GIT_NO_LAZY_FETCH"] == "1", "lazy fetch is enabled"


def test_object_guards_bound_runner_calls(tmp_path: Path) -> None:
    """Reject invalid requests locally and stop at an unsupported object kind."""
    from jobsworth.git_authority import LocalGitAuthority

    runner = mock.Mock(spec=git_commands.GitCommands)
    source = LocalGitAuthority(tmp_path, runner=runner)
    oid = "a" * 40
    with pytest.raises(AuthorityError, match=r"^invalid-git-name$"):
        source.resolve("HEAD:index.toml")
    with pytest.raises(AuthorityError, match=r"^invalid-git-name$"):
        source.read_object("not-an-object", 1)
    with pytest.raises(AuthorityError, match=r"^invalid-object-request$"):
        source.read_blob(oid, "../index.toml", 1)
    with pytest.raises(AuthorityError, match=r"^invalid-object-request$"):
        source.read_blob(oid, "index.toml", -1)
    assert not runner.mock_calls, "invalid input reached Git"

    runner.run = mock.Mock(return_value="tag")
    with pytest.raises(AuthorityError, match=r"^unsupported-object-kind$"):
        source.read_object(oid, 1)
    assert runner.mock_calls == [mock.call.run("cat-file", "-t", oid)], (
        "requested size or content for an unsupported object"
    )
