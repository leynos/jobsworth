"""Define the bounded object port and shared membership rejection.

The mode service handles this error without importing Git codecs. Raw object
adapters implement the protocol for the concrete membership collector.
"""

import typing as typ


class ProofError(ValueError):
    """Reject corrupt, incomplete or excessive membership evidence."""


@typ.runtime_checkable
class ProofObjects(typ.Protocol):
    """Supply bounded raw objects for a policy membership witness."""

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Read one raw commit, tree or blob within the supplied byte limit."""
        ...
