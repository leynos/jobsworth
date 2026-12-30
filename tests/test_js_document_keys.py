"""Preserve duplicate-key diagnostics across the three JavaScript readers.

Exercise manifest dependency maps with identical and conflicting values.
A distinct key must survive decoding even when the version is the same.
"""

import typing as typ
from functools import partial

import pytest

from jobsworth import bun_document, js_wire
from jobsworth.js_graph import InventoryError
from jobsworth.js_inventory import admit_npm, admit_pnpm
from tests.test_js_inventory import OWNER, VERSION, encode, member, npm_rows, pnpm_lock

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


@pytest.mark.parametrize("profile", ["npm", "pnpm"])
@pytest.mark.parametrize("first", [VERSION, "2.0.0"])
def test_workspace_manifest_duplicates(profile: str, first: str) -> None:
    """A repeated dependency invalidates the member and all sibling rows."""
    manifest = {**member(), "dependencies": {"app": VERSION, "shared": VERSION}}
    raw = encode(manifest)
    if profile == "npm":
        rows = npm_rows()
        rows[OWNER] = manifest
        lock = encode({"lockfileVersion": 3, "packages": rows})
        files = {".": encode({"workspaces": ["apps/*"]}), OWNER: raw}
        admit = partial(admit_npm, lock=lock)
    else:
        document = pnpm_lock()
        importers = typ.cast(
            "dict[str, dict[str, dict[str, object]]]", document["importers"]
        )
        importers[OWNER]["dependencies"]["shared"] = {
            "specifier": VERSION,
            "version": VERSION,
        }
        files = {".": b"{}", OWNER: raw}
        admit = partial(
            admit_pnpm, lock=encode(document), workspace=b"packages: ['apps/*']"
        )
    control = admit(files)
    assert not control.errors, "valid workspace rejected"
    assert {row.package.name for row in control.rows} == {"app", "shared", "tool"}, (
        "valid siblings lost"
    )
    files[OWNER] = raw.replace(b'"app"', f'"app":"{first}","app"'.encode())
    result = admit(files)
    assert result.errors == ("duplicate-key",), "duplicate diagnostic lost"
    assert not result.rows, "partial workspace inventory escaped"
