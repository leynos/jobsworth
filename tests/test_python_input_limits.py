"""Verify byte, nesting and package-mode limits through Python admission.

The same small valid inventory witnesses each boundary. No dependency is
installed or resolved by these tests.
"""

import typing as typ

import pytest
from test_python_profile import _LOCK, _MANIFEST, _environment

from jobsworth.python_profile import admit_python

if typ.TYPE_CHECKING:
    from packaging.markers import Environment

_MIB = 1024**2


@pytest.mark.parametrize("size", [_MIB, 8 * _MIB, 8 * _MIB + 1])
def test_lock_byte_boundary(size: int) -> None:
    """Whitespace padding must count without changing selected packages."""
    result = admit_python(_MANIFEST, _LOCK.ljust(size), _environment())
    if size > 8 * _MIB:
        assert result.error == "size_limit", "Exceeded byte limit"
        assert not result.packages, "Partial inventory escaped"
    else:
        assert result.error is None, "Permitted lock rejected"
        assert [p.name for p in result.packages] == ["core"], "Selection drifted"


@pytest.mark.parametrize("depth", [32, 33])
def test_nesting_boundary(depth: int) -> None:
    """The root table consumes no depth and each path segment costs one."""
    manifest = b".".join([b"ignored"] * depth) + b" = true\n" + _MANIFEST
    result = admit_python(manifest, _LOCK, _environment())
    if depth == 32:
        assert result.error is None, "Exact depth rejected"
        assert [p.name for p in result.packages] == ["core"], "Selection drifted"
    else:
        assert result.error == "depth_limit", "Deep metadata admitted"
        assert not result.packages, "Partial inventory escaped"


@pytest.mark.parametrize("enabled", [True, False])
def test_package_mode(*, enabled: bool) -> None:
    """An explicit package setting must agree with the editable root."""
    mode = b"true" if enabled else b"false"
    manifest = _MANIFEST + b"\n[tool.uv]\npackage = " + mode
    result = admit_python(manifest, _LOCK, _environment())
    if enabled:
        assert result.error is None, "Explicit package mode rejected"
        assert [p.name for p in result.packages] == ["core"], "Selection drifted"
    else:
        assert result.error == "unsupported_uv", "Non-package mode admitted"
        assert not result.packages, "Partial inventory escaped"


@pytest.mark.parametrize("groups", [frozenset(), frozenset({"runtime"})])
def test_reserved_runtime(groups: frozenset[str]) -> None:
    """A declared group must never shadow the built-in runtime partition."""
    manifest = _MANIFEST.replace(b"dev =", b"runtime =")
    lock = _LOCK.replace(b"dev =", b"runtime =").replace(b"dev=", b"runtime=")
    result = admit_python(manifest, lock, _environment(), groups)
    assert result.error == "unknown_group", "Runtime shadow was not rejected"
    assert not result.packages, "Partial inventory escaped"


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"sys_platform": 1}, "invalid_text"),
        ({"sys_platform": " linux"}, "invalid_text"),
        ({"platform_release": "1 "}, "invalid_text"),
        ({"platform_version": ""}, "invalid_text"),
        ({"extra": "db"}, "incomplete_environment"),
    ],
)
def test_invalid_environment(change: dict[str, object], code: str) -> None:
    """Validate all facts, including keys unused by the selected graph."""
    environment = typ.cast("Environment", {**_environment(), **change})
    result = admit_python(_MANIFEST, _LOCK, environment)
    assert result.error == code, "Invalid marker facts accepted"
    assert not result.packages, "Partial inventory escaped"
