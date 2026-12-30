"""Exercise jobsworth.authority through features/authority_snapshot.feature.

The behavioural test confirms that an invalid final ledger prevents
publication of a partial snapshot.
"""

import dataclasses

from pytest_bdd import given, scenarios, then, when

from jobsworth.authority import AuthorityError, acquire_snapshot
from tests.authority_support import INDEX, LEDGER, MemoryAuthority

scenarios("features/authority_snapshot.feature")


@dataclasses.dataclass(slots=True)
class Acquisition:
    """Retain the public outcome for the final behavioural assertion."""

    source: MemoryAuthority
    error: AuthorityError | None = None
    published: bool = False


@given(
    "a valid index referencing an invalid final ledger", target_fixture="acquisition"
)
def acquisition() -> Acquisition:
    """Prepare two referenced ledgers with a malformed final document.

    Returns
    -------
    Acquisition
        A transaction with a valid index and one invalid ledger.
    """
    return Acquisition(
        MemoryAuthority({
            "index.toml": INDEX,
            "first.toml": LEDGER,
            "second.toml": b"invalid = true",
        })
    )


@when("the authority snapshot is acquired")
def acquire(acquisition: Acquisition) -> None:
    """Exercise acquisition through the public orchestration boundary."""
    try:
        acquire_snapshot(acquisition.source, "main", "index.toml")
        acquisition.published = True
    except AuthorityError as error:
        acquisition.error = error


@then("no usable snapshot is published")
def no_publication(acquisition: Acquisition) -> None:
    """Reject partial publication and require an explanatory diagnostic."""
    assert str(acquisition.error) == "invalid-ledger", "wrong rejection"
    assert not acquisition.published, "partial publication"
