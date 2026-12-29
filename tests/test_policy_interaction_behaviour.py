"""Describe observable policy-stage freshness and expiry with real Git fixtures.

The BDD scenarios use the same public adapters and typed policy stages as the
integration suite, preserving original snapshot bytes throughout evaluation.
"""

import dataclasses
from pathlib import Path

import pytest
from pytest_bdd import given as given_step
from pytest_bdd import scenario, then, when
from test_policy_interaction_support import (
    EXPIRY,
    IDENTITY,
    INDEX,
    PolicyFixture,
    authority_fixture,
    decisions,
    select,
)

from jobsworth.authority import AuthorityError
from jobsworth.authority_modes import (
    AuthorityRequest,
    AuthoritySelection,
    select_authority,
)
from jobsworth.git_authority import LocalGitAuthority


@dataclasses.dataclass(slots=True)
class Interaction:
    """Retain source and selected evidence between behavioural steps."""

    fixture: PolicyFixture
    selected: AuthoritySelection
    failed: bool = False


@scenario(
    "features/policy_interactions.feature", "Warm cache cannot hide a live outage"
)
def test_live_outage() -> None:
    """A live outage remains visible after a successful cached acquisition."""


@scenario(
    "features/policy_interactions.feature",
    "A pin makes historical revocation risk explicit",
)
def test_pinned_history() -> None:
    """Historical authority records that live revocation remains unobserved."""


@scenario(
    "features/policy_interactions.feature", "Expiry remains exact with cached policy"
)
def test_cached_expiry() -> None:
    """Cache freshness never extends a grant lifetime."""


@given_step(
    "a valid authority snapshot cached from a disposable repository",
    target_fixture="interaction",
)
def interaction(tmp_path: Path) -> Interaction:
    """Create and select actual authority policy before every scenario.

    Returns
    -------
    Interaction
        Complete authority selection and independent verified cache.
    """
    fixture = authority_fixture(tmp_path)
    fixture.commit(first=True)
    return Interaction(fixture, select(fixture, "live", "main"))


@when("that authoritative repository is unavailable in live mode")
def live_outage(interaction: Interaction, tmp_path: Path) -> None:
    """Exercise the authority-ref failure after warming cache."""
    with pytest.raises(AuthorityError):
        select_authority(
            AuthorityRequest("live", IDENTITY, "main", INDEX),
            LocalGitAuthority(tmp_path / "absent"),
            interaction.fixture.cache,
        )
    interaction.failed = True


@then("policy selection fails without a local-only fallback")
def outage_visible(interaction: Interaction) -> None:
    """Confirm failure while prior evidence remains distinctly live."""
    assert interaction.failed, "Live lookup must fail despite warm cache"
    assert interaction.selected.mode == "live", "No local-only fallback is allowed"


@when("a grant is removed and selection uses the original explicit commit")
def select_historical_pin(interaction: Interaction) -> None:
    """Retain the original immutable commit while publishing its successor."""
    snapshot = interaction.selected.snapshot
    assert snapshot is not None, "Initial authority must exist"
    interaction.fixture.commit(first=False)
    interaction.selected = select(interaction.fixture, "pinned", snapshot.commit)


@then("the original grant and unchecked revocation remain visible")
def historical_risk_visible(interaction: Interaction) -> None:
    """Pinned historical bytes retain the removed grant and an explicit warning."""
    assert interaction.selected.revocation_unchecked, (
        "Pin must disclose unobserved revocation"
    )
    facts = decisions(interaction.selected, (), EXPIRY)
    assert set(facts) == {"central:FIRST", "central:SECOND"}, (
        "Original grants must stay visible"
    )


@when("evaluation reaches its exact expiry instant")
def evaluate_exact_expiry(interaction: Interaction) -> None:
    """Use a fixed explicit instant while retaining the selected policy."""
    facts = decisions(interaction.selected, (), EXPIRY)
    assert set(facts) == {"central:FIRST", "central:SECOND"}, (
        "Expiry witness must contain both grants"
    )
    interaction.failed = all(
        reasons == ((), ("expired",)) for reasons in facts.values()
    )


@then("temporal eligibility fails independently of authority selection")
def expiry_visible(interaction: Interaction) -> None:
    """Keep the unchanged snapshot complete while every grant expires."""
    assert interaction.failed, "Exact expiry must reject all selected grants"
    assert interaction.selected.snapshot is not None, (
        "Expiry must not erase authority evidence"
    )
