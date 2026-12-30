"""Compare complete file evidence against a decoded policy selector.

The evaluator must separately establish coverage, scope and lifecycle.
"""

import dataclasses
import enum
import re
from hashlib import sha256

from jobsworth import policy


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


def _is_file_path(path: str) -> bool:
    """Check that canonical text identifies a file, excluding the root.

    Returns
    -------
    bool
        True for a path such as "main.tf", false for "." or "./main.tf".
    """
    if policy.text_error(path):
        return False
    canonical = policy.relative_path(path)
    return canonical is not None and bool(canonical.parts)


def compare_file(selector: policy.Match, evidence: FileEvidence) -> FileComparison:
    """Compare an admitted selector with evidence for the entire file.

    For example, ``compare_file(selector, FileEvidence(None, "a.tf", b""))``
    returns ``FileComparison.UNKNOWN`` even if the path differs.

    Returns
    -------
    FileComparison
        Unknown for incomplete or malformed observations, otherwise the
        result of exact comparison with the decoded selector.
    """
    rule, path = evidence.identifier, evidence.path
    if not isinstance(rule, str) or not re.fullmatch(policy.CHECKOV_RULE, rule):
        return FileComparison.UNKNOWN
    if not isinstance(path, str) or not _is_file_path(path):
        return FileComparison.UNKNOWN
    if not isinstance(evidence.content, bytes):
        return FileComparison.UNKNOWN
    observed = policy.Match(
        "file",
        rule,
        path=path,
        content_digest=file_digest(evidence.content),
    )
    if selector == observed:
        return FileComparison.SAME
    return FileComparison.DIFFERENT


def file_digest(content: bytes) -> str:
    """Bind all bytes, including whitespace, to a file selector.

    Returns
    -------
    str
        The qualified SHA-256 digest shared by comparison and attribution.
    """
    return "sha256:" + sha256(content).hexdigest()
