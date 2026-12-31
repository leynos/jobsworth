"""Encode Git proofs and decode strict cache envelopes.

The verified cache binds each record to its authority, commit and index.
GitProof verifies object membership before decoded evidence leaves the codec.
"""

import base64
import binascii
import hashlib
import json

from jobsworth.git_membership import MAX_OBJECTS, OBJECT_LIMIT, PROOF_LIMIT, GitProof
from jobsworth.policy_cache import ProofError

BASE64_GROUP_BYTES = 3
BASE64_PADDING_BYTES = 2
ENVELOPE_FIELD_COUNT = 5


CACHE_FORMAT_VERSION = 1


ENCODED_LIMIT = 32 * OBJECT_LIMIT


def decode_envelope(data: bytes, authority: str, commit: str, index: str) -> GitProof:
    """Reject envelope substitution and malformed or excessive object data.

    Returns
    -------
    GitProof
        The decoded and independently verified proof.

    Raises
    ------
    ProofError
        The envelope, identity, object types or bounds are invalid.
    """
    try:
        value = json.loads(data, object_pairs_hook=_unique)
        match value:
            case {
                "version": version,
                "authority": stored_authority,
                "commit": stored_commit,
                "index": stored_index,
                "objects": records,
            } if (
                type(version) is int
                and version == CACHE_FORMAT_VERSION
                and len(value) == ENVELOPE_FIELD_COUNT
            ):
                if (stored_authority, stored_commit, stored_index) != (
                    authority,
                    commit,
                    index,
                ):
                    raise ProofError("cache-identity")
                objects = _decode_objects(records)
            case _:
                raise ProofError("cache-format")
        proof = GitProof(commit, objects)
        proof.verify()
    except (
        ValueError,
        TypeError,
        KeyError,
        UnicodeError,
        binascii.Error,
        RecursionError,
    ):
        raise ProofError("invalid-cache") from None
    return proof


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate envelope keys before object membership validation.

    Returns
    -------
    dict[str, object]
        The unique key/value pairs.

    Raises
    ------
    ProofError
        A key is present more than once.
    """
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProofError("duplicate-cache-key")
        result[key] = value
    return result


def _decode_objects(records: object) -> dict[str, tuple[str, bytes]]:
    """Decode the bounded raw Git object records from an envelope.

    Returns
    -------
    dict[str, tuple[str, bytes]]
        Object types and raw bytes indexed by Git object ID.

    Raises
    ------
    ProofError
        Object structure or any per-object or aggregate size is invalid.
    """
    if not isinstance(records, dict) or len(records) > MAX_OBJECTS:
        raise ProofError("cache-objects")
    objects = {}
    total = 0
    max_encoded = (OBJECT_LIMIT + BASE64_PADDING_BYTES) // BASE64_GROUP_BYTES * 4
    for key, record in records.items():
        match key, record:
            case str() as key, list([str() as kind, str() as encoded]):
                pass
            case _:
                raise ProofError("cache-object")
        if len(encoded) > max_encoded:
            raise ProofError("cache-object-size")
        content = base64.b64decode(encoded, validate=True)
        total += len(content)
        if total > PROOF_LIMIT:
            raise ProofError("cache-total")
        objects[key] = (kind, content)
    return objects


def cache_key(authority: str, commit: str, index: str) -> str:
    """Return a hexadecimal cache key bound to exact request and format version.

    Returns
    -------
    str
    """
    return hashlib.sha256(
        json.dumps([CACHE_FORMAT_VERSION, authority, commit, index]).encode()
    ).hexdigest()


def encode_envelope(authority: str, index: str, proof: GitProof) -> bytes:
    """Encode a verified generation, e.g. for an immutable pin.

    Returns
    -------
    bytes
        Canonical JSON bounded by the same limit as the file reader.

    Raises
    ------
    ProofError
        The encoded envelope exceeds its limit.
    """
    value = {
        "version": CACHE_FORMAT_VERSION,
        "authority": authority,
        "commit": proof.commit,
        "index": index,
        "objects": {
            key: [kind, base64.b64encode(data).decode("ascii")]
            for key, (kind, data) in proof.objects.items()
        },
    }
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    if len(data) > ENCODED_LIMIT:
        raise ProofError("cache-size")
    return data
