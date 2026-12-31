"""Read and admit the policy that governs one local audit.

load_policy reads a configuration and the ledger that it names, beside the
configuration and never from the audited source. It accepts only explicit
local-only authority and a Cargo target that declares its manifest and lock.
"""

import dataclasses as dc
import typing as typ

from jobsworth.explanation_json import canonical, digest
from jobsworth.outcomes import Diagnostic, Exit
from jobsworth.policy import Configuration, Ledger
from jobsworth.source_files import read_member
from jobsworth.toml_adapter import check_documents, decode_document

if typ.TYPE_CHECKING:
    from pathlib import Path

    from jobsworth.policy import Target

_LIMIT = 1024 * 1024
CARGO_PROFILE = "cargo-locked-v1"


class InvalidPolicyError(ValueError):
    """The audit cannot start, for reasons that name no policy content."""

    def __init__(self, *diagnostics: Diagnostic) -> None:
        """Keep every reason, for example an unsupported authority."""
        super().__init__("invalid policy")
        self.diagnostics = diagnostics


@dc.dataclass(frozen=True, slots=True)
class AuditPolicy:
    """Admitted policy and the identity of the bytes that supplied it.

    Attributes
    ----------
    configuration : Configuration
        Repository identity and target inventory.
    ledger : Ledger
        Local grants. It cannot hold central grants.
    digest : str
        Identifier of both original documents together.
    """

    configuration: Configuration
    ledger: Ledger
    digest: str


def cargo_inputs(target: Target) -> tuple[str, str]:
    """Name the manifest and lock that a Cargo target must declare.

    Returns
    -------
    tuple[str, str]
        Repository paths, for example ("a/Cargo.toml", "a/Cargo.lock").
    """
    prefix = "" if target.path == "." else f"{target.path}/"
    return f"{prefix}Cargo.toml", f"{prefix}Cargo.lock"


def _invalid(document: int, location: str, code: str) -> Diagnostic:
    """Locate a fault by document index and JSON Pointer.

    Returns
    -------
    Diagnostic
        For example, key "0:/authority/mode" for the configuration.
    """
    return Diagnostic(Exit.INVALID, code, f"{document}:{location}")


def _read(root: Path, relative: str, index: int) -> bytes:
    """Read one policy document without following links.

    Returns
    -------
    bytes
        The original document.

    Raises
    ------
    InvalidPolicyError
        If the document is missing, unsafe or too large.
    """
    try:
        return read_member(root, relative, _LIMIT)
    except OSError:
        fault = _invalid(index, "/", "unreadable_document")
        raise InvalidPolicyError(fault) from None


def _decode(raw: bytes, index: int) -> Configuration | Ledger:
    """Admit one document, reporting every structural fault by location.

    Returns
    -------
    Configuration | Ledger
        The document in the form that it declares.

    Raises
    ------
    InvalidPolicyError
        If the encoding, syntax or schema is invalid.
    """
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        fault = _invalid(index, "/", "invalid_encoding")
        raise InvalidPolicyError(fault) from None
    faults = check_documents([text])
    if faults:
        raise InvalidPolicyError(
            *(_invalid(index, item.location, item.code) for item in faults)
        )
    return decode_document(text)


def _undeclared(targets: tuple[Target, ...]) -> tuple[Diagnostic, ...]:
    """Find Cargo targets that omit an input needed for complete evidence.

    Returns
    -------
    tuple[Diagnostic, ...]
        One fault for each incomplete target, for example without a lock.
    """
    return tuple(
        _invalid(0, f"/targets/{index}/inputs", "missing_input")
        for index, target in enumerate(targets)
        if target.profile == CARGO_PROFILE
        and not {*cargo_inputs(target)} <= {*target.inputs}
    )


def _admit(raw: bytes) -> Configuration:
    """Require a configuration that a local audit can carry out.

    Returns
    -------
    Configuration
        For example, one local-only Cargo target with both of its inputs.

    Raises
    ------
    InvalidPolicyError
        If the authority is not local-only or a target omits an input.
    """
    configuration = _decode(raw, 0)
    if not isinstance(configuration, Configuration):
        raise InvalidPolicyError(_invalid(0, "/document_type", "unexpected_document"))
    # Local grants alone must never stand in for an unavailable authority.
    if configuration.authority.mode != "local-only":
        fault = _invalid(0, "/authority/mode", "unsupported_authority")
        raise InvalidPolicyError(fault)
    faults = _undeclared(configuration.targets)
    if faults:
        raise InvalidPolicyError(*faults)
    return configuration


def load_policy(path: Path) -> AuditPolicy:
    """Load one configuration and its ledger, for example "jobsworth.toml".

    Parameters
    ----------
    path : Path
        Configuration chosen by the operator. The ledger's path is relative to
        the directory that holds it.

    Returns
    -------
    AuditPolicy
        Policy that is ready to evaluate.

    Raises
    ------
    InvalidPolicyError
        If either document is unusable or the authority is not local-only.
    """
    raw = _read(path.parent, path.name, 0)
    configuration = _admit(raw)
    raw_ledger = _read(path.parent, configuration.local_exceptions, 1)
    ledger = _decode(raw_ledger, 1)
    if not isinstance(ledger, Ledger) or not ledger.is_local:
        raise InvalidPolicyError(_invalid(1, "/document_type", "unexpected_document"))
    identity = digest(canonical([digest(raw), digest(raw_ledger)]))
    return AuditPolicy(configuration, ledger, identity)
