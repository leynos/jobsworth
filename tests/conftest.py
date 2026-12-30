"""Supply immutable Cargo metadata to the binding scenarios and properties."""

import pytest
from fixtures.cargo_workspace import workspace_bytes


@pytest.fixture(scope="module")
def cargo_metadata() -> bytes:
    """Provide one immutable document for independent per-test decoding.

    Returns
    -------
    bytes
        A format 1 workspace with two sources for the same package version.
    """
    return workspace_bytes()
