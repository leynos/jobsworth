"""Check the exact Cargo name grammar through public inventory admission.

The cargo_lock adapter validates all package rows before cargo_binding can
compare a selection from cargo_graph. A malformed unrelated name invalidates
the entire inventory. Accepted names must keep their original spelling.
"""

import pytest

from jobsworth.cargo_binding import Binding, Inventory, State, select_reference
from jobsworth.cargo_graph import CargoPackage, CargoSelection
from jobsworth.cargo_lock import Reference, inventory


def _lock(name: str) -> bytes:
    """Supply an unrelated package beside a known valid local record.

    Returns
    -------
    bytes
        Original UTF-8 bytes containing both records.
    """
    return f"""version=4
[[package]]
name="root"
version="1.0.0"
[[package]]
name="{name}"
version="1.0.0"
""".encode()


@pytest.mark.parametrize(
    "name",
    ["1bad", "-bad", "\u200cbad", "\u200dbad", "bad.name", "bad!", "bad²", "²bad"],
)
def test_invalid_name(name: str) -> None:
    """Reject the whole lock even if the invalid package is unrelated."""
    assert inventory(_lock(name)) is None, "Invalid Cargo name admitted"


@pytest.mark.parametrize(
    "name", ["_good", "good-1", "λ", "cafe\u0301", "a\u200cb", "a\u200db"]
)
def test_valid_name(name: str) -> None:
    """Retain the literal name after checking start and continuation rules."""
    lock = inventory(_lock(name))
    assert lock is not None, "Valid Cargo name rejected"
    assert Reference(name, "1.0.0") in lock.rows, "Name was rewritten"


@pytest.mark.parametrize(
    ("digest", "expected"),
    [
        ("a" * 64, Binding(State.SELECTED, "package")),
        ("b" * 64, Binding(State.UNKNOWN)),
    ],
)
def test_domain_selection(digest: str, expected: Binding) -> None:
    """Compare admitted identities without decoding any wire formats."""
    ref = Reference("local", "1.0.0", None, "/workspace/Cargo.toml")
    package = CargoPackage(
        "package", "local", "1.0.0", None, "/workspace/Cargo.toml", frozenset()
    )
    selection = CargoSelection(
        "/workspace",
        frozenset({"package"}),
        "linux",
        frozenset(),
        digest,
        frozenset({package}),
    )
    admitted = Inventory("a" * 64, frozenset({Reference("local", "1.0.0")}))
    assert select_reference(ref, admitted, selection) == expected, (
        "Incorrect domain result"
    )
