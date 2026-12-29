"""Probe the failure boundaries of a single-root uv profile."""

import pytest
from packaging.markers import Environment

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


@pytest.mark.parametrize(
    ("key", "changed"),
    [
        (b'name = "sample"', b'name = "renamed"'),
        (b'version = "2"', b'version = "3"'),
        (b'version = "2"', b'dynamic = ["version"]'),
        (b"dependencies =", b'dynamic = ["dependencies"]\ndependencies ='),
        (b'requires-python = ">=3.14"', b""),
        (b"[project]", b"project = []"),
        (b'["client[http]"]', b'"client[http]"'),
        (b'["client[http]"]', b'["client[http]", "client[http]"]'),
    ],
)
def test_manifest_contract(key: bytes, changed: bytes) -> None:
    """Reject missing, dynamic, malformed or ambiguous declarations."""
    manifest = _PROJECT.replace(key, changed)
    assert manifest != _PROJECT, "Mutation missed manifest"
    result = admit_python(manifest, _LOCKED, _target())
    assert result.error, "Invalid input admitted"
    assert not result.packages, "Partial inventory published"


@pytest.mark.parametrize(
    "suffix",
    [
        b'[tool.uv.sources]\nclient = {path = "../client"}',
        b'[dependency-groups]\nDev_Group = ["client"]',
        b'[dependency-groups]\ndev = [{include-group = "dev"}]',
        b"[tool]\nx = " + b"[" * 40 + b"]" * 40,
    ],
)
def test_unsupported_project(suffix: bytes) -> None:
    """Reject source overrides, unsupported groups and deeply nested inputs."""
    result = admit_python(_PROJECT + suffix, _LOCKED, _target())
    assert result.error, "Invalid input admitted"
    assert not result.packages, "Partial inventory published"


@pytest.mark.parametrize(
    ("key", "changed"),
    [
        (b'requires-python = ">=3.14"', b""),
        (b"[[package]]", b"[package]"),
        (b"version = 1", b"unexpected = 1\nversion = 1"),
        (b'name = "client", extra', b'name = "client", unknown = 1, extra'),
        (b'[{ name = "transport" }]', b'[{ name = "sample" }]'),
        (b'[{ name = "transport" }]', b"[false]"),
        (b'[{ name = "transport" }]', b"{}"),
        (_PIN, b'registry = "https://../x"'),
        (_PIN, b'registry = "https://pypi.org/simple", path = "."'),
    ],
)
def test_lock_contract(key: bytes, changed: bytes) -> None:
    """Reject unknown structure, ambiguous sources and cycles into the root."""
    lock = _LOCKED.replace(key, changed, 1)
    assert lock != _LOCKED, "Mutation missed lock"
    result = admit_python(_PROJECT, lock, _target())
    assert result.error, "Development leaked into runtime"
    assert not result.packages, "Partial inventory published"


def test_empty_runtime() -> None:
    """Even matching declarations cannot demonstrate a nonempty closure."""
    project = _PROJECT.replace(b'["client[http]"]', b"[]")
    lock = _LOCKED.replace(b'[{ name = "client", extra = ["http"] }]', b"[]")
    result = admit_python(project, lock, _target())
    assert result.error, "Lock bytes changed"
    assert not result.packages, "Partial inventory published"


def test_python_marker_disagreement() -> None:
    """The short and full Python versions must describe one interpreter."""
    environment = _target()
    environment["python_version"] = "3.13"
    environment["python_full_version"] = "3.14.2"
    result = admit_python(_PROJECT, _LOCKED, environment)
    assert result.error, "Invalid input admitted"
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
    assert result.error, "Invalid input admitted"
    assert not result.packages, "Partial inventory published"


def test_normalized_extra() -> None:
    """Uppercase extra names identify the same optional dependencies."""
    lock = _LOCKED.replace(b'extra = ["http"]', b'extra = ["HTTP"]')
    result = admit_python(_PROJECT, lock, _target())
    assert result.error is None, "PEP 685 spelling rejected"
    client, transport = result.packages
    assert client.extras == {"http"}, "Extra not normalized"
    assert transport.name == "transport", "Transport edge missing"
