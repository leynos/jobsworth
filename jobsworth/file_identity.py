"""Compare complete file evidence against a decoded policy selector.

The evaluator must separately establish coverage, scope and lifecycle.
"""

import dataclasses
import enum
import typing as typ
from hashlib import sha256

from jobsworth import policy_values

if typ.TYPE_CHECKING:
    from jobsworth.policy import Match


class FileComparison(enum.Enum):
    """Describe identity only, for example ``FileComparison.UNKNOWN``."""

    SAME = enum.auto()
    DIFFERENT = enum.auto()
    UNKNOWN = enum.auto()


@dataclasses.dataclass(frozen=True, slots=True)
class FileEvidence:
    """Supply raw bytes, for example ``FileEvidence("checkov:X", "a.tf", b"")``."""

    identifier: str | None
    path: str | None
    content: bytes | None


def compare_file(selector: Match, evidence: FileEvidence) -> FileComparison:
    """Compare an admitted selector with evidence for the entire file.

    For example, ``compare_file(selector, FileEvidence(None, "a.tf", b""))``
    returns ``FileComparison.UNKNOWN`` even if the path differs.

    Returns
    -------
    FileComparison
        Unknown for incomplete or malformed observations, otherwise the
        result of exact comparison with the decoded selector.
    """
    if not isinstance(evidence.content, bytes):
        return FileComparison.UNKNOWN
    digest = "sha256:" + sha256(evidence.content).hexdigest()
    subject = {"type": "file", "path": evidence.path, "content_digest": digest}
    try:
        policy_values.match(
            {"identifier": evidence.identifier, "subject": subject}, "/match"
        )
    except policy_values.InvalidDocumentError:
        return FileComparison.UNKNOWN

    expected = (
        selector.subject_type,
        selector.identifier,
        selector.path,
        selector.content_digest,
    )
    observed = ("file", evidence.identifier, evidence.path, digest)
    if expected == observed:
        return FileComparison.SAME
    return FileComparison.DIFFERENT
