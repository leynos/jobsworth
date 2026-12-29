"""Read only configured policy and verified local proof for private explanation."""

import contextlib
import dataclasses
import datetime as dt
import json
import os
import pathlib
import re
import stat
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
from jobsworth.policy_scopes import ScopeContext
from jobsworth.toml_adapter import decode_document

_LIMIT = 1024 * 1024
_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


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


def _read(parent: pathlib.Path, relative: str) -> str:
    """Open a bounded regular file relative to an operator-controlled parent.

    Returns
    -------
    str
        Exact decoded document, for example the configured local ledger.

    Raises
    ------
    OSError
        If any component is unsafe or the document is too large.
    """
    path = pathlib.Path(relative)
    if not path.name:
        raise OSError
    if path.is_absolute() or ".." in path.parts:
        raise OSError
    with contextlib.ExitStack() as stack:
        directory = os.open(parent, _FLAGS | os.O_DIRECTORY)
        stack.callback(os.close, directory)
        for part in path.parts[:-1]:
            directory = os.open(part, _FLAGS | os.O_DIRECTORY, dir_fd=directory)
            stack.callback(os.close, directory)
        descriptor = os.open(path.name, _FLAGS, dir_fd=directory)
        stack.callback(os.close, descriptor)
        return _bounded_document(descriptor)


def _bounded_document(descriptor: int) -> str:
    """Read from an already pinned descriptor without taking ownership.

    Returns
    -------
    str
        Exact UTF-8 text, for example a configuration.

    Raises
    ------
    OSError
        For special files or policy exceeding the size limit.
    """
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        raise OSError
    with os.fdopen(descriptor, "rb", closefd=False) as stream:
        data = stream.read(_LIMIT + 1)
    if len(data) > _LIMIT:
        raise OSError
    return data.decode()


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
    repository, commit, index = authority.repository, authority.ref, authority.path
    if not repository or not commit:
        raise InvalidRequestError
    if not index:
        raise InvalidRequestError
    proof = ProofCache(pathlib.Path(cache)).load(repository, commit, index)
    if proof is None:
        raise OSError
    return acquire_snapshot(proof, commit, index)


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

    Raises
    ------
    OSError
        For live authority or unavailable proof.
    InvalidRequestError
        For incoherent mode arguments.
    """
    authority = configuration.authority
    if authority.mode == "live":
        raise OSError
    if (authority.mode == "pinned") != (cache is not None) or cache == "":
        raise InvalidRequestError
    local = _ledger(_read(config.parent, configuration.local_exceptions))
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
    configuration = decode_document(_read(config.parent, config.name))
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
