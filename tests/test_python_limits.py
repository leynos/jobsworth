"""Probe the failure boundaries of a single-root uv profile.

Pass altered manifest and lock bytes to python_profile.admit_python to
check exact diagnostics, atomic rejection and inclusive resource limits.
"""

import pytest
from packaging.markers import Environment

from jobsworth import python_lock
from jobsworth.python_profile import admit_python

_PROJECT = b"""
[project]
name = "sample"
version = "2"
requires-python = ">=3.14"
dependencies = ["client[http]"]
"""
_PIN = b'registry = "https://pypi.org/simple"'
_LOCKED = b"""
version = 1
revision = 5
requires-python = ">=3.14"

[[package]]
name = "sample"
version = "2"
source = { editable = "." }
dependencies = [{ name = "client", extra = ["http"] }]
[package.metadata]
requires-dist = [{name="client", extras=["http"]}]

[[package]]
name = "client"
version = "3"
source = { registry = "https://pypi.org/simple" }
[package.optional-dependencies]
http = [{ name = "transport" }]

[[package]]
name = "transport"
version = "4"
source = { registry = "https://pypi.org/simple" }
"""


def _target() -> Environment:
    """Supply a fixed target for all admission checks.

    Returns
    -------
    Environment
        Explicit marker inputs independent of the test interpreter.
    """
    return Environment(
        implementation_name="cpython",
        implementation_version="3.14.2",
        os_name="posix",
        platform_machine="aarch64",
        platform_release="6.12",
        platform_system="Linux",
        platform_version="6.12",
        platform_python_implementation="CPython",
        python_full_version="3.14.2",
        python_version="3.14",
        sys_platform="linux",
    )


def test_ordinary_edge_extra() -> None:
    """An activated extra must reach matching ordinary dependency markers."""
    lock = _LOCKED.replace(
        b"[package.optional-dependencies]",
        b"""dependencies = [{ name = "transport", marker = "extra == 'http'" }]
[package.optional-dependencies]""",
    ).replace(b'http = [{ name = "transport" }]', b"http = []")
    result = admit_python(_PROJECT, lock, _target())
    assert result.error is None, "Selected extra rejected"
    assert [item.name for item in result.packages] == ["client", "transport"], (
        "Ordinary marker edge lost"
    )


def _assert_rejected(manifest: bytes, lock: bytes, expected: str) -> None:
    """Check that the intended guard rejects without exposing partial data."""
    result = admit_python(manifest, lock, _target())
    assert result.error == expected, "Unexpected admission diagnostic"
    assert not result.packages, "Partial inventory published"


@pytest.mark.parametrize(
    ("key", "changed", "expected"),
    [
        (b'name = "sample"', b'name = "renamed"', "root_name"),
        (b'version = "2"', b'version = "3"', "root_version"),
        (b'version = "2"', b'dynamic = ["version"]', "invalid_text"),
        (
            b"dependencies =",
            b'dynamic = ["dependencies"]\ndependencies =',
            "dynamic_project",
        ),
        (b'requires-python = ">=3.14"', b"", "invalid_text"),
        (b"[project]", b"project = []", "invalid_table"),
        (b'["client[http]"]', b'"client[http]"', "invalid_array"),
        (b'["client[http]"]', b'["client[http]", "client[http]"]', "missing_direct"),
    ],
)
def test_manifest_contract(key: bytes, changed: bytes, expected: str) -> None:
    """Reject missing, dynamic, malformed or ambiguous declarations."""
    manifest = _PROJECT.replace(key, changed)
    assert manifest != _PROJECT, "Mutation missed manifest"
    _assert_rejected(manifest, _LOCKED, expected)


@pytest.mark.parametrize(
    ("suffix", "expected"),
    [
        (b'[project.optional-dependencies]\ndb = ["transport"]', "root_extras"),
        (b'[tool.uv.sources]\nclient = {path = "../client"}', "unsupported_uv"),
        (b'[dependency-groups]\nDev_Group = ["client"]', "group_mismatch"),
        (b'[dependency-groups]\ndev = [{include-group = "dev"}]', "group_mismatch"),
        (b"[tool]\nx = " + b"[" * 40 + b"]" * 40, "depth_limit"),
    ],
)
def test_unsupported_project(suffix: bytes, expected: str) -> None:
    """Reject source overrides, unsupported groups and deeply nested inputs."""
    _assert_rejected(_PROJECT + suffix, _LOCKED, expected)


@pytest.mark.parametrize(
    ("key", "changed", "expected"),
    [
        (b'requires-python = ">=3.14"', b"", "python_mismatch"),
        (b"[[package]]", b"[package]", "invalid_input"),
        (
            b'name = "transport"\nversion',
            b'name = "transport"\nunknown = 1\nversion',
            "unsupported_record",
        ),
        (
            b"[package.optional-dependencies]",
            b"[package.dev-dependencies]\ndev = []\n[package.optional-dependencies]",
            "nested_groups",
        ),
        (
            b'{ name = "client", extra = ["http"] }',
            b'{ name = "client", extra = ["http"] }, { name = "client" }',
            "duplicate_edge",
        ),
        (b"version = 1", b"unexpected = 1\nversion = 1", "unsupported_lock"),
        (
            b'name = "client", extra',
            b'name = "client", unknown = 1, extra',
            "unsupported_edge",
        ),
        (b'[{ name = "transport" }]', b'[{ name = "sample" }]', "local_dependency"),
        (b'[{ name = "transport" }]', b"[false]", "invalid_table"),
        (b'[{ name = "transport" }]', b"{}", "invalid_array"),
        (_PIN, b'registry = "https://../x"', "registry_source"),
        (
            _PIN,
            b'registry = "https://pypi.org/simple", path = "."',
            "unsupported_source",
        ),
    ],
)
def test_lock_contract(key: bytes, changed: bytes, expected: str) -> None:
    """Reject unknown structure, ambiguous sources and cycles into the root."""
    lock = _LOCKED.replace(key, changed, 1)
    assert lock != _LOCKED, "Mutation missed lock"
    _assert_rejected(_PROJECT, lock, expected)


def test_empty_runtime() -> None:
    """Even matching declarations cannot demonstrate a nonempty closure."""
    project = _PROJECT.replace(b'["client[http]"]', b"[]")
    lock = _LOCKED.replace(b'[{ name = "client", extra = ["http"] }]', b"[]")
    lock = lock.replace(b'[{name="client", extras=["http"]}]', b"[]")
    result = admit_python(project, lock, _target())
    assert result.error == "empty_selection", "Empty closure accepted"
    assert not result.packages, "Partial inventory published"


def test_python_marker_disagreement() -> None:
    """The short and full Python versions must describe one interpreter."""
    environment = _target()
    environment["python_version"] = "3.13"
    environment["python_full_version"] = "3.14.2"
    result = admit_python(_PROJECT, _LOCKED, environment)
    assert result.error == "inconsistent_environment", "Conflicting versions ignored"
    assert not result.packages, "Partial inventory published"


def test_git_reference_disagreement() -> None:
    """Reject a Git query whose revision differs from the resolved commit."""
    url = b"https://example.org/org/client"
    commit = b"c" * 40
    project = _PROJECT.replace(
        b"client[http]", b"client[http] @ git+" + url + b"@" + commit
    )
    source = b'git = "' + url + b"?rev=" + b"d" * 40 + b"#" + commit + b'"'
    result = admit_python(project, _LOCKED.replace(_PIN, source, 1), _target())
    assert result.error == "git_source", "Revision mismatch ignored"
    assert not result.packages, "Partial inventory published"


def test_normalized_extra() -> None:
    """Uppercase extra names identify the same optional dependencies."""
    lock = _LOCKED.replace(b'extra = ["http"]', b'extra = ["HTTP"]')
    result = admit_python(_PROJECT, lock, _target())
    assert result.error is None, "PEP 685 spelling rejected"
    client, transport = result.packages
    assert client.extras == {"http"}, "Extra not normalized"
    assert transport.name == "transport", "Transport edge missing"


def test_metadata_bounds() -> None:
    """Different direct bounds reject even a jointly satisfying version."""
    manifest = _PROJECT.replace(b"client[http]", b"client[http]>=1")
    stale = _LOCKED.replace(b'extras=["http"]', b'extras=["http"], specifier=">=2"')
    assert (
        admit_python(manifest, stale.replace(b">=2", b">=1"), _target()).error is None
    ), "Matching bounds rejected"
    result = admit_python(manifest, stale, _target())
    assert result.error == "metadata_bounds", "Stale bound admitted"
    assert not result.packages, "Partial inventory leaked"


@pytest.mark.parametrize("suffix", [b"", b"&subdirectory=foo", b"#subdirectory=foo"])
def test_git_metadata_identity(suffix: bytes) -> None:
    """Reject alternate subdirectories even at the same resolved commit."""
    base = b"https://example.org/org/repo"
    commit = b"a" * 40
    url = base + b"?rev=" + commit
    source = b'git = "' + url + b"#" + commit + b'"'
    manifest = _PROJECT.replace(
        b"client[http]", b"client[http] @ git+" + base + b"@" + commit
    )
    lock = _LOCKED.replace(_PIN, source, 1).replace(
        b'extras=["http"]', b'extras=["http"], git="' + url + suffix + b'"'
    )
    result = admit_python(manifest, lock, _target())
    if suffix:
        assert result.error == "metadata_source", "Git subdirectory admitted"
        assert not result.packages, "Partial Git inventory leaked"
    else:
        assert result.error is None, "Correct Git metadata rejected"
        fragment = lock.replace(b"#" + commit, b"#" + commit + b"&subdirectory=foo")
        assert admit_python(manifest, fragment, _target()).error == "git_source", (
            "Lock fragment accepted"
        )
        amended = manifest.replace(commit, commit + b"#subdirectory=foo")
        assert admit_python(amended, lock, _target()).error == "source_mismatch", (
            "Manifest fragment accepted"
        )


@pytest.mark.parametrize("count", [255, 256])
def test_repeated_edge_work(count: int) -> None:
    """Limit aggregate work across repeated edges and many extra activations."""
    extras = [f"x{i}" for i in range(255)]
    quoted = ",".join(f'"{item}"' for item in extras).encode()
    manifest = _PROJECT.replace(b"http", ",".join(extras).encode())
    edges = b",".join([b'{name="transport"}'] * count)
    optional = "\n".join(f"{item}=[]" for item in extras).encode()
    lock = _LOCKED.replace(b'"http"', quoted).replace(
        b"[package.optional-dependencies]",
        b"dependencies=[" + edges + b"]\n[package.optional-dependencies]\n" + optional,
    )
    result = admit_python(manifest, lock, _target())
    # 256 root units and 256 visits to each outgoing edge.
    if count == 255:
        assert result.error is None, "Exact work budget rejected"
        assert len(result.packages) == 2, "Deduplicated closure changed"
        return
    assert result.error == "work_limit", "Repeated work admitted"
    assert not result.packages, "Budget bypass exposed partial inventory"


@pytest.mark.parametrize(
    ("replacement", "expected"),
    [
        (b"", "invalid_table"),
        (b"[package.metadata]\nrequires-dist = []", "metadata_names"),
        (
            b'[package.metadata]\nrequires-dist = [{name="client"}, {name="Client"}]',
            "duplicate_metadata",
        ),
        (b'[package.metadata]\nrequires-dist = [{name="client"}]', "metadata_extras"),
        (
            b'[package.metadata]\nrequires-dist = [{name="client", directory="."}]',
            "unsupported_metadata",
        ),
        (
            b"""[package.metadata]
requires-dist = [{name="client", marker="sys_platform == 'linux'"}]""",
            "metadata_marker",
        ),
    ],
)
def test_metadata_failure(replacement: bytes, expected: str) -> None:
    """Fail closed on stale, ambiguous or unsupported root declarations."""
    altered = _LOCKED.replace(
        b'[package.metadata]\nrequires-dist = [{name="client", extras=["http"]}]',
        replacement,
    )
    result = admit_python(_PROJECT, altered, _target())
    assert result.error == expected, "Wrong metadata diagnostic"
    assert not result.packages, "Incomplete metadata exposed an inventory"


def test_incompatible_python() -> None:
    """A consistent target below the shared Python floor is inadmissible."""
    target = _target()
    target.update(
        implementation_version="3.13.2",
        python_version="3.13",
        python_full_version="3.13.2",
    )
    result = admit_python(_PROJECT, _LOCKED, target)
    assert result.error == "incompatible_python", "Python floor ignored"
    assert not result.packages, "Incompatible target exposed an inventory"


@pytest.mark.parametrize("count", [4096, 4097, 4098])
def test_package_limit(count: int) -> None:
    """Count every slot including the editable root and unreachable records."""
    records = b"".join(
        b'\n[[package]]\nname="unused-'
        + str(index).encode()
        + b'"\nversion="1"\nsource={'
        + _PIN
        + b"}\n"
        for index in range(count - 3)
    )
    lock = _LOCKED + records
    assert lock.count(b"[[package]]") == count, "Wrong number of test records"
    result = admit_python(_PROJECT, lock, _target())
    if count == 4096:
        assert result.error is None, "Exact package budget rejected"
        assert len(result.packages) == 2, "Unreachable records leaked"
        return
    assert result.error == "package_limit", "Package budget ignored"
    assert not result.packages, "Oversized lock exposed an inventory"


@pytest.mark.parametrize("count", [16384, 16385])
def test_edge_limit(count: int) -> None:
    """Count the root edge and every optional edge before deduplication."""
    edges = b",".join([b'{name="transport"}'] * (count - 1))
    lock = _LOCKED.replace(b'[{ name = "transport" }]', b"[" + edges + b"]")
    assert lock.count(b'{name="transport"}') + 1 == count, "Wrong edge count"
    result = admit_python(_PROJECT, lock, _target())
    if count == 16384:
        assert result.error is None, "Exact edge budget rejected"
        assert len(result.packages) == 2, "Repeated edges duplicated packages"
        return
    assert result.error == "edge_limit", "Edge budget ignored"
    assert not result.packages, "Oversized graph exposed an inventory"


@pytest.mark.parametrize("roots", [0, 2])
def test_root_cardinality(roots: int) -> None:
    """The editable root must be unique even when other packages are valid."""
    header, separator, body = _LOCKED.partition(b"[[package]]")
    root, _, rest = body.partition(separator)
    records = b""
    if roots:
        records = separator + root + separator + root.replace(b'"sample"', b'"second"')
    lock = header + records + separator + rest
    assert lock.count(b'editable = "."') == roots, "Unexpected root count"
    _assert_rejected(_PROJECT, lock, "missing_or_multiple_roots")


def test_direct_marker_binding() -> None:
    """Compare parsed direct markers independently of quotation style."""
    project = _PROJECT.replace(
        b"client[http]", b"client[http]; sys_platform == 'linux'"
    )
    lock = _LOCKED.replace(
        b'extra = ["http"]',
        b"""extra = ["http"], marker = 'sys_platform == "linux"'""",
    ).replace(
        b'extras=["http"]',
        b"""extras=["http"], marker="sys_platform == 'linux'" """,
    )
    selected = admit_python(project, lock, _target())
    assert selected.error is None, "Equivalent marker declarations rejected"
    assert len(selected.packages) == 2, "Selected extra missing"
    altered = lock.replace(b'"linux"', b'"win32"')
    _assert_rejected(project, altered, "marker_mismatch")


def test_decoder_rejects_non_table() -> None:
    """An invalid TOML shape is rejected before the domain receives a graph."""
    with pytest.raises(python_lock.LockError, match=r"^invalid_table$"):
        python_lock.table([])
