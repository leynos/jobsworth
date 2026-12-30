"""Load one offline policy context.

Bind configured targets to local ledgers and verified pinned snapshots for the
review domain. Never refresh or fall back on missing evidence.
"""

import dataclasses
import pathlib
import typing as typ

from jobsworth import policy
from jobsworth.authority import acquire_snapshot, decode_ledger
from jobsworth.policy_authority import snapshot_guardrails
from jobsworth.policy_composition import (
    CompositionContext,
    Guardrails,
)
from jobsworth.policy_explanation import PolicyInputs
from jobsworth.policy_scopes import ScopeContext
from jobsworth.toml_adapter import decode_document

if typ.TYPE_CHECKING:
    import collections.abc as cabc

    from jobsworth.authority_types import AuthoritySnapshot
    from jobsworth.cache_files import ProofCache


class EvidenceReadError(OSError):
    """The selected evidence could not be read, for example a missing pin."""


class InvalidRequestError(ValueError):
    """The request disagrees with the declared policy context."""


def _ledger(text: str) -> policy.Ledger:
    """Require the ledger document shape before checking layer membership.

    Returns
    -------
    policy.Ledger
        One structurally valid ledger, for example a central grant collection.

    Raises
    ------
    InvalidRequestError
        If a configuration was supplied in place of a ledger.
    """
    document = decode_document(text)
    if not isinstance(document, policy.Ledger):
        raise InvalidRequestError
    return document


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyReader:
    """Bind the concrete file and verified-proof readers for one invocation."""

    read: cabc.Callable[[pathlib.Path, str], str]
    cache_factory: cabc.Callable[[pathlib.Path], ProofCache]

    def _text(self, parent: pathlib.Path, relative: str) -> str:
        """Classify file errors before invoking any policy decoder.

        Returns
        -------
        str
            Decoded text, for example the local ledger.

        Raises
        ------
        EvidenceReadError
            When the file is unavailable.
        InvalidRequestError
            When the supplied document is not UTF-8.
        """
        try:
            return self.read(parent, relative)
        except OSError as error:
            raise EvidenceReadError from error
        except UnicodeDecodeError as error:
            raise InvalidRequestError from error

    def _inputs(
        self,
        config: pathlib.Path,
        target: ScopeContext,
        configuration: policy.Configuration,
        cache: str | None,
    ) -> PolicyInputs:
        """Combine the configured ledger with exactly the requested authority.

        Returns
        -------
        PolicyInputs
            All admitted inputs, for example one local and two central ledgers.

        """
        authority = configuration.authority
        _check_mode(authority.mode, cache)
        local = _ledger(self._text(config.parent, configuration.local_exceptions))
        if cache is None:
            return PolicyInputs(
                local,
                (),
                None,
                CompositionContext(target, (), Guardrails.local_only()),
            )
        snapshot = _pinned_snapshot(self, authority, cache)
        central = tuple(
            decode_ledger(document.content) for document in snapshot.documents[1:]
        )
        context = CompositionContext(
            target, snapshot.groups, snapshot_guardrails(snapshot)
        )
        return PolicyInputs(local, central, snapshot.commit, context)

    def configured_policy(
        self, config: pathlib.Path, root: str, profile: str, cache: str | None
    ) -> PolicyInputs:
        """Bind the literal root and profile without using display IDs.

        Returns
        -------
        PolicyInputs
            Policy for a unique target, for example the root Cargo workspace.

        Raises
        ------
        InvalidRequestError
            If no unique configured target matches.
        """
        configuration = decode_document(self._text(config.parent, config.name))
        if not isinstance(configuration, policy.Configuration):
            raise InvalidRequestError
        pairs = [(target.path, target.profile) for target in configuration.targets]
        if pairs.count((root, profile)) != 1:
            raise InvalidRequestError
        repository = configuration.repository
        return self._inputs(
            config,
            ScopeContext(repository, root, profile, repository),
            configuration,
            cache,
        )


def _pinned_snapshot(
    reader: PolicyReader, authority: policy.Authority, cache: str
) -> AuthoritySnapshot:
    """Require the exact verified proof without attempting remote access.

    Returns
    -------
    AuthoritySnapshot
        The whole pinned transaction, including all groups and limits.

    Raises
    ------
    InvalidRequestError
        If a required pin selector is absent.
    EvidenceReadError
        If the proof is unavailable.
    """
    match authority:
        case policy.Authority(
            mode="pinned",
            repository=str() as repository,
            ref=str() as commit,
            path=str() as index,
        ):
            pass
        case _:
            raise InvalidRequestError
    try:
        proof = reader.cache_factory(pathlib.Path(cache)).load(
            repository, commit, index
        )
    except OSError as error:
        raise EvidenceReadError from error
    if proof is None:
        raise EvidenceReadError
    return acquire_snapshot(proof, commit, index)


class LiveAuthorityError(EvidenceReadError):
    """Report refusal to contact an authority during offline review."""

    reason = "live_authority_unavailable"


def _check_mode(mode: str, cache: str | None) -> None:
    """Reject live and inconsistent modes before opening the local ledger.

    Raises
    ------
    LiveAuthorityError
        For live authority, which requires an online source.
    InvalidRequestError
        For incoherent mode arguments, for example an empty cache path.
    """
    match mode, cache:
        case "live", _:
            raise LiveAuthorityError
        case "local-only", None:
            return
        case "pinned", str() if cache:
            return
        case _:
            raise InvalidRequestError
