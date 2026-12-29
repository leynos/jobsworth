"""Behavioural scenarios connect scope matching to policy caller outcomes."""

import pytest_bdd as bdd

from jobsworth.policy import Scope
from jobsworth.policy_scopes import ScopeContext, ScopeResult, match_scope
from tests.scope_support import admitted_scope


@bdd.scenario("features/policy_scope.feature", "An unrelated repository is excluded")
def test_unrelated_repository() -> None:
    """An exact selector excludes a different canonical repository."""


@bdd.given("a repository scoped grant", target_fixture="scoped_grant")
def scoped_grant() -> Scope:
    """Supply the scenario's exact scope witness.

    Returns
    -------
    Scope
        The actual typed scope decoded from admitted ledger bytes.
    """
    return admitted_scope(
        kind="repository",
        repositories=("github.com/a/b",),
        target_paths=(),
        profiles=(),
    )


@bdd.when("an unrelated repository is evaluated", target_fixture="scope_result")
def unrelated_result(scoped_grant: Scope) -> ScopeResult:
    """Evaluate another repository using fully known target facts.

    Returns
    -------
    ScopeResult
        The scope evaluation of the unrelated repository.
    """
    return match_scope(scoped_grant, ScopeContext("github.com/a/c", ".", "cargo"))


@bdd.then("its scope does not match")
def excluded_scope(scope_result: ScopeResult) -> None:
    """Verify exact exclusion and its stable reason."""
    assert scope_result.status == "unmatched", "Unrelated repository matched"
    assert scope_result.reasons == ("repository:unmatched",), "Wrong reason"
