"""Verify the closed recorded-decision envelope against original evidence.

Bind the occurrence to its report and pointer before returning typed grants
and evidence gaps to the explanation renderer.
"""

import dataclasses
import datetime as dt
import typing as typ

from jobsworth.explanation_grants import grant_outcomes, string_list, text_field
from jobsworth.explanation_json import (
    decode_json,
    digest,
    members,
    occurrence_id,
    require,
)
from jobsworth.explanation_pointer import verify_pointer

if typ.TYPE_CHECKING:
    from jobsworth import package_evaluation as evaluation

_FIELDS = frozenset({
    "schema_version",
    "occurrence",
    "report_digest",
    "pointer",
    "evaluated_at",
    "evidence_gaps",
    "unmatched_withdrawals",
    "grants",
})


@dataclasses.dataclass(frozen=True, slots=True)
class VerifiedRecord:
    """A closed sidecar and its validated inputs to the evaluator predicates."""

    fields: dict[str, object]
    outcomes: tuple[evaluation.GrantOutcome, ...]
    gaps: tuple[str, ...]


def verify_record(occurrence: str, sidecar: bytes, report: bytes) -> VerifiedRecord:
    """Admit one complete envelope before any status projection.

    Returns
    -------
    VerifiedRecord
        For example, an empty grant list alongside a missing source gap.

    Notes
    -----
    Validation propagates EvidenceError for invalid evidence, UnicodeError
    for invalid encoding, ValueError for malformed data and RecursionError
    for excessive nesting.
    """
    data = members(decode_json(sidecar))
    require(condition=data.keys() == _FIELDS)
    version = data["schema_version"]
    require(condition=type(version) is int and version == 1)
    pointer = text_field(data["pointer"])
    expected = text_field(data["report_digest"])
    require(
        condition=occurrence == data["occurrence"] == occurrence_id(expected, pointer)
    )
    require(condition=expected == digest(report))
    verify_pointer(report, pointer)
    instant = dt.datetime.fromisoformat(text_field(data["evaluated_at"]))
    require(condition=instant.utcoffset() == dt.timedelta(0))
    string_list(data["unmatched_withdrawals"])
    return VerifiedRecord(
        fields=data,
        outcomes=grant_outcomes(data["grants"]),
        gaps=tuple(string_list(data["evidence_gaps"])),
    )
