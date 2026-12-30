"""Publish a package evaluation without trusting a caller-supplied sidecar."""

import dataclasses as dc
import typing as typ

from jobsworth import explanation, explanation_json, package_evaluation
from jobsworth.retained_decision import publish_record

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.report_store import ReportStore


@dc.dataclass(frozen=True, slots=True)
class PublishedPackage:
    """Bind the returned decision to its private replay keys.

    For example, two evaluations at different times can share an occurrence
    identifier while requiring different record digests.
    """

    decision: package_evaluation.PackageDecision
    occurrence_id: str
    record_digest: str


class PublicationInputs(typ.TypedDict):
    """Supply one receipt and the supporting evidence for its evaluation.

    For example, diagnostics may be empty bytes but must still be supplied.
    """

    evaluated_at: dt.datetime
    receipt: str
    coverage: bytes
    diagnostics: bytes


def publish_package(
    store: ReportStore,
    occurrence: package_evaluation.PackageOccurrence,
    policy: package_evaluation.PackagePolicy,
    **inputs: typ.Unpack[PublicationInputs],
) -> PublishedPackage:
    """Evaluate one supplied occurrence and retain its exact grant trace.

    Parameters
    ----------
    store
        Private store containing the retained report.
    occurrence, policy
        Normalized observation and admitted policy selected by the publisher.
    **inputs
        Trusted receipt key, aware instant and original supporting bytes.

    Returns
    -------
    PublishedPackage
        The assessment and the keys needed to explain it, even on rejection.

    Raises
    ------
    TypeError
        If keywords are missing or unexpected.
    explanation_json.EvidenceError
        If the observation lacks a report digest or pointer.

    Notes
    -----
    Evaluation, binding and storage failures propagate to the caller.
    For example, if a directory sync fails, repeat the call with identical
    inputs before recording a digest in the trusted audit log.
    """
    if inputs.keys() != PublicationInputs.__required_keys__:
        msg = "Expected receipt, evaluated_at, coverage and diagnostics only"
        raise TypeError(msg)
    if not occurrence.report_digest or not occurrence.pointer:
        raise explanation_json.EvidenceError
    decision = package_evaluation.evaluate_package(
        occurrence, policy, inputs["evaluated_at"]
    )
    identifier = explanation_json.occurrence_id(
        occurrence.report_digest, occurrence.pointer
    )
    record = publish_record(
        store,
        identifier,
        inputs["receipt"],
        sidecar=explanation.encode_decision(decision),
        coverage=inputs["coverage"],
        diagnostics=inputs["diagnostics"],
    )
    return PublishedPackage(decision, identifier, record)
