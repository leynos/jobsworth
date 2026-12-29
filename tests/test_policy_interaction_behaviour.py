"""Describe observable policy-stage freshness and expiry with real Git fixtures.

The BDD scenarios use the same public adapters and typed policy stages as the
integration suite, preserving original snapshot bytes throughout evaluation.
"""

import dataclasses
from pathlib import Path

import pytest_bdd as bdd
import test_policy_interaction_support as support
from pytest_bdd import given as given_step

import jobsworth.authority_modes as modes
from jobsworth import git_authority
from tests.test_policy_access_support import traced_acquisition


@dataclasses.dataclass(slots=True)
class Interaction:
    """Retain source and selected evidence between behavioural steps."""

    fixture: support.PolicyFixture
    selected: modes.AuthoritySelection
    failed: bool = False


@bdd.scenario(
    "features/policy_interactions.feature", "Warm cache cannot hide a live outage"
)
def test_live_outage() -> None:
    """A live outage remains visible after a successful cached acquisition."""


@bdd.scenario(
    "features/policy_interactions.feature",
    "A pin makes historical revocation risk explicit",
)
def test_pinned_history() -> None:
    """Historical authority records that live revocation remains unobserved."""


@bdd.scenario(
    "features/policy_interactions.feature", "Expiry remains exact with cached policy"
)
def test_cached_expiry() -> None:
    """Cache freshness never extends a grant lifetime."""


@given_step(
    "a valid authority snapshot cached from a disposable repository",
    target_fixture="interaction",
)
def interaction(tmp_path: Path) -> Interaction:
    """Create and acquire actual authority policy before every scenario.

    Returns
    -------
    Interaction
        Complete authority selection and independent verified cache.
    """
    fixture = support.authority_fixture(tmp_path)
    fixture.commit(first=True)
    selected = support.acquire(fixture, "live", "main")
    assert selected.status == "complete", "Given authority must be complete"
    assert selected.snapshot is not None, "Given authority must retain evidence"
    return Interaction(fixture, selected)


@bdd.when("that authoritative repository is unavailable in live mode")
def live_outage(interaction: Interaction, tmp_path: Path) -> None:
    """Exercise the authority-ref failure after warming cache."""
    interaction.selected = traced_acquisition(
        modes.AuthorityRequest("live", support.IDENTITY, "main", support.INDEX),
        git_authority.LocalGitAuthority(tmp_path / "absent"),
        interaction.fixture.cache,
    )
    interaction.failed = interaction.selected.status == "incomplete"


@bdd.then("policy selection fails without a local-only fallback")
def outage_visible(interaction: Interaction) -> None:
    """Confirm failure while prior evidence remains distinctly live."""
    assert interaction.failed, "Live lookup must fail despite warm cache"
    assert interaction.selected.mode == "live", "No local-only fallback is allowed"
    assert interaction.selected.snapshot is None, "An outage cannot retain grants"
    assert interaction.selected.diagnostic == "git-object-unavailable", (
        "Retain the cause"
    )


@bdd.when("a grant is removed and selection uses the original explicit commit")
def select_historical_pin(interaction: Interaction) -> None:
    """Retain the original immutable commit while publishing its successor."""
    snapshot = interaction.selected.snapshot
    assert snapshot is not None, "Initial authority must exist"
    interaction.fixture.commit(first=False)
    interaction.selected = support.acquire(
        interaction.fixture, "pinned", snapshot.commit
    )


@bdd.then("the original grant and unchecked revocation remain visible")
def historical_risk_visible(interaction: Interaction) -> None:
    """Pinned historical bytes retain the removed grant and an explicit warning."""
    assert interaction.selected.revocation_unchecked, (
        "Pin must disclose unobserved revocation"
    )
    facts = support.decisions(interaction.selected, (), support.EXPIRY)
    assert set(facts) == {"central:FIRST", "central:SECOND"}, (
        "Original grants must stay visible"
    )


@bdd.when("evaluation reaches its exact expiry instant")
def evaluate_exact_expiry(interaction: Interaction) -> None:
    """Use a fixed explicit instant while retaining the selected policy."""
    facts = support.decisions(interaction.selected, (), support.EXPIRY)
    assert set(facts) == {"central:FIRST", "central:SECOND"}, (
        "Expiry witness must contain both grants"
    )
    interaction.failed = all(
        reasons == ((), ("expired",)) for reasons in facts.values()
    )


@bdd.then("temporal eligibility fails independently of authority selection")
def expiry_visible(interaction: Interaction) -> None:
    """Keep the unchanged snapshot complete while every grant expires."""
    assert interaction.failed, "Exact expiry must reject all selected grants"
    assert interaction.selected.snapshot is not None, (
        "Expiry must not erase authority evidence"
    )
