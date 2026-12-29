"""Synthetic package policy inputs shared across behavioural and unit tests."""

import dataclasses
import datetime as dt

from jobsworth import package_evaluation as evaluation
from jobsworth import policy
from jobsworth.policy_composition import Guardrails
from tests import composition_support as fixtures

NOW = dt.datetime(2026, 12, 1, tzinfo=dt.UTC)
REPOSITORY = "github.com/example/project"
FACTS = evaluation.PackageOccurrence(
    REPOSITORY,
    ".",
    "cargo-locked-v1",
    "TEST-1",
    "cargo",
    "widget",
    "1.0.0",
    "registry+https://example.invalid",
    "sha256:" + "a" * 64,
    "/records/0",
)
GRANT = dataclasses.replace(
    fixtures.GRANT,
    state="active",
    category="vulnerability",
    created_at="2026-11-28T00:00:00Z",
    reviewed_at="2026-11-29T00:00:00Z",
    expires_at="2026-12-02T00:00:00Z",
    scope=policy.Scope("repository", (".",), ("cargo-locked-v1",), (REPOSITORY,)),
    match=policy.Match(
        "package",
        "TEST-1",
        "cargo",
        "widget",
        "registry+https://example.invalid",
        ("1.0.0", "2.0.0"),
    ),
)
CENTRAL = fixtures.make_ledger((GRANT,))
POLICY = evaluation.PackagePolicy(
    (CENTRAL,), (), REPOSITORY, (), Guardrails(allow_local_exceptions=True)
)
