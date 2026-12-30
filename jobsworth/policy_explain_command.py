"""Expose offline policy through Cyclopts.

Bind time and readers for the loader, then send the domain decision to the
private JSON renderer. The outer CLI owns unexpected failures.
"""

import dataclasses
import datetime as dt
import json
import os
import pathlib
import re
import sys
import typing as typ

import cyclopts

from jobsworth.authority_types import AuthorityError
from jobsworth.policy_cache import ProofError
from jobsworth.policy_composition import CompositionError
from jobsworth.policy_diagnostics import InvalidDocumentError
from jobsworth.policy_explanation import describe_policy
from jobsworth.policy_files import read_policy_file
from jobsworth.policy_loader import EvidenceReadError, InvalidRequestError, PolicyReader
from jobsworth.policy_review_json import render_review

if typ.TYPE_CHECKING:
    from jobsworth.cache_files import ProofCache


def open_proof_cache(path: pathlib.Path) -> ProofCache:
    """Load the platform-specific cache only for pinned requests.

    Returns
    -------
    ProofCache
        Reader for the supplied private directory.

    Raises
    ------
    OSError
        When ownership cannot be checked, for example without getuid.
    """
    if not hasattr(os, "getuid"):
        raise OSError
    from jobsworth.cache_files import ProofCache

    return ProofCache(path)


@cyclopts.Parameter(name="*")
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Request:
    """Request one review, for example of the configured root Cargo profile."""

    config: str
    root: str
    profile: str
    at: str
    cache: str | None = None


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
        reader = PolicyReader(read_policy_file, open_proof_cache)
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
