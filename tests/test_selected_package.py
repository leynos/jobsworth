"""Bind one occurrence to a complete authority selection, or retain its failure."""

import dataclasses
import datetime as dt
import pathlib

import hypothesis
import pytest
import test_package_evaluation as cases
import test_policy_interaction_support as support
from hypothesis import example
from hypothesis import strategies as st
from pytest_bdd import given, scenarios, then, when
from test_selected_policy import pending_selection, revision_selections

from jobsworth import package_evaluation as evaluation
from jobsworth.authority_modes import (
    AuthoritySelection,
)
from jobsworth.policy import Scope
from jobsworth.policy_composition import CompositionError
from tests.composition_support import make_ledger

scenarios("features/selected_package.feature")

_LOCAL_ONLY = AuthoritySelection("local-only", None)
_LOCAL_SCOPE = Scope("local", (".",), ("cargo-locked-v1",))
_LOCAL = make_ledger(
    (dataclasses.replace(cases.GRANT, scope=_LOCAL_SCOPE),),
    namespace="local",
    is_local=True,
)
_AUTHORITY = """[[exceptions]]
id = "FIRST"
state = "active"
category = "vulnerability"
owner = "team:fixture"
reviewed_by = "team:fixture"
issue = "https://example.invalid/fixture"
rationale = "Synthetic integration witness"
removal_criteria = "Fixture deletion or exact expiry"
created_at = "2026-11-28T00:00:00Z"
reviewed_at = "2026-11-29T00:00:00Z"
expires_at = "2026-12-02T00:00:00Z"
[exceptions.scope]
kind = "global"
target_paths = ["."]
profiles = ["cargo-locked-v1"]
[exceptions.match]
identifier = "TEST-1"
[exceptions.match.subject]
type = "package"
ecosystem = "cargo"
name = "widget"
source = "registry+https://example.invalid"
versions = ["1.0.0"]

"""


@given("a Git revision with two overlapping package grants", target_fixture="selected")
def overlapping(tmp_path: pathlib.Path) -> AuthoritySelection:
    """Acquire a real revision containing two independently named grants.

    Returns
    -------
    AuthoritySelection
        A live selection whose original documents remain available.
    """
    fixture = support.authority_fixture(tmp_path)
    ledger = support.HEADER + _AUTHORITY + _AUTHORITY.replace('"FIRST"', '"SECOND"')
    (fixture.repository / "grants.toml").write_text(ledger, encoding="utf-8")
    return support.acquire_committed(fixture, fixture.publish())


@when("the repository withdraws only the first grant", target_fixture="result")
def withdraw(selected: AuthoritySelection) -> evaluation.SelectedPackageDecision:
    """Compose the local withdrawal against the selected revision.

    Returns
    -------
    SelectedPackageDecision
        The withdrawal and the surviving grant in a single trace.
    """
    local = make_ledger(
        (), namespace="local", is_local=True, withdrawals=("central:FIRST",)
    )
    return evaluation.evaluate_selected_package(
        cases.FACTS,
        selected,
        evaluation.LocalPolicy((local,), cases.REPOSITORY),
        cases.NOW,
    )


@then("the other grant still authorizes the occurrence")
def check_overlap(result: evaluation.SelectedPackageDecision) -> None:
    """Inspect both grant identities and independent outcomes."""
    decision = result.decision
    assert decision is not None, "Successful selection requires a decision"
    assert decision.is_accepted, "Independent overlap must survive"
    assert [
        (item.entry.qualified_id, item.reasons) for item in decision.assessments
    ] == [("central:FIRST", ("withdrawn",)), ("central:SECOND", ())], (
        "Withdraw only the named grant"
    )


def test_invalid_or_pending_selection_preserves_evidence(
    tmp_path: pathlib.Path,
) -> None:
    """A local match cannot rescue an incomplete live policy."""
    pending = pending_selection(tmp_path)
    failure = AuthoritySelection("live", None, diagnostic="git-object-unavailable")
    instant = cases.NOW.astimezone(dt.timezone(dt.timedelta(hours=3)))
    for selection, diagnostic in (
        (failure, "git-object-unavailable"),
        (pending, "publication-pending"),
    ):
        result = evaluation.evaluate_selected_package(
            cases.FACTS,
            selection,
            evaluation.LocalPolicy((_LOCAL,), cases.REPOSITORY),
            instant,
        )
        assert result.occurrence is cases.FACTS, "Retain the original evidence"
        assert result.evaluated_at == cases.NOW, "Keep the evaluation instant"
        assert result.evaluated_at.tzinfo is dt.UTC, (
            "Normalize the failed attempt to UTC"
        )
        assert result.policy.selection is selection, "Report exact provenance"
        assert result.policy.diagnostic == diagnostic, "Keep selection diagnostics"
        assert result.decision is None, "No local fallback"


def test_empty_selection_still_evaluates() -> None:
    """A complete empty ledger produces a real unaccepted decision."""
    result = evaluation.evaluate_selected_package(
        cases.FACTS,
        _LOCAL_ONLY,
        evaluation.LocalPolicy((), cases.REPOSITORY),
        cases.NOW,
    )
    decision = result.decision
    assert decision is not None, "Successful selection requires a decision"
    assert decision.is_complete, "Complete empty policy"
    assert not decision.assessments, "No grants"
    assert not decision.is_accepted, "No vacuous authorization"


@hypothesis.given(
    path=st.sampled_from((".", "nested", "apps/web")),
    delta=st.integers(-1000000, 1000000),
)
@example(path=".", delta=0)
@example(path=".", delta=-1)
@example(path="nested", delta=-1)
def test_independent_target_and_expiry(path: str, delta: int) -> None:
    """A grant matches only this exact root and strictly before expiry."""
    occurrence = dataclasses.replace(cases.FACTS, target_path=path)
    instant = dt.datetime.fromisoformat(cases.GRANT.expires_at) + dt.timedelta(
        microseconds=delta
    )
    result = evaluation.evaluate_selected_package(
        occurrence,
        _LOCAL_ONLY,
        evaluation.LocalPolicy((_LOCAL,), cases.REPOSITORY),
        instant,
    )
    decision = result.decision
    assert decision is not None, "Successful selection requires a decision"
    assert decision.is_complete, "Known target and time"
    assert decision.occurrence is occurrence, "Do not replace evidence"
    assert decision.evaluated_at == result.evaluated_at == instant, (
        "Use a single instant"
    )
    assert decision.is_accepted == (path == "." and delta < 0), "Exact root and expiry"


def test_moved_authority_changes_permission_only_for_live(
    tmp_path: pathlib.Path,
) -> None:
    """Changing the local control must leave historical policy replay intact."""
    original, current, pin = revision_selections(tmp_path)
    for selected, allowed in ((original, True), (current, False), (pin, True)):
        result = evaluation.evaluate_selected_package(
            cases.FACTS,
            selected,
            evaluation.LocalPolicy((_LOCAL,), cases.REPOSITORY),
            cases.NOW,
        )
        assert result.policy.selection is selected, "Preserve exact mode and commit"
        decision = result.decision
        assert decision is not None, "A complete selection produces a decision"
        assert decision.is_accepted is allowed, "Apply only the selected controls"
        local = decision.assessments[-1]
        assert local.entry.qualified_id == "local:FIX", "Keep independent local grant"
        assert local.reasons == (() if allowed else ("local_disabled",)), (
            "Exact permission"
        )


def test_invalid_pointer_records_incomplete_evidence() -> None:
    """A selected policy cannot repair missing occurrence evidence."""
    occurrence = dataclasses.replace(cases.FACTS, pointer="/bad~2")
    result = evaluation.evaluate_selected_package(
        occurrence,
        _LOCAL_ONLY,
        evaluation.LocalPolicy((_LOCAL,), cases.REPOSITORY),
        cases.NOW,
    )
    decision = result.decision
    assert decision is not None, "Successful selection requires a decision"
    assert not decision.is_accepted, "Bad pointer blocks acceptance"
    assert decision.evidence_gaps == ("invalid_pointer",), "Keep occurrence gap"
    assert result.policy.diagnostic is None, "No authority failure"


def test_wrong_local_repository() -> None:
    """The trusted local repository is independent of the proposed occurrence."""
    result = evaluation.evaluate_selected_package(
        cases.FACTS,
        _LOCAL_ONLY,
        evaluation.LocalPolicy((_LOCAL,), "github.com/example/other"),
        cases.NOW,
    )
    decision = result.decision
    assert decision is not None, "Successful selection requires a decision"
    assert not decision.is_accepted, "Do not borrow repository"
    assert decision.assessments[0].reasons == ("scope_unmatched",), "Known mismatch"


def test_duplicate_ledger_is_not_missing_selection() -> None:
    """Invalid composition must retain its own error classification."""
    with pytest.raises(CompositionError):
        evaluation.evaluate_selected_package(
            cases.FACTS,
            _LOCAL_ONLY,
            evaluation.LocalPolicy((_LOCAL, _LOCAL), cases.REPOSITORY),
            cases.NOW,
        )


def test_failed_selection_still_requires_aware_time() -> None:
    """Validate the evaluation instant before returning incomplete selection."""
    failed = AuthoritySelection("live", None, diagnostic="git-object-unavailable")
    instant = cases.NOW.replace(tzinfo=None)
    with pytest.raises(ValueError, match="aware instant"):
        evaluation.evaluate_selected_package(
            cases.FACTS, failed, evaluation.LocalPolicy((), cases.REPOSITORY), instant
        )


def test_reuse_selection_across_targets(tmp_path: pathlib.Path) -> None:
    """One acquisition must not carry a root grant into a nested target."""
    selection = overlapping(tmp_path)
    local = evaluation.LocalPolicy((), cases.REPOSITORY)
    for path in (".", "nested", "."):
        occurrence = dataclasses.replace(cases.FACTS, target_path=path)
        result = evaluation.evaluate_selected_package(
            occurrence, selection, local, cases.NOW
        )
        decision = result.decision
        assert decision is not None, "A complete selection produces a decision"
        assert decision.is_accepted == (path == "."), "Recompute scope each time"
