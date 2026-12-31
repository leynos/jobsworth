"""Retain one target's evidence and decide each of its findings.

Evaluation applies one policy at one instant for a whole audit. It stores
native evidence before any decision that refers to it, and turns a storage
failure into a named problem so that the audit cannot appear complete.
"""

import dataclasses as dc
import typing as typ

from jobsworth.audit_records import (
    AuditedFinding,
    TargetEvidence,
    TargetResult,
    encode_coverage,
    encode_diagnostics,
)
from jobsworth.cargo_findings import BoundFinding, bind_findings
from jobsworth.composition_core import Guardrails
from jobsworth.explanation_json import EvidenceError, digest
from jobsworth.package_evaluation import PackageOccurrence, PackagePolicy
from jobsworth.package_publication import publish_package
from jobsworth.report_store import Provenance, RetentionError, retain

if typ.TYPE_CHECKING:
    import datetime as dt

    from jobsworth.audit_policy import AuditPolicy
    from jobsworth.policy import Target
    from jobsworth.report_store import ReportStore


@dc.dataclass(frozen=True, slots=True)
class Evaluation:
    """Policy, storage and the one instant shared by every decision."""

    policy: AuditPolicy
    store: ReportStore
    evaluated_at: dt.datetime

    def publish(self, evidence: TargetEvidence) -> TargetResult:
        """Retain a target's evidence and decide each of its findings.

        Returns
        -------
        TargetResult
            Stored objects and decisions, or a named storage failure.
        """
        try:
            return self._publish(evidence)
        except OSError, RetentionError, EvidenceError:
            return TargetResult(evidence, failures=("evidence-unretained",))

    def _put(self, kind: typ.Literal["coverage", "diagnostics"], data: bytes) -> str:
        """Store one supporting record under its own digest.

        Returns
        -------
        str
            The digest, for example of a coverage record.
        """
        key = digest(data)
        self.store.put(kind, key, data)
        return key

    def _publish(self, evidence: TargetEvidence) -> TargetResult:
        """Store native evidence before the decisions that refer to it.

        Returns
        -------
        TargetResult
            Every object that was stored and every decision.
        """
        coverage = encode_coverage(evidence, self.evaluated_at)
        diagnostics = encode_diagnostics(evidence)
        objects = {
            "coverage": self._put("coverage", coverage),
            "diagnostics": self._put("diagnostics", diagnostics),
        }
        native = evidence.native
        if native is None:
            return TargetResult(evidence, tuple(objects.items()))
        if native.graph.metadata is not None:
            objects["metadata"] = digest(native.graph.metadata)
            self.store.put("report", objects["metadata"], native.graph.metadata)
        scan = native.scan
        if scan.report is None or scan.feed is None:
            return TargetResult(evidence, tuple(objects.items()))
        objects["report"] = digest(scan.report)
        objects["receipt"] = retain(
            self.store,
            scan.report,
            Provenance(
                scanner="trivy",
                version=native.scanner_version,
                document="trivy-json-2",
                feed=scan.feed.identity,
                source=evidence.source,
                inputs=evidence.inputs,
                policy=self.policy.digest,
                evaluated_at=self.evaluated_at,
            ),
        )
        findings = tuple(
            AuditedFinding(
                bound,
                publish_package(
                    self.store,
                    self._occurrence(evidence.target, bound, objects["report"]),
                    self._package_policy(),
                    evaluated_at=self.evaluated_at,
                    receipt=objects["receipt"],
                    coverage=coverage,
                    diagnostics=diagnostics,
                ),
            )
            for bound in bind_findings(scan.findings, native.lock, native.graph)
        )
        return TargetResult(evidence, tuple(objects.items()), findings)

    def _occurrence(
        self, target: Target, bound: BoundFinding, report: str
    ) -> PackageOccurrence:
        """Normalize a finding without filling in an unknown source.

        Returns
        -------
        PackageOccurrence
            The facts that a grant must match exactly.
        """
        return PackageOccurrence(
            repository=self.policy.configuration.repository,
            target_path=target.path,
            profile=target.profile,
            advisory=bound.finding.advisory,
            ecosystem="cargo",
            name=bound.finding.name,
            version=bound.finding.version,
            source=bound.source,
            report_digest=report,
            pointer=bound.finding.pointer,
        )

    def _package_policy(self) -> PackagePolicy:
        """Apply the local ledger alone, as local-only authority requires.

        Returns
        -------
        PackagePolicy
            Policy without central grants or groups.
        """
        return PackagePolicy(
            central=(),
            local=(self.policy.ledger,),
            local_repository=self.policy.configuration.repository,
            groups=(),
            guardrails=Guardrails(allow_local_exceptions=True),
        )
