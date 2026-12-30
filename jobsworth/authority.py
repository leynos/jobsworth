"""Wire the TOML decoder into the public acquire_snapshot API.

This public policy acquisition entry point resolves one ref and validates
the index and every ledger at that commit. It returns one immutable
AuthoritySnapshot through authority_transaction.SnapshotTransaction.
The authority_types module owns limits and the AuthorityObjects port.
git_authority.LocalGitAuthority supplies local objects. Decoding uses
authority_index.decode_index for the index and policy models admitted
through toml_adapter for ledger documents.
"""

from jobsworth.authority_index import decode_index
from jobsworth.authority_transaction import SnapshotTransaction
from jobsworth.authority_types import (
    TOTAL_LIMIT,
    AuthorityError,
    AuthorityObjects,
    AuthoritySnapshot,
)
from jobsworth.policy import Ledger
from jobsworth.policy_values import InvalidDocumentError
from jobsworth.toml_adapter import decode_document


def _decode_ledger(content: bytes) -> Ledger:
    """Admit a ledger once, e.g. original grants.toml bytes.

    Returns
    -------
    Ledger
        A frozen ledger after shared syntax and structural admission.

    Raises
    ------
    AuthorityError
        Parser excerpts remain private under static diagnostics.
    """
    try:
        ledger = decode_document(content.decode("utf-8"))
    except UnicodeDecodeError:
        raise AuthorityError("invalid-toml") from None
    except InvalidDocumentError as error:
        code = "invalid-toml" if error.code == "invalid_toml" else "invalid-ledger"
        raise AuthorityError(code) from None
    if not isinstance(ledger, Ledger):
        raise AuthorityError("ledger-namespace")
    return ledger


class _TomlDecoder:
    """Wire both existing codecs without coupling one adapter to another."""

    decode_index = staticmethod(decode_index)
    decode_ledger = staticmethod(_decode_ledger)


def acquire_snapshot(
    source: AuthorityObjects,
    ref: str,
    index_path: str,
    *,
    total_limit: int = TOTAL_LIMIT,
) -> AuthoritySnapshot:
    """Return a snapshot for e.g. ``main`` and ``index.toml`` or AuthorityError.

    Parameters
    ----------
    source : AuthorityObjects
        Object port bound to one trusted Git store.
    ref : str
        Branch name, explicit ref, HEAD or full commit identifier.
    index_path : str
        Canonical file name of the authority index.
    total_limit : int
        Aggregate byte ceiling including the index and all ledgers.

    Returns
    -------
    AuthoritySnapshot
        Complete immutable evidence for the resolved commit.

    Notes
    -----
    AuthorityError propagates if acquisition or validation fails.
    """
    return SnapshotTransaction(source, _TomlDecoder()).collect(
        ref, index_path, total_limit=total_limit
    )
