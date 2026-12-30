"""Publish a package evaluation without trusting a caller-supplied sidecar."""

import dataclasses as dc
import typing as typ

from jobsworth import explanation, explanation_json, package_evaluation
from jobsworth.authority_modes import PendingPublication
from jobsworth.report_store import RetentionError
from jobsworth.retained_decision import PolicyReceipt, publish_record
from jobsworth.selected_policy import consistent_selection

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.authority_modes import AuthoritySelection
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

    Notes
    -----
    Invalid keywords raise TypeError. Missing coordinates raise EvidenceError.
    Evaluation, binding and storage failures propagate to the caller.
    For example, if a directory sync fails, repeat the call with identical
    inputs before recording a digest in the trusted audit log.
    """
    _check_inputs(inputs)
    decision = package_evaluation.evaluate_package(
        occurrence, policy, inputs["evaluated_at"]
    )
    return _publish(store, decision, inputs["receipt"], inputs)


def _check_inputs(inputs: PublicationInputs) -> None:
    """Reject extra or missing fields, for example an injected sidecar.

    Raises
    ------
    TypeError
        If keywords are missing or unexpected.
    """
    if inputs.keys() != PublicationInputs.__required_keys__:
        msg = "Expected receipt, evaluated_at, coverage and diagnostics only"
        raise TypeError(msg)


def _publish(
    store: ReportStore,
    decision: package_evaluation.PackageDecision,
    receipt: str | PolicyReceipt,
    inputs: PublicationInputs,
) -> PublishedPackage:
    """Retain the same evaluated decision, including rejected grants.

    Returns
    -------
    PublishedPackage
        Private replay keys and the original evaluation.

    Raises
    ------
    explanation_json.EvidenceError
        If either report coordinate is absent.
    """
    occurrence = decision.occurrence
    if not occurrence.report_digest or not occurrence.pointer:
        raise explanation_json.EvidenceError
    identifier = explanation_json.occurrence_id(
        occurrence.report_digest, occurrence.pointer
    )
    record = publish_record(
        store,
        identifier,
        receipt,
        sidecar=explanation.encode_decision(decision),
        coverage=inputs["coverage"],
        diagnostics=inputs["diagnostics"],
    )
    return PublishedPackage(decision, identifier, record)


@dc.dataclass(frozen=True, slots=True)
class SelectedPackagePolicy:
    """Pair a trusted acquisition result with its admitted local ledgers."""

    selection: AuthoritySelection | PendingPublication
    local: package_evaluation.LocalPolicy

    def reference(self) -> str:
        """Identify effective policy independently of the cache hit state.

        Returns
        -------
        str
            A versioned receipt value with mode, commit and content digest.

        Raises
        ------
        RetentionError
            For example, when a live selection still awaits publication.
        """
        selected = self.selection
        if isinstance(selected, PendingPublication) or not consistent_selection(
            selected
        ):
            raise RetentionError("policy-selection")
        snapshot = selected.snapshot
        documents = snapshot.documents if snapshot else ()
        identity = {
            "documents": [(item.path, item.digest) for item in documents],
            "groups": snapshot.groups if snapshot else (),
            "local": dc.asdict(self.local),
        }
        digest = explanation_json.digest(explanation_json.canonical(identity))
        return (
            f"selected-v1:{selected.mode}:{selected.commit or '-'}:"
            f"{digest.removeprefix('sha256:')}"
        )


@dc.dataclass(frozen=True, slots=True)
class SelectedPublication:
    """Preserve the selection trace even when no decision can be published."""

    evaluation: package_evaluation.SelectedPackageDecision
    publication: PublishedPackage | None


def publish_selected_package(
    store: ReportStore,
    occurrence: package_evaluation.PackageOccurrence,
    policy: SelectedPackagePolicy,
    **inputs: typ.Unpack[PublicationInputs],
) -> SelectedPublication:
    """Publish a decision only under the policy bound to its receipt.

    Parameters
    ----------
    store
        Private storage used to retain the report.
    occurrence
        Normalized facts from that report.
    policy
        Verified selection and local ledgers used to derive the receipt policy.
    **inputs
        Exact receipt, evaluation instant, coverage and diagnostics.

    Returns
    -------
    SelectedPublication
        A failed live lookup, for example, returns its trace and no publication.

    Notes
    -----
    Invalid input, policy, evidence and storage errors propagate. The caller
    must use the same policy reference when retaining the report.
    """
    _check_inputs(inputs)
    result = package_evaluation.evaluate_selected_package(
        occurrence, policy.selection, policy.local, inputs["evaluated_at"]
    )
    if result.decision is None:
        return SelectedPublication(result, None)
    receipt = PolicyReceipt(inputs["receipt"], policy.reference())
    published = _publish(store, result.decision, receipt, inputs)
    return SelectedPublication(result, published)
