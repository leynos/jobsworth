"""Encode role-labelled digests for the private retained decision index.

This codec checks the complete wire representation before replay looks up
any supporting documents. A record digest authenticates bytes only relative
to the trusted caller's choice of key.
"""

import typing as typ

from jobsworth.explanation_json import canonical, decode_json, members
from jobsworth.report_store import RetentionError, validate_key


class RecordIndex(typ.NamedTuple):
    """References to four separately stored objects.

    Attributes
    ----------
    receipt : str
        Key for the original report and provenance receipt.
    sidecar : str
        Digest of the historical decision.
    coverage : str
        Digest of the opaque coverage manifest.
    diagnostics : str
        Digest of the original diagnostic bytes.
    """

    receipt: str
    sidecar: str
    coverage: str
    diagnostics: str

    def encode(self) -> bytes:
        """Encode references using the existing canonical JSON format.

        Returns
        -------
        bytes
            Version-one index with separate labels even for equal digests.
        """
        return canonical({"schema_version": 1, **self._asdict()})


def _reference(fields: dict[str, object], name: str) -> str:
    """Admit a reference before consulting the store.

    Returns
    -------
    str
        A complete digest such as the coverage object key.

    Notes
    -----
    A missing or malformed digest fails before lookup.
    """
    key = typ.cast("str", fields.get(name))
    validate_key(key)
    return key


def decode_index(index: bytes) -> RecordIndex:
    """Validate all references and reject non-canonical representations.

    Parameters
    ----------
    index : bytes
        Bounded original bytes verified against a trusted digest.

    Returns
    -------
    RecordIndex
        Four validated keys for the named object kinds.

    Raises
    ------
    RetentionError
        For example, if the index contains an unknown field.
    """
    try:
        fields = members(decode_json(index))
        receipt = _reference(fields, "receipt")
        decision = _reference(fields, "sidecar")
        coverage = _reference(fields, "coverage")
        diagnostics = _reference(fields, "diagnostics")
    except (ValueError, RecursionError, OverflowError) as error:
        raise RetentionError("record-schema") from error
    record = RecordIndex(receipt, decision, coverage, diagnostics)
    if index != record.encode():
        raise RetentionError("record-encoding")
    return record
