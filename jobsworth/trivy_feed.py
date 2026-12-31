"""Identify the vulnerability database that a Trivy scan used.

trivy_collection reads the metadata file beside the database and passes its
bytes here. Only the published schema version and times are interpreted.
"""

import dataclasses as dc
import datetime as dt
import typing as typ

from jobsworth.explanation_json import decode_json, digest, members

_FEED_VERSION = 2


@dc.dataclass(frozen=True, slots=True)
class Feed:
    """Identify the vulnerability database used for a scan.

    Attributes
    ----------
    identity : str
        Schema version and publication time, for example
        ``trivy-db:2:2026-12-31T07:08:14Z``.
    database, metadata : str
        SHA-256 identifiers of the two database files.
    next_update : str
        When the publisher expected to replace this database.
    """

    identity: str
    database: str
    metadata: str
    next_update: str


def _stamp(record: dict[str, object], name: str) -> str:
    """Read a publication time without changing its precision.

    Returns
    -------
    str
        The original text, for example "2026-12-31T07:08:14Z".

    Raises
    ------
    ValueError
        If the member is text without a time and zone.

    Notes
    -----
    TypeError propagates if the member is not text.
    """
    value = typ.cast("str", record[name])
    if dt.datetime.fromisoformat(value).tzinfo is None:
        raise ValueError
    return value


def describe_feed(raw: bytes, database: str) -> Feed | None:
    """Read the database's published version and times.

    Returns
    -------
    Feed | None
        None for malformed metadata or an unsupported database.
    """
    try:
        record = members(decode_json(raw))
        if type(record["Version"]) is not int or record["Version"] != _FEED_VERSION:
            return None
        return Feed(
            identity=f"trivy-db:{_FEED_VERSION}:{_stamp(record, 'UpdatedAt')}",
            database=database,
            metadata=digest(raw),
            next_update=_stamp(record, "NextUpdate"),
        )
    except ValueError, TypeError, KeyError, RecursionError:
        return None
