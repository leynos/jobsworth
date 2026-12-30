"""Preserve duplicate-key diagnostics across the three JavaScript readers.

Exercise manifest dependency maps with identical and conflicting values.
A distinct key must survive decoding even when the version is the same.
"""

import typing as typ
from functools import partial

import pytest

from jobsworth import bun_document, js_wire
from jobsworth.js_graph import InventoryError

if typ.TYPE_CHECKING:
    import collections.abc as cabc


@pytest.mark.parametrize(
    ("read", "diagnostic"),
    [
        pytest.param(
            bun_document.decode, (bun_document.InvalidBunError, "duplicate"), id="bun"
        ),
        pytest.param(js_wire.decode, (InventoryError, "duplicate-key"), id="npm"),
        pytest.param(
            partial(js_wire.decode, is_yaml=True),
            (InventoryError, "duplicate-key"),
            id="pnpm",
        ),
    ],
)
@pytest.mark.parametrize("version", ["1", "2"], ids=["same", "different"])
@pytest.mark.parametrize("key", ["app", "lib"], ids=["duplicate", "distinct"])
def test_nested_dependency_keys(
    read: cabc.Callable[[bytes], dict[str, object]],
    diagnostic: tuple[type[ValueError], str],
    version: str,
    key: str,
) -> None:
    """Reject repeated package keys before decoding can overwrite a version."""
    raw = f'{{"dependencies":{{"app":"1","{key}":"{version}"}}}}'.encode()
    if key == "app":
        error, reason = diagnostic
        with pytest.raises(error, match=f"^{reason}$"):
            read(raw)
    else:
        assert read(raw) == {"dependencies": {"app": "1", "lib": version}}, (
            "distinct dependency lost"
        )
