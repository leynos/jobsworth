"""Exercise Python admission at the byte boundary and against a closure oracle.

Compare python_profile.admit_python with a fixed-point oracle and check
group isolation, marker applicability, source identity and deterministic replay.
"""

import hashlib
import typing as typ

import pytest
from hypothesis import given
from hypothesis import strategies as st
from packaging.markers import Environment
from pytest_bdd import given as precondition
from pytest_bdd import scenario, then, when

from jobsworth.python_inventory import GitSource, RegistrySource
from jobsworth.python_profile import admit_python

_REGISTRY = 'registry = "https://pypi.org/simple"'
_MANIFEST = b"""
[project]
name = "app"
version = "1.0"
requires-python = ">=3.14"
dependencies = ["core>=1"]

[dependency-groups]
dev = ["tool[db]"]
"""
_HEADER = b"""
version = 1
revision = 5
requires-python = ">=3.14"

[[package]]
name = "app"
version = "1.0"
source = { editable = "." }
dependencies = [{ name = "core" }]
[package.metadata]
requires-dist = [{ name = "core", specifier = ">=1" }]
"""
_DEV = frozenset({"dev"})


def _environment(platform: str = "linux") -> Environment:
    """Supply all marker facts without inspecting the test machine.

    Returns
    -------
    Environment
        All eleven PEP 508 marker values.
    """
    return Environment(
        implementation_name="cpython",
        implementation_version="3.14.0",
        os_name="nt" if platform == "win32" else "posix",
        platform_machine="x86_64",
        platform_release="1",
        platform_system="Windows" if platform == "win32" else "Linux",
        platform_version="1",
        platform_python_implementation="CPython",
        python_full_version="3.14.0",
        python_version="3.14",
        sys_platform=platform,
    )


def _record(name: str, edges: str = "") -> bytes:
    """Encode a registry record with explicitly supplied outbound edges.

    Returns
    -------
    bytes
        An encoded package table.
    """
    return (
        f'\n[[package]]\nname = "{name}"\nversion = "1.0"\n'
        f"source = {{ {_REGISTRY} }}\n{edges}\n"
    ).encode()


_LOCK = (
    _HEADER
    + b'[package.metadata.requires-dev]\ndev=[{name="tool", extras=[ "db" ]}]\n'
    + b'[package.dev-dependencies]\ndev = [{ name = "tool", extra = ["db"] }]\n'
    + _record(
        "core",
        """dependencies = [{ name = "win", marker = "sys_platform == 'win32'" }]""",
    )
    + _record("win")
    + _record(
        "tool",
        'dependencies = [{ name = "core" }]\n'
        '[package.optional-dependencies]\ndb = [{ name = "driver" }]',
    )
    + _record("driver")
)


@scenario(
    "features/python_profile.feature", "Development extras cannot leak into runtime"
)
def test_development_extra() -> None:
    """Prove that optional activation respects the selected group."""


@precondition("a locked tool with an optional database driver", target_fixture="locked")
def locked_tool() -> bytes:
    """Supply an inventory whose tool depends on the runtime package.

    Returns
    -------
    bytes
        The complete example lock.
    """
    return _LOCK


@when("runtime and development are selected separately", target_fixture="selections")
def select_groups(locked: bytes) -> list[set[str]]:
    """Compare two calls with identical inputs except for group selection.

    Returns
    -------
    list[set[str]]
        Runtime and development name sets, respectively.
    """
    outputs = []
    for groups in (frozenset[str](), _DEV):
        result = admit_python(_MANIFEST, locked, _environment(), groups)
        assert result.error is None, "Selected group should bind"
        outputs.append({item.name for item in result.packages})
    return outputs


@then("only development activates the driver")
def verify_driver(selections: list[set[str]]) -> None:
    """Check all selected names in both modes."""
    assert selections == [{"core"}, {"core", "driver", "tool"}], (
        "Development leaked into runtime"
    )


def test_group_provenance_and_replay() -> None:
    """Repeated traversal preserves direct and transitive membership separately."""
    result = admit_python(_MANIFEST, locked_tool(), _environment(), _DEV)
    assert result.error is None, "Valid lock rejected"
    assert result == admit_python(_MANIFEST, _LOCK, _environment(), _DEV), (
        "Replay changed the inventory"
    )
    assert result.manifest_sha256 == hashlib.sha256(_MANIFEST).hexdigest(), (
        "Manifest bytes changed"
    )
    assert result.lock_sha256 == hashlib.sha256(_LOCK).hexdigest(), "Lock bytes changed"
    core, driver, tool = result.packages
    assert core.groups == {"runtime", "dev"}, "Lost overlapping membership"
    assert core.direct_groups == {"runtime"}, "Transitive edge marked direct"
    assert core.version == "1.0", "Wrong locked version"
    assert core.source == "https://pypi.org/simple", "Wrong registry"
    assert core.source_identity == RegistrySource("https://pypi.org/simple"), (
        "Registry evidence lost"
    )
    assert driver.groups == _DEV, "Driver escaped dev group"
    assert not driver.direct_groups, "Extra driver became direct"
    assert tool.direct_groups == _DEV, "Tool must be direct in dev"
    assert tool.extras == {"db"}, "Database extra missing"


def test_platform_marker() -> None:
    """Change platform facts while holding the same input bytes."""
    result = admit_python(_MANIFEST, _LOCK, _environment("win32"))
    assert result.error is None, "Windows environment rejected"
    assert [item.name for item in result.packages] == ["core", "win"], (
        "Windows marker ignored"
    )


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (b"revision = 5", b"revision = 6", "unsupported_generation"),
        (b"version = 1", b"version = true", "unsupported_generation"),
        (b">=3.14", b">=3.15", "python_mismatch"),
        (b'editable = "."', b'editable = "elsewhere"', "unsupported_source"),
        (b'name = "driver"', b'name = "missing"', "missing_dependency"),
        (b"sys_platform", b"undefined_marker", "invalid_input"),
        (b'extra = ["db"]', b'extra = ["other"]', "missing_extra"),
        (b'["db"]', b"[]", "extras_mismatch"),
        (b'["db"]', b"[false]", "invalid_text"),
        (b"dev = [", b"other = [", "group_mismatch"),
        (b"dev=[", b"other=[", "metadata_groups"),
        (b"dev = [", b"Dev_Group = [", "noncanonical_partition"),
        (_REGISTRY.encode(), b'editable = "local"', "unsupported_source"),
        (_REGISTRY.encode(), b'git = "https://example.com/tool#main"', "git_source"),
        (_REGISTRY.encode(), b'path = "local"', "unsupported_source"),
        (
            _REGISTRY.encode(),
            b'registry = "https://user:secret@example.com"',
            "registry_source",
        ),
    ],
)
def test_invalid_lock(before: bytes, after: bytes, expected: str) -> None:
    """A malformed or stale lock never publishes a partial runtime closure."""
    assert before in _LOCK, "Mutation missed lock"
    result = admit_python(
        _MANIFEST, _LOCK.replace(before, after, 1), _environment(), _DEV
    )
    assert result.error == expected, "Wrong admission diagnostic"
    assert "secret" not in repr(result), "Source details leaked"
    assert not result.packages, "Partial inventory published"


@pytest.mark.parametrize(
    ("lock", "expected"),
    [
        (b"", "unsupported_generation"),
        (b"\xff", "invalid_input"),
        (b"[[", "invalid_input"),
        (_LOCK + _record("Core"), "ambiguous_package"),
        (b" " * (8 * 1024**2 + 1), "size_limit"),
    ],
)
def test_unadmitted(lock: bytes, expected: str) -> None:
    """Reject malformed, ambiguous or oversized data."""
    result = admit_python(_MANIFEST, lock, _environment())
    assert result.error == expected, "Wrong admission diagnostic"
    assert not result.packages, "Partial inventory published"


@pytest.mark.parametrize(
    ("requirement", "expected"),
    [
        ("another", "missing_direct"),
        ("core>=2", "version_mismatch"),
        ("core[db]", "extras_mismatch"),
        ("core; sys_platform == 'win32'", "marker_mismatch"),
        ("core @ git+https://example.com/core@main", "source_mismatch"),
    ],
)
def test_stale_manifest(requirement: str, expected: str) -> None:
    """Direct requirements must have matching root edges and locked sources."""
    manifest = _MANIFEST.replace(b"core>=1", requirement.encode())
    result = admit_python(manifest, _LOCK, _environment())
    assert result.error == expected, "Wrong admission diagnostic"
    assert not result.packages, "Partial inventory published"


def test_explicit_environment_and_group() -> None:
    """Missing platform or unknown group cannot silently default."""
    environment = _environment()
    incomplete = {
        key: value for key, value in environment.items() if key != "sys_platform"
    }
    assert (
        admit_python(_MANIFEST, _LOCK, typ.cast("Environment", incomplete)).error
        == "incomplete_environment"
    ), "Missing platform accepted"
    assert (
        admit_python(_MANIFEST, _LOCK, environment, frozenset({"unknown"})).error
        == "unknown_group"
    ), "Unknown group accepted"


def test_git_identity() -> None:
    """A full Git revision must agree across the manifest and lock."""
    revision = b"a" * 40
    url = b"https://example.com/org/core"
    manifest = _MANIFEST.replace(b"core>=1", b"core @ git+" + url + b"@" + revision)
    git = b'git = "' + url + b"?rev=" + revision + b"#" + revision + b'"'
    lock = _LOCK.replace(_REGISTRY.encode(), git, 1).replace(
        b'specifier = ">=1"', b'git = "' + url + b"?rev=" + revision + b'"'
    )
    result = admit_python(manifest, lock, _environment())
    assert result.error is None, "Pinned Git rejected"
    assert result.packages[0].source_identity == GitSource(
        url.decode(), revision.decode()
    ), "Git evidence lost"
    assert (
        result.packages[0].source
        == (url + b"?rev=" + revision + b"#" + revision).decode()
    ), "Commit fragment dropped"
    changed = manifest.replace(revision, b"b" * 40)
    assert admit_python(changed, lock, _environment()).error == "source_mismatch", (
        "Mismatched revision accepted"
    )


_VERTEX = st.sampled_from(("core", "a", "b", "c", "d", "e"))


@given(st.sets(st.tuples(_VERTEX, _VERTEX)))
def test_generated_closure(edges: set[tuple[str, str]]) -> None:
    """Compare cycle-safe traversal to bounded fixed-point relaxation."""
    names = {"core"} | {name for pair in edges for name in pair}
    expected = {"core"}
    lock = _HEADER
    for name in sorted(names):
        expected |= {end for start, end in edges if start in expected}
        targets = [
            f'{{ name = "{end}" }}' for start, end in sorted(edges) if start == name
        ]
        lock += _record(name, f"dependencies = [{', '.join(targets)}]")
    result = admit_python(
        _MANIFEST.split(b"[dependency-groups]", maxsplit=1)[0], lock, _environment()
    )
    assert result.error is None, "Generated graph rejected"
    assert [item.name for item in result.packages] == sorted(expected), (
        "Closure disagrees with fixed point"
    )


def test_transitive_extra() -> None:
    """Follow an extra activated by a reachable transitive dependency."""
    lock = _LOCK.replace(
        b'db = [{ name = "driver" }]',
        b'db = [{ name = "driver", extra = ["native"] }]',
    )
    lock += b'[package.optional-dependencies]\nnative = [{ name = "codec" }]\n'
    lock += _record("codec")
    result = admit_python(_MANIFEST, lock, _environment(), _DEV)
    assert result.error is None, "Transitive extra rejected"
    packages = {package.name: package for package in result.packages}
    assert packages["codec"].groups == _DEV, "Transitive group mismatch"
    assert packages["driver"].extras == {"native"}, "Extra not propagated"
    runtime = admit_python(_MANIFEST, lock, _environment())
    assert runtime.error is None, "Runtime rejected"
    assert [package.name for package in runtime.packages] == ["core"], (
        "Runtime activated development extra"
    )


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        (b'name = "app"', b'name = "another"', "root_name"),
        (b'version = "1.0"', b'version = "2.0"', "root_version"),
        (b">=3.14", b">=3.15", "python_mismatch"),
        (b'dev = ["tool[db]"]', b"dev = []", "unexpected_direct"),
    ],
)
def test_incompatible_root(old: bytes, new: bytes, expected: str) -> None:
    """A different project or group cannot reuse the same inventory."""
    result = admit_python(_MANIFEST.replace(old, new), _LOCK, _environment(), _DEV)
    assert result.error == expected, "Wrong admission diagnostic"
    assert not result.packages, "Partial inventory published"


def test_unselected_dev_metadata() -> None:
    """All declared groups must agree even when selecting runtime alone."""
    lock = _LOCK.replace(b'extras=[ "db" ]', b'extras=[ "db" ], specifier=">=1"')
    result = admit_python(_MANIFEST, lock, _environment())
    assert result.error == "metadata_bounds", "Unselected stale bounds ignored"
    assert not result.packages, "Partial runtime closure escaped"


@pytest.mark.parametrize("groups", [frozenset(), _DEV])
@pytest.mark.parametrize(
    ("marker", "expected"),
    [
        ("'db' in extras", "unsupported_marker_variable"),
        ("'dev' in dependency_groups", "unsupported_marker_variable"),
        ("sys_platform == 'linux' or ('db' in extras)", "unsupported_marker_variable"),
        ("sys_platform == dependency_groups", "unsupported_marker_variable"),
        ("extras == 'db'", "unsupported_marker_variable"),
        ("sys_platform ~= 'linux'", "invalid_input"),
        ("sys_platform === 'linux'", "invalid_input"),
        ("sys_platform == 'linux' or (sys_platform ~= 'linux')", "invalid_input"),
        ("sys_platform != 'linux' and sys_platform ~= 'linux'", "invalid_input"),
    ],
)
def test_unsupported_marker_context(
    groups: frozenset[str], marker: str, expected: str
) -> None:
    """Even a dormant edge must be valid in the supplied metadata context."""
    edge = f"""{{ name = "driver", marker = "{marker}" }}""".encode()
    lock = _LOCK.replace(b'{ name = "driver" }', edge)
    result = admit_python(_MANIFEST, lock, _environment(), groups)
    assert result.error == expected, "Marker bypassed validation"
    assert not result.packages, "Unsupported edge exposed a partial inventory"


def test_marker_values_are_not_variables() -> None:
    """Preserve singular extra activation and quoted set-variable spellings."""
    lock = _LOCK.replace(
        b'{ name = "driver" }',
        b"""{ name = "driver", marker = "python_version ~= '3.14' and """
        b"""extra == 'db' and sys_platform not in 'extras dependency_groups'" }""",
    )
    result = admit_python(_MANIFEST, lock, _environment(), _DEV)
    assert result.error is None, "A marker value was mistaken for a variable"
    assert "driver" in {item.name for item in result.packages}, "Extra marker lost"
