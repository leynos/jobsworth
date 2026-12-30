"""Bind historical decisions to retained reports and opaque supporting bytes.

A trusted publisher chooses the receipt, coverage and diagnostics. Readers
verify that association without interpreting supporting bytes as a pass.
"""

import dataclasses
import datetime as dt
import typing as typ

from jobsworth.explanation import render_verified
from jobsworth.explanation_json import digest
from jobsworth.explanation_schema import verify_record
from jobsworth.policy_values import timestamp
from jobsworth.record_codec import RecordIndex, decode_index
from jobsworth.report_store import (
    RECEIPT_LIMIT,
    RECORD_LIMIT,
    RetentionError,
    recover,
    validate_key,
    verify_object,
)

if typ.TYPE_CHECKING:
    from jobsworth.explanation_schema import VerifiedRecord
    from jobsworth.report_store import ObjectKind, ReportStore


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyReceipt:
    """Require a particular policy reference when binding an existing receipt."""

    key: str
    reference: str | None


def _matches(receipt: PolicyReceipt, policy: str) -> bool:
    """Check the selected reference or a legacy caller's opaque value.

    Returns
    -------
    bool
        False if a legacy publisher tries to claim selected provenance.
    """
    if receipt.reference is None:
        return not policy.startswith("selected-v1:")
    return receipt.reference == policy


def _bind(
    store: ReportStore, occurrence: str, receipt: str | PolicyReceipt, sidecar: bytes
) -> VerifiedRecord:
    """Check the sidecar against the original report and exact UTC instant.

    Returns
    -------
    VerifiedRecord
        The same verified decision used by file replay.

    Raises
    ------
    RetentionError
        For example, a receipt from an evaluation one microsecond later.
    """
    key = receipt.key if isinstance(receipt, PolicyReceipt) else receipt
    raw, facts = recover(store, key)
    if isinstance(receipt, PolicyReceipt) and not _matches(receipt, facts.policy):
        raise RetentionError("policy-reference")
    try:
        verified = verify_record(occurrence, sidecar, raw)
        instant = typ.cast("str", verified.fields["evaluated_at"])
        # fromisoformat alone silently truncates excess fractional digits.
        timestamp(instant, "/evaluated_at")
    except (ValueError, RecursionError, OverflowError) as error:
        raise RetentionError("decision-binding") from error
    if dt.datetime.fromisoformat(instant) != facts.evaluated_at:
        raise RetentionError("evaluation-time")
    return verified


class SupportingBytes(typ.TypedDict):
    """The three original, independently bounded documents accompanying a receipt."""

    sidecar: bytes
    coverage: bytes
    diagnostics: bytes


def publish_record(
    store: ReportStore,
    occurrence: str,
    receipt: str | PolicyReceipt,
    **support: typ.Unpack[SupportingBytes],
) -> str:
    """Publish a trusted association, writing the index last.

    Returns
    -------
    str
        The private record digest to pass to replay_record.

    Raises
    ------
    RetentionError
        For example, if the sidecar refers to a different report.

    Notes
    -----
    A trusted caller supplies the receipt key from retain and the original
    supporting bytes. On OSError retry unchanged inputs. A failed sync can
    leave objects visible. Empty diagnostics remain distinct from absence.
    """
    if support.keys() != {"sidecar", "coverage", "diagnostics"}:
        raise RetentionError("supporting-fields")
    sidecar = support["sidecar"]
    coverage = support["coverage"]
    diagnostics = support["diagnostics"]
    for data in (sidecar, coverage, diagnostics):
        if not isinstance(data, bytes) or len(data) > RECEIPT_LIMIT:
            raise RetentionError("supporting-size")
    binding = PolicyReceipt(receipt, None) if isinstance(receipt, str) else receipt
    _bind(store, occurrence, binding, sidecar)
    decision_key = digest(sidecar)
    coverage_key = digest(coverage)
    diagnostics_key = digest(diagnostics)
    index = RecordIndex(
        binding.key, decision_key, coverage_key, diagnostics_key
    ).encode()
    key = digest(index)
    store.put("sidecar", decision_key, sidecar)
    store.put("coverage", coverage_key, coverage)
    store.put("diagnostics", diagnostics_key, diagnostics)
    store.put("record", key, index)
    return key


def _read(store: ReportStore, kind: ObjectKind, key: str) -> bytes:
    """Check the size and digest independently of the storage adapter.

    Returns
    -------
    bytes
        Original bytes, for example the diagnostic stream.

    Notes
    -----
    Oversized or inconsistent evidence raises RetentionError.
    """
    data = store.get(kind, key)
    verify_object(data, key, RECORD_LIMIT if kind == "record" else RECEIPT_LIMIT)
    return data


def replay_record(store: ReportStore, occurrence: str, key: str) -> bytes:
    """Replay a trusted record without re-evaluating the current policy.

    Returns
    -------
    bytes
        Canonical explanation, identical to direct file replay.

    Raises
    ------
    RetentionError
        If any binding fails, including a changed supporting object.

    Notes
    -----
    Missing or unreadable objects raise RetentionError with a fixed reason.
    """
    try:
        return _replay(store, occurrence, key)
    except FileNotFoundError as error:
        raise RetentionError("missing") from error
    except OSError as error:
        raise RetentionError("unreadable") from error


def _replay(store: ReportStore, occurrence: str, key: str) -> bytes:
    """Verify all linked objects before projecting a decision.

    Returns
    -------
    bytes
        The verified explanation, including any rejection reasons.
    """
    validate_key(key)
    index = _read(store, "record", key)
    record = decode_index(index)
    _read(store, "coverage", record.coverage)
    _read(store, "diagnostics", record.diagnostics)
    sidecar = _read(store, "sidecar", record.sidecar)
    return render_verified(_bind(store, occurrence, record.receipt, sidecar))
