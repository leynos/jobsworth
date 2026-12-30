"""Read only configured policy and verified local proof for private explanation."""

import dataclasses
import datetime as dt
import json
import pathlib
import re
import sys
import typing as typ

import cyclopts

from jobsworth import policy
from jobsworth.authority import acquire_snapshot
from jobsworth.authority_types import AuthorityError, AuthoritySnapshot
from jobsworth.cache_files import ProofCache
from jobsworth.policy_authority import snapshot_guardrails
from jobsworth.policy_cache import ProofError
from jobsworth.policy_composition import (
    CompositionContext,
    CompositionError,
    Guardrails,
)
from jobsworth.policy_diagnostics import InvalidDocumentError
from jobsworth.policy_explanation import PolicyInputs, describe_policy
from jobsworth.policy_files import read_policy_file
from jobsworth.policy_review_json import render_review

if typ.TYPE_CHECKING:
    import collections.abc as cabc
from jobsworth.policy_scopes import ScopeContext
from jobsworth.toml_adapter import decode_document


class EvidenceReadError(OSError):
    """The selected evidence could not be read, for example a missing pin."""


class InvalidRequestError(ValueError):
    """The request disagrees with the declared policy context."""


@cyclopts.Parameter(name="*")
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Request:
    """Request one review, for example of the configured root Cargo profile."""

    config: str
    root: str
    profile: str
    at: str
    cache: str | None = None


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
            _ledger(document.content.decode()) for document in snapshot.documents[1:]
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


def parse_instant(at: str) -> dt.datetime:
    """Parse an explicit calendar instant with no rounding.

    Returns
    -------
    dt.datetime
        UTC evaluation time, for example midnight exactly at expiry.

    Raises
    ------
    InvalidRequestError
        If seconds, UTC or an exact calendar date are missing.
    """
    if not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z",
        at,
    ):
        raise InvalidRequestError
    try:
        return dt.datetime.fromisoformat(at)
    except ValueError as error:
        raise InvalidRequestError from error


def policy_explain(*, request: Request) -> None:
    """Explain configured policy as private JSON without accepting occurrences.

    Use --config FILE --root . --profile cargo-locked-v1 --at 2026-01-01T00:00:00Z.
    Pinned mode requires --cache DIRECTORY containing verified evidence.
    Live mode is unavailable offline. Protect output like the original ledger.
    """
    try:
        instant = parse_instant(request.at)
        reader = PolicyReader(read_policy_file, ProofCache)
        inputs = reader.configured_policy(
            pathlib.Path(request.config), request.root, request.profile, request.cache
        )
    except EvidenceReadError, AuthorityError, ProofError:
        print("incomplete_evidence", file=sys.stderr)
        sys.exit(2)
    except InvalidRequestError, InvalidDocumentError:
        print("invalid_request", file=sys.stderr)
        sys.exit(3)
    try:
        review = describe_policy(inputs, instant)
    except CompositionError:
        print("invalid_request", file=sys.stderr)
        sys.exit(3)
    result = render_review(review)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
