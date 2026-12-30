"""Check inventory and keyed evidence together without scanning a project."""

import dataclasses as dc
from pathlib import Path

import hypothesis
import pytest
import test_selected_policy as selections
from hypothesis import strategies as st
from pytest_bdd import given, scenario, then, when

from jobsworth import discovery, discovery_files, policy
from jobsworth.authority_modes import AuthoritySelection
from jobsworth.inventory_outcomes import Evidence, coverage_key, evaluate_inventory
from jobsworth.outcomes import Coverage, Diagnostic, Exit, Observation
from jobsworth.package_evaluation import LocalPolicy, PackageOccurrence
from jobsworth.package_publication import SelectedPackagePolicy
from tests import package_examples as cases
from tests.composition_support import make_ledger

_PAIR = ("Cargo.toml", "Cargo.lock")
_CAP = "dependency-vulnerabilities"
_TARGET = policy.Target("root", ".", _PAIR, "cargo-locked-v1", (_CAP,))
_CONFIG = policy.Configuration(
    cases.REPOSITORY, "local.toml", policy.Authority("local-only"), (_TARGET,)
)
_LOCAL = LocalPolicy((), cases.REPOSITORY)
_SELECTION = AuthoritySelection("local-only", None)
_POLICY = SelectedPackagePolicy(_SELECTION, _LOCAL)
_KEY = coverage_key(cases.REPOSITORY, _TARGET, _CAP)
_SEEN = Observation(_KEY, Coverage.COMPLETE)
_CLEAN = Evidence(_PAIR, (), (_SEEN,), ())
_ONE = dc.replace(_CLEAN, rows=((_KEY, cases.FACTS),))


def test_inventory_control() -> None:
    """A complete empty observation cannot rescue missing or new inputs."""
    result = evaluate_inventory(_CONFIG, _CLEAN, _POLICY, cases.NOW)
    assert result.packages.outcome.status is Exit.CLEAR, "Positive inventory control"
    for paths in (_PAIR[:1], (*_PAIR, "uv.lock"), (*_PAIR, "Cargo.lock")):
        evidence = dc.replace(_CLEAN, paths=paths)
        changed = evaluate_inventory(_CONFIG, evidence, _POLICY, cases.NOW)
        assert changed.inventory.diagnostics, "Keep private discrepancy details"
        assert changed.packages.outcome.status is Exit.INCOMPLETE, "Inventory veto"


@pytest.mark.parametrize(
    "observations", [(), (_SEEN, _SEEN), (Observation("root", Coverage.COMPLETE),)]
)
def test_wrong_observation(observations: tuple[Observation, ...]) -> None:
    """A display name, missing observation or duplicate cannot satisfy coverage."""
    evidence = dc.replace(_CLEAN, observations=observations)
    result = evaluate_inventory(_CONFIG, evidence, _POLICY, cases.NOW)
    assert result.packages.outcome.status is Exit.INCOMPLETE, "Evidence mismatch"


def test_mode_substitution() -> None:
    """A local result cannot satisfy a live request even without findings."""
    live = policy.Authority("live", "org/policy", "main", "index.toml")
    config = dc.replace(_CONFIG, authority=live)
    _assert_withheld(config, _CLEAN, _POLICY, "authority_mode_mismatch")


@pytest.mark.parametrize("evidence", [_CLEAN, _ONE])
def test_duplicate_ownership(evidence: Evidence) -> None:
    """Two identifiers cannot give the same claim two owners."""
    config = dc.replace(
        _CONFIG, targets=(_TARGET, dc.replace(_TARGET, identifier="second"))
    )
    result = evaluate_inventory(config, evidence, _active_policy(), cases.NOW)
    assert result.packages.outcome.status is Exit.INCOMPLETE, "No duplicate pass"
    assert result.packages.batch.required == (_KEY, _KEY), "Keep multiplicity"
    assert not result.packages.decisions, "An ambiguous claim cannot authorize"
    if evidence.rows:
        expected = Diagnostic(Exit.INCOMPLETE, "unbound_occurrence", _KEY)
        assert expected in result.packages.outcome.diagnostics, "Withhold the row"


def test_claim_identity() -> None:
    """Bind all canonical coordinates, independently of display and input order."""
    renamed = dc.replace(_TARGET, identifier="other", inputs=_PAIR[::-1])
    assert coverage_key(cases.REPOSITORY, renamed, _CAP) == _KEY, (
        "Names do not authorize"
    )
    keys = {
        _KEY,
        coverage_key("github.com/other/project", _TARGET, _CAP),
        coverage_key(cases.REPOSITORY, dc.replace(_TARGET, path="sub"), _CAP),
        coverage_key(
            cases.REPOSITORY, dc.replace(_TARGET, profile="uv-locked-v1"), _CAP
        ),
        coverage_key(cases.REPOSITORY, dc.replace(_TARGET, inputs=_PAIR[:1]), _CAP),
        coverage_key(cases.REPOSITORY, _TARGET, "other"),
    }
    assert len(keys) == 6, "Each identity change must move the key"


@pytest.mark.parametrize(
    "facts",
    [
        dc.replace(cases.FACTS, repository="github.com/other/project"),
        dc.replace(cases.FACTS, target_path="nested"),
        dc.replace(cases.FACTS, profile="go-mod-v1"),
        dc.replace(cases.FACTS, ecosystem="go"),
    ],
)
def test_unbound_row(facts: PackageOccurrence) -> None:
    """Never borrow the coverage key of another package target."""
    evidence = dc.replace(_CLEAN, rows=((_KEY, facts),))
    result = evaluate_inventory(_CONFIG, evidence, _POLICY, cases.NOW)
    assert result.evidence is evidence, "Retain private evidence"
    assert result.packages.outcome.status is Exit.INCOMPLETE, "Require exact scope"
    assert not result.packages.decisions, "Do not grant on mismatched evidence"


@pytest.mark.parametrize("has_row", [False, True])
@pytest.mark.parametrize(
    ("profile", "capabilities"),
    [
        (_TARGET.profile, ()),
        (_TARGET.profile, ("workflow-configuration",)),
        ("yarn-locked-v1", (_CAP,)),
    ],
)
def test_unsupported_capability(
    profile: str, capabilities: tuple[str, ...], *, has_row: bool
) -> None:
    """Isolate capability gaps on empty reports and withhold unrelated rows."""
    target = dc.replace(_TARGET, profile=profile, required_capabilities=capabilities)
    config = dc.replace(_CONFIG, targets=(target,))
    key = coverage_key(
        cases.REPOSITORY,
        target,
        capabilities[0] if capabilities else "workflow-configuration",
    )
    observations = (
        (Observation(key, Coverage.COMPLETE),) if capabilities or has_row else ()
    )
    rows = ((key, cases.FACTS),) if has_row else ()
    evidence = dc.replace(_CLEAN, observations=observations, rows=rows)
    result = evaluate_inventory(config, evidence, _POLICY, cases.NOW)
    expected = (
        Diagnostic(Exit.INCOMPLETE, "unsupported_capability", key)
        if capabilities
        else Diagnostic(Exit.INCOMPLETE, "missing_capability")
    )
    assert expected in result.packages.outcome.diagnostics, "Preserve capability cause"
    assert result.packages.outcome.status is Exit.INCOMPLETE, "Unsupported coverage"
    assert not result.packages.decisions, "Wrong capability must withhold evaluation"


def test_binding_failures() -> None:
    """Reject the wrong pin and local repository even when the report is empty."""
    authority = policy.Authority("pinned", "org/policy", "a" * 40, "index.toml")
    config = dc.replace(_CONFIG, authority=authority)
    selection = AuthoritySelection(
        "pinned", None, commit="b" * 40, diagnostic="unavailable"
    )
    supplied = SelectedPackagePolicy(
        selection, LocalPolicy((), "github.com/other/project")
    )
    result = evaluate_inventory(config, _CLEAN, supplied, cases.NOW)
    reasons = {item.reason for item in result.packages.outcome.diagnostics}
    assert reasons == {
        "local_repository_mismatch",
        "authority_pin_mismatch",
        "unavailable",
    }, "Preserve each independent failure"


def test_private_gaps() -> None:
    """Preserve traversal errors without copying raw paths into the summary."""
    traversal = (discovery.Gap("unreadable", "private-canary"),)
    evidence = dc.replace(_CLEAN, paths=("../private-canary",), traversal=traversal)
    result = evaluate_inventory(_CONFIG, evidence, _POLICY, cases.NOW)
    assert traversal[0] in result.inventory.diagnostics, "Retain private gaps"
    assert "private-canary" not in repr(result.packages.outcome), "Keep paths private"
    assert len(result.packages.outcome.diagnostics) == len(
        result.inventory.diagnostics
    ), "Count all inventory gaps"


@hypothesis.given(st.permutations((0, 1, 2)))
def test_mixed_rows(order: list[int]) -> None:
    """Withheld rows retain their gaps and cannot hide real rejections."""
    rows = (
        cases.FACTS,
        dc.replace(cases.FACTS, repository=None, source=None),
        dc.replace(cases.FACTS, pointer="/3"),
    )
    evidence = dc.replace(
        _CLEAN,
        rows=tuple((_KEY, rows[index]) for index in order),
        diagnostics=(Diagnostic(Exit.INTERRUPTED, "stop"),),
    )
    result = evaluate_inventory(_CONFIG, evidence, _POLICY, cases.NOW)
    summary = result.packages.outcome
    assert summary.status is Exit.INTERRUPTED, "Preserve precedence"
    expected = [
        "unaccepted",
        "unaccepted",
        "duplicate_coordinate",
        "missing_repository",
        "missing_source",
        "unbound_occurrence",
        "stop",
    ]
    assert [item.reason for item in summary.diagnostics] == expected, (
        "Keep canonical secondary causes"
    )


def _active_policy(
    profile: str = "cargo-locked-v1", ecosystem: str = "cargo"
) -> SelectedPackagePolicy:
    """Admit an exact local grant for the test repository.

    Returns
    -------
    SelectedPackagePolicy
        One grant restricted to an exact ecosystem and root profile.
    """
    scope = policy.Scope("local", (".",), (profile,))
    match = dc.replace(cases.GRANT.match, ecosystem=ecosystem)
    grant = dc.replace(cases.GRANT, scope=scope, match=match)
    local = make_ledger((grant,), namespace="local", is_local=True)
    return SelectedPackagePolicy(_SELECTION, LocalPolicy((local,), cases.REPOSITORY))


@scenario("features/inventory_outcomes.feature", "An extra lock blocks clean coverage")
def test_new_lock() -> None:
    """Accepted occurrences and a new lock must both remain visible."""


@given("an accepted package with complete coverage", target_fixture="observed_package")
def observed_package(tmp_path: Path) -> Evidence:
    """Check that the positive control actually passes.

    Returns
    -------
    Evidence
        The authorized occurrence and exact inventory.
    """
    for name in _PAIR:
        (tmp_path / name).touch()
    paths, traversal = discovery_files.enumerate_inputs(tmp_path)
    evidence = dc.replace(_ONE, paths=paths, traversal=traversal)
    result = evaluate_inventory(_CONFIG, evidence, _active_policy(), cases.NOW)
    assert result.packages.outcome.status is Exit.CLEAR, "Exact acceptance"
    return evidence


@when("a new lock appears", target_fixture="changed")
def extra_lock(observed_package: Evidence, tmp_path: Path) -> Evidence:
    """Change only the observed paths.

    Returns
    -------
    Evidence
        A second lock outside the accepted inventory.
    """
    (tmp_path / "uv.lock").touch()
    paths, traversal = discovery_files.enumerate_inputs(tmp_path)
    return dc.replace(observed_package, paths=paths, traversal=traversal)


@then("the original grant stands but coverage is incomplete")
def incomplete_inventory(changed: Evidence) -> None:
    """Keep the unclaimed input independent of the grant."""
    result = evaluate_inventory(_CONFIG, changed, _active_policy(), cases.NOW)
    assert result.inventory.diagnostics == (discovery.Gap("unexpected", "uv.lock"),), (
        "Real extra lock"
    )
    public = result.packages.outcome
    assert public.diagnostics == (Diagnostic(Exit.INCOMPLETE, "inventory_gap"),), (
        "Public gap"
    )
    assert "uv.lock" not in repr(public), "Keep unclaimed paths private"
    assert result.packages.decisions[0][1].is_accepted, "Retain the grant"
    assert result.packages.outcome.status is Exit.INCOMPLETE, (
        "Keep inventory independent"
    )


def test_overlapping_results() -> None:
    """An accepted row cannot hide another rejection or an unbound row."""
    rows = (
        (_KEY, cases.FACTS),
        (_KEY, dc.replace(cases.FACTS, version="9.9.9", pointer="/3")),
        ("foreign", cases.FACTS),
    )
    evidence = dc.replace(_CLEAN, rows=rows)
    result = evaluate_inventory(_CONFIG, evidence, _active_policy(), cases.NOW)
    assert [d.is_accepted for _, d in result.packages.decisions] == [True, False], (
        "Do not grant on wrong key"
    )
    assert result.packages.outcome.status is Exit.INCOMPLETE, "Unbound row survives"


def test_mode_with_rows() -> None:
    """A matching local grant is unavailable under required live policy."""
    config = dc.replace(
        _CONFIG, authority=policy.Authority("live", "org/policy", "main", "index.toml")
    )
    _assert_withheld(config, _ONE, _active_policy(), "authority_mode_mismatch")


def test_pending(tmp_path: Path) -> None:
    """Even a clean package report cannot consume an unpublished proof."""
    policy_input = SelectedPackagePolicy(selections.pending_selection(tmp_path), _LOCAL)
    _assert_withheld(_CONFIG, _CLEAN, policy_input, "publication-pending")


@pytest.mark.parametrize(
    ("profile", "inputs", "ecosystem"),
    [
        ("uv-locked-v1", ("pyproject.toml", "uv.lock"), "python"),
        ("uv-locked-v1", ("pyproject.toml", "uv.lock"), "pypi"),
        ("go-mod-v1", ("go.mod",), "go"),
        ("go-mod-v1", ("go.mod", "go.sum"), "go"),
        ("npm-locked-v1", ("package.json", "package-lock.json"), "npm"),
        ("pnpm-locked-v1", ("package.json", "pnpm-lock.yaml"), "pnpm"),
        ("pnpm-locked-v1", ("package.json", "pnpm-lock.yaml"), "npm"),
        ("bun-locked-v1", ("package.json", "bun.lock"), "bun"),
        ("bun-locked-v1", ("package.json", "bun.lock"), "npm"),
    ],
)
def test_profile_binding(profile: str, inputs: tuple[str, ...], ecosystem: str) -> None:
    """Profile admission does not authorize an ecosystem substitution."""
    target = dc.replace(_TARGET, profile=profile, inputs=inputs)
    config = dc.replace(_CONFIG, targets=(target,))
    key = coverage_key(cases.REPOSITORY, target, _CAP)
    facts = dc.replace(cases.FACTS, profile=profile, ecosystem=ecosystem)
    evidence = Evidence(
        inputs, (), (Observation(key, Coverage.COMPLETE),), ((key, facts),)
    )
    supplied = _active_policy(profile, ecosystem)
    result = evaluate_inventory(config, evidence, supplied, cases.NOW)
    assert result.packages.outcome.status is Exit.CLEAR, "Supported ecosystem"
    assert result.packages.decisions[0][1].is_accepted, "Exact identity eligible"
    other = _active_policy(profile, "pypi" if ecosystem == "python" else "cargo")
    rejected = evaluate_inventory(config, evidence, other, cases.NOW)
    assert not rejected.packages.decisions[0][1].is_accepted, "Exact spelling"
    changed = dc.replace(evidence, rows=((key, dc.replace(facts, ecosystem="cargo")),))
    _assert_withheld(config, changed, supplied, "unbound_occurrence")


def _assert_withheld(
    config: policy.Configuration,
    evidence: Evidence,
    supplied: SelectedPackagePolicy,
    reason: str,
) -> None:
    """Keep the original row while withholding both acceptance and rejection."""
    result = evaluate_inventory(config, evidence, supplied, cases.NOW)
    assert result.evidence is evidence, "Retain the original observations"
    assert not result.packages.decisions, "Do not evaluate a withheld occurrence"
    assert result.packages.outcome.status is Exit.INCOMPLETE, "Authority veto"
    reasons = [item.reason for item in result.packages.outcome.diagnostics]
    assert reasons == [reason], "Isolate the requested cause"


def test_wrong_pin_with_rows(tmp_path: Path) -> None:
    """A verified selection from a different revision cannot authorize rows."""
    _, current, pinned = selections.revision_selections(tmp_path)
    assert pinned.commit, "Verified pin"
    assert current.commit != pinned.commit, "Two distinct revisions"
    authority = policy.Authority("pinned", "org/policy", pinned.commit, "index.toml")
    config = dc.replace(_CONFIG, authority=authority)
    supplied = SelectedPackagePolicy(pinned, _active_policy().local)
    result = evaluate_inventory(config, _ONE, supplied, cases.NOW)
    assert result.packages.outcome.status is Exit.CLEAR, "Correct pin permits grant"
    assert result.packages.decisions[0][1].is_accepted, "Matching local grant"
    wrong = dc.replace(config, authority=dc.replace(authority, ref=current.commit))
    _assert_withheld(wrong, _ONE, supplied, "authority_pin_mismatch")


def test_wrong_repository_with_rows() -> None:
    """Only the trusted local ledger binding changes."""
    supplied = _active_policy()
    local = dc.replace(supplied.local, repository="github.com/other/project")
    _assert_withheld(
        _CONFIG, _ONE, dc.replace(supplied, local=local), "local_repository_mismatch"
    )


def test_live_outage_with_rows() -> None:
    """A failed live selection cannot fall back to an exact local grant."""
    authority = policy.Authority("live", "org/policy", "main", "index.toml")
    config = dc.replace(_CONFIG, authority=authority)
    selection = AuthoritySelection("live", None, diagnostic="git-object-unavailable")
    supplied = SelectedPackagePolicy(selection, _active_policy().local)
    _assert_withheld(config, _ONE, supplied, "git-object-unavailable")
