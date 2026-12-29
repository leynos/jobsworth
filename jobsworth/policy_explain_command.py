"""Read only configured policy and verified local proof for private explanation."""

import dataclasses
import datetime as dt
import json
import pathlib
import re
import sys

import cyclopts

from jobsworth import policy
from jobsworth.authority import acquire_snapshot
from jobsworth.authority_types import AuthorityError, AuthoritySnapshot
from jobsworth.cache_files import ProofCache
from jobsworth.policy_authority import snapshot_guardrails
from jobsworth.policy_cache import ProofError
from jobsworth.policy_composition import CompositionContext, Guardrails
from jobsworth.policy_explanation import PolicyInputs, describe_policy
from jobsworth.policy_files import read_policy_file
from jobsworth.policy_scopes import ScopeContext
from jobsworth.toml_adapter import decode_document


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


def _pinned_snapshot(authority: policy.Authority, cache: str) -> AuthoritySnapshot:
    """Require the exact verified proof without attempting remote access.

    Returns
    -------
    AuthoritySnapshot
        The whole pinned transaction, including all groups and limits.

    Raises
    ------
    InvalidRequestError
        If a required pin selector is absent.
    OSError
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
    proof = ProofCache(pathlib.Path(cache)).load(repository, commit, index)
    if proof is None:
        raise OSError
    return acquire_snapshot(proof, commit, index)


def _check_mode(mode: str, cache: str | None) -> None:
    """Reject live and inconsistent modes before opening the local ledger.

    Raises
    ------
    OSError
        For live authority, which requires an online source.
    InvalidRequestError
        For incoherent mode arguments, for example an empty cache path.
    """
    match mode, cache:
        case "live", _:
            raise OSError
        case "local-only", None:
            return
        case "pinned", str() if cache:
            return
        case _:
            raise InvalidRequestError


def _inputs(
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
    local = _ledger(read_policy_file(config.parent, configuration.local_exceptions))
    if cache is None:
        return PolicyInputs(
            local,
            (),
            None,
            CompositionContext(target, (), Guardrails(allow_local_exceptions=True)),
        )
    snapshot = _pinned_snapshot(authority, cache)
    central = tuple(
        _ledger(document.content.decode()) for document in snapshot.documents[1:]
    )
    context = CompositionContext(target, snapshot.groups, snapshot_guardrails(snapshot))
    return PolicyInputs(local, central, snapshot.commit, context)


def _configured_policy(
    config: pathlib.Path, root: str, profile: str, cache: str | None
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
    configuration = decode_document(read_policy_file(config.parent, config.name))
    if not isinstance(configuration, policy.Configuration):
        raise InvalidRequestError
    pairs = [(target.path, target.profile) for target in configuration.targets]
    if pairs.count((root, profile)) != 1:
        raise InvalidRequestError
    repository = configuration.repository
    return _inputs(
        config,
        ScopeContext(repository, root, profile, repository),
        configuration,
        cache,
    )


def _instant(at: str) -> dt.datetime:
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
    return dt.datetime.fromisoformat(at)


def policy_explain(*, request: Request) -> None:
    """Explain configured policy as private JSON without accepting occurrences.

    Use --config FILE --root . --profile cargo-locked-v1 --at 2026-01-01T00:00:00Z.
    Pinned mode requires --cache DIRECTORY containing verified evidence.
    Live mode is unavailable offline. Protect output like the original ledger.
    """
    try:
        instant = _instant(request.at)
        inputs = _configured_policy(
            pathlib.Path(request.config), request.root, request.profile, request.cache
        )
        result = describe_policy(inputs, instant)
    except OSError, AuthorityError, ProofError:
        print("incomplete_evidence", file=sys.stderr)
        sys.exit(2)
    except ValueError:
        print("invalid_request", file=sys.stderr)
        sys.exit(3)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
