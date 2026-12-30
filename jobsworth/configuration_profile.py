"""Bind supplied configuration checks to an explicitly admitted file inventory.

Profile wrappers fix ownership and capability. This module composes the
check_coverage and file_identity contracts without granting findings or
assuming anything about the processing of files outside this target.
"""

import collections.abc as cabc
import dataclasses
import itertools
from collections import Counter

from jobsworth import check_coverage as checks
from jobsworth import file_identity, outcomes, policy, policy_values


@dataclasses.dataclass(frozen=True, slots=True)
class SourceFile:
    """A private file capture with independent digest and document admission.

    Supply None for bytes whose completeness is uncertain. Only a positive
    admission attestation means that the document was accepted as this kind.
    """

    path: str
    content: bytes | None = dataclasses.field(repr=False)
    digest: str
    admitted: bool


@dataclasses.dataclass(frozen=True, slots=True)
class ProfileInput:
    """Bounded evidence for one target, for example two playbooks in one report."""

    target: policy.Target
    rules: tuple[str, ...]
    files: tuple[SourceFile, ...]
    records: tuple[checks.CheckRecord, ...]


@dataclasses.dataclass(frozen=True, slots=True, order=True)
class ProfileGap:
    """One private attribution problem, for example a missing source file."""

    code: str
    path: str = ""


@dataclasses.dataclass(frozen=True, slots=True)
class Finding:
    """A failed record and its exact match identity, if established."""

    record: checks.CheckRecord
    identity: policy.Match | None


@dataclasses.dataclass(frozen=True, slots=True)
class ProfileResult:
    """Retain pair evidence and profile gaps independently of failed findings."""

    checks: checks.CheckResult
    gaps: tuple[ProfileGap, ...]
    findings: tuple[Finding, ...]

    @property
    def complete(self) -> bool:
        """Check execution and file admission together.

        Returns
        -------
        bool
            True even with failed findings if all evidence is present.
        """
        return not self.gaps and self.checks.coverage.status is outcomes.Exit.CLEAR


type Ownership = cabc.Callable[[str, str], bool]


def _canonical(path: str, *, is_file: bool) -> bool:
    """Check exact spelling using the policy adapter.

    Returns
    -------
    bool
        False for paths with aliases such as a parent segment.
    """
    try:
        policy_values.path(path, "/path", is_file=is_file)
    except policy_values.InvalidDocumentError:
        return False
    return ":" not in path and all(part == part.strip() for part in path.split("/"))


def _source_gaps(source: SourceFile) -> cabc.Iterator[ProfileGap]:
    """Verify the entire capture before assigning identity.

    Yields
    ------
    ProfileGap
        Separate gaps for rejected admission and missing or changed bytes.
    """
    if source.admitted is not True:
        yield ProfileGap("unadmitted", source.path)
    if not isinstance(source.content, bytes):
        yield ProfileGap("missing_bytes", source.path)
    elif source.digest != file_identity.file_digest(source.content):
        yield ProfileGap("digest_mismatch", source.path)


def _file_gaps(request: ProfileInput, accepts: Ownership) -> cabc.Iterator[ProfileGap]:
    """Check the file inventory in both directions.

    Yields
    ------
    ProfileGap
        For example, two conflicting captures invalidate both.
    """
    target = request.target
    declared = set(target.inputs)
    counts = Counter(source.path for source in request.files)
    for path in declared:
        if not _canonical(path, is_file=True) or not accepts(target.path, path):
            yield ProfileGap("wrong_owner", path)
    yield from _capture_gaps(declared, counts)
    for source in request.files:
        yield from _source_gaps(source)


def _findings(
    result: checks.CheckResult, digests: dict[str, str]
) -> cabc.Iterator[Finding]:
    """Keep ambiguous records without manufacturing an identity.

    Yields
    ------
    Finding
        One result per failed record with the original pointer.
    """
    executed = checks.executed_pairs(result)
    for record in result.records:
        if record.outcome != "failed":
            continue
        pair = record.pair
        digest = digests.get(pair.path)
        identity = None
        if pair in executed and digest is not None:
            identity = policy.Match(
                "file", pair.rule, path=pair.path, content_digest=digest
            )
        yield Finding(record, identity)


def reconcile_profile(
    request: ProfileInput, *, profile: str, capability: str, accepts: Ownership
) -> ProfileResult:
    """Apply a fixed profile contract to one bounded report.

    The caller bounds the product of files and rules and verifies provenance
    and pointer resolution. Only a profile wrapper supplies the contract.

    Returns
    -------
    ProfileResult
        An unrelated missing file leaves a sound failure attributable.
    """
    target = request.target
    expected = tuple(
        itertools.starmap(
            checks.CheckPair, itertools.product(target.inputs, request.rules)
        )
    )
    result = checks.reconcile_checks(expected, request.records)
    gaps = list(_file_gaps(request, accepts))
    target_gaps = _target_gaps(target, profile, capability)
    blocked = {gap.path for gap in gaps}
    digests = {
        item.path: item.digest for item in request.files if item.path not in blocked
    }
    findings = tuple(_findings(result, {} if target_gaps else digests))
    return ProfileResult(result, tuple(sorted(gaps + target_gaps)), findings)


def _target_gaps(
    target: policy.Target, profile: str, capability: str
) -> list[ProfileGap]:
    """Identify problems that prevent attribution for the entire target.

    Returns
    -------
    list[ProfileGap]
        For example, a mismatched capability invalidates every identity.
    """
    gaps: list[ProfileGap] = []
    if target.profile != profile or target.required_capabilities != (capability,):
        gaps.append(ProfileGap("wrong_profile"))
    if not _canonical(target.path, is_file=False):
        gaps.append(ProfileGap("invalid_root"))
    return gaps


def _capture_gaps(
    declared: set[str], counts: Counter[str]
) -> cabc.Iterator[ProfileGap]:
    """Compare capture multiplicity independently of the content.

    Yields
    ------
    ProfileGap
        A repeated file can also be unexpected.
    """
    yield from (ProfileGap("missing_file", path) for path in declared - counts.keys())
    yield from (
        ProfileGap("unexpected_file", path) for path in counts.keys() - declared
    )
    yield from (
        ProfileGap("duplicate_file", path) for path in counts if counts[path] > 1
    )
