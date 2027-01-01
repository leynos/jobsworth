"""Contract tests for supplied, source-qualified package occurrences."""

import dataclasses
import datetime as dt

import hypothesis
import pytest
from hypothesis import given
from hypothesis import strategies as st

from jobsworth import package_evaluation as evaluation
from jobsworth import policy
from jobsworth.policy_composition import Guardrails
from tests import composition_support as fixtures
from tests.package_examples import CENTRAL, FACTS, GRANT, NOW, POLICY, REPOSITORY


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("source", "another", "source_mismatch"),
        ("version", "1.0", "version_mismatch"),
        ("advisory", "TEST-2", "advisory_mismatch"),
        ("ecosystem", "npm", "ecosystem_mismatch"),
        ("name", "Widget", "name_mismatch"),
        ("repository", "github.com/example/other", "scope_unmatched"),
        ("target_path", "nested", "scope_unmatched"),
        ("profile", "cargo-locked-v2", "scope_unmatched"),
        ("report_digest", "invalid", "invalid_report_digest"),
        ("pointer", "/x~2", "invalid_pointer"),
        ("expiry", "", "expired"),
        ("withdrawal", "", "withdrawn"),
    ],
)
def test_guard_matrix(field: str, value: str, reason: str) -> None:
    """Changing one dimension removes the only eligible grant."""
    assert evaluation.evaluate_package(FACTS, POLICY, NOW).is_accepted, "Exact witness"
    occurrence, policy_input, instant = FACTS, POLICY, NOW
    match field:
        case "expiry":
            instant = dt.datetime.fromisoformat(GRANT.expires_at)
        case "withdrawal":
            withdrawal = fixtures.make_ledger(
                (), namespace="local", is_local=True, withdrawals=("central:FIX",)
            )
            policy_input = dataclasses.replace(POLICY, local=(withdrawal,))
        case _:
            occurrence = dataclasses.replace(FACTS, **{field: value})
    result = evaluation.evaluate_package(occurrence, policy_input, instant)
    assert not result.is_accepted, "Changed witness must not authorize"
    assert reason in result.assessments[0].reasons, "Keep exact rejection reason"


@pytest.mark.parametrize(
    "field", [field.name for field in dataclasses.fields(evaluation.PackageOccurrence)]
)
@pytest.mark.parametrize("missing", [None, " "])
def test_gaps_survive_empty_policy(field: str, missing: str | None) -> None:
    """Missing identity stays incomplete with or without a matching selector."""
    occurrence = dataclasses.replace(FACTS, **{field: missing})
    for policy_input in (POLICY, dataclasses.replace(POLICY, central=())):
        decision = evaluation.evaluate_package(occurrence, policy_input, NOW)
        assert not decision.is_complete, "Missing input must stay visible"
        assert not decision.is_accepted, "A gap cannot be granted"


@given(st.lists(st.sampled_from(("red", "green", "blue")), unique=True))
def test_permutations(names: list[str]) -> None:
    """Every ledger contributes exactly one sorted independent assessment."""
    ledgers = tuple(dataclasses.replace(CENTRAL, namespace=name) for name in names)
    inputs = dataclasses.replace(POLICY, central=ledgers)
    reversed_inputs = dataclasses.replace(inputs, central=ledgers[::-1])
    decision = evaluation.evaluate_package(FACTS, inputs, NOW)
    replay = evaluation.evaluate_package(FACTS, reversed_inputs, NOW)
    assert decision == replay, "Stable replay"
    ids = [item.entry.qualified_id for item in decision.assessments]
    expected = [name + ":FIX" for name in sorted(names)]
    assert ids == expected, "One sorted entry per identity"
    assert all(item.is_match for item in decision.assessments), "Every grant eligible"
    assert decision.is_complete, "No evidence missing, even without policy"
    assert decision.is_accepted == bool(names), "No vacuous match"
    assert decision.occurrence is FACTS, "Original evidence remains intact"
    assert decision.is_complete, "All facts supplied"


@pytest.mark.parametrize("state", ["withdrawn", "draft"])
def test_temporal_and_selector_reasons(state: str) -> None:
    """Inactive state does not obscure a second reason for rejection."""
    ledger = fixtures.make_ledger((dataclasses.replace(GRANT, state=state),))
    result = evaluation.evaluate_package(
        dataclasses.replace(FACTS, source="other"),
        dataclasses.replace(POLICY, central=(ledger,)),
        NOW,
    )
    (inactive,) = result.assessments
    assert inactive.reasons == (state, "source_mismatch"), "Keep both causes"
    assert result.is_complete, "Both causes known"


def test_local_authority() -> None:
    """Unknown local authority cannot borrow the occurrence repository."""
    local = dataclasses.replace(
        GRANT, scope=policy.Scope("local", (".",), ("cargo-locked-v1",))
    )
    inputs = dataclasses.replace(
        POLICY,
        local=(fixtures.make_ledger((local,), namespace="local", is_local=True),),
        local_repository=None,
    )
    decision = evaluation.evaluate_package(FACTS, inputs, NOW)
    assert decision.is_accepted, "Exact central match survives"
    assert decision.evidence_gaps == ("scope_unknown",), "No authority"
    assert decision.assessments[1].reasons == decision.evidence_gaps, "Local gap"
    denied = dataclasses.replace(
        inputs,
        local_repository=REPOSITORY,
        guardrails=Guardrails(allow_local_exceptions=False),
    )
    result = evaluation.evaluate_package(FACTS, denied, NOW)
    central, disabled = result.assessments
    assert central.is_match, "Local guardrail affected central grant"
    assert disabled.reasons == ("local_disabled",), "Local permission denied"
    assert result.is_complete, "Known denial should resolve prior authority gap"
    allowed = dataclasses.replace(
        denied, central=(), guardrails=Guardrails(allow_local_exceptions=True)
    )
    accepted = evaluation.evaluate_package(FACTS, allowed, NOW)
    assert accepted.is_accepted, "Local-only positive control"
    assert accepted.is_complete, "Complete local-only authority"
    (eligible,) = accepted.assessments
    assert eligible.entry.qualified_id == "local:FIX", "Wrong grant"


def test_timestamp_and_alternatives() -> None:
    """A second exact version is accepted before the exclusive expiry instant."""
    instant = dt.datetime.fromisoformat("2026-12-02T00:59:59.999999+01:00")
    occurrence = dataclasses.replace(FACTS, version="2.0.0", pointer="/~0/~1")
    decision = evaluation.evaluate_package(occurrence, POLICY, instant)
    assert decision.is_accepted, "Second exact version before expiry"
    assert decision.evaluated_at.tzinfo is dt.UTC, "Explicit UTC replay instant"
    with pytest.raises(ValueError, match="aware"):
        evaluation.evaluate_package(
            FACTS, dataclasses.replace(POLICY, central=()), NOW.replace(tzinfo=None)
        )


def test_file_subject() -> None:
    """File grants remain visible but cannot authorize package occurrences."""
    grant = dataclasses.replace(
        GRANT,
        category="misconfiguration",
        match=policy.Match(
            "file", "checkov:TEST", path="file", content_digest="sha256:" + "a" * 64
        ),
    )
    decision = evaluation.evaluate_package(
        FACTS,
        dataclasses.replace(POLICY, central=(fixtures.make_ledger((grant,)),)),
        NOW,
    )
    (file_grant,) = decision.assessments
    assert file_grant.reasons == ("subject_mismatch",), "File identity stays separate"
    assert not decision.is_accepted, "Wrong subject"


def test_unknown_local_repository_and_unmatched_target() -> None:
    """An unrelated target cannot hide missing local authority evidence."""
    scope = policy.Scope("local", ("nested",), ("cargo-locked-v1",))
    grant = dataclasses.replace(GRANT, scope=scope)
    local = fixtures.make_ledger((grant,), namespace="local", is_local=True)
    inputs = dataclasses.replace(POLICY, local=(local,), local_repository=None)
    decision = evaluation.evaluate_package(FACTS, inputs, NOW)
    central, rejected = decision.assessments
    assert central.is_match, "Independent central grant matches"
    assert decision.is_accepted, "A complete central grant still authorizes"
    assert rejected.entry.scope.reasons == (
        "repository:unknown",
        "target:unmatched",
    ), "Preserve the independent dimension failures"
    assert rejected.reasons == ("scope_unmatched",), "Known mismatch takes priority"
    assert not decision.is_complete, "A missing repository remains a coverage gap"
    assert decision.evidence_gaps == ("scope_unknown",), "Record the authority gap"


@pytest.mark.parametrize(
    ("groups", "repository_reason", "gaps"),
    [
        ((), "repository:unknown", ("scope_unknown",)),
        ((("products", ("github.com/example/other",)),), "repository:unmatched", ()),
    ],
)
def test_group_scope_with_known_target_mismatch(
    groups: tuple[tuple[str, tuple[str, ...]], ...],
    repository_reason: str,
    gaps: tuple[str, ...],
) -> None:
    """Only absent membership facts leave a gap alongside a known mismatch."""
    scope = policy.Scope("group", ("nested",), groups=("products",))
    group = dataclasses.replace(GRANT, scope=scope)
    ledger = fixtures.make_ledger((group,), namespace="other")
    inputs = dataclasses.replace(POLICY, central=(CENTRAL, ledger), groups=groups)
    decision = evaluation.evaluate_package(FACTS, inputs, NOW)
    assert decision.is_accepted, "Independent central grant remains eligible"
    rejected = decision.assessments[1]
    assert not rejected.is_match, "Wrong target always excludes this grant"
    assert rejected.entry.scope.reasons == (
        repository_reason,
        "target:unmatched",
    ), "Keep the exact scope trace"
    assert decision.evidence_gaps == gaps, "Missing group differs from known exclusion"
    assert decision.is_complete == (not gaps), "Only known evidence is complete"


@given(st.one_of(st.text(), st.text().map("/".__add__)))
@hypothesis.example("/")
@hypothesis.example("/~")
@hypothesis.example("/~01/~10")
def test_pointer_grammar(pointer: str) -> None:
    """Every escape must consume exactly two characters inside one token."""
    valid = pointer.startswith("/") and all(
        suffix.startswith(("0", "1")) for suffix in pointer.split("~")[1:]
    )
    occurrence = dataclasses.replace(FACTS, pointer=pointer)
    result = evaluation.evaluate_package(occurrence, POLICY, NOW)
    assert result.is_accepted == valid, "Only valid report coordinates authorize"
    assert ("invalid_pointer" in result.evidence_gaps) != valid, "Pointer diagnostic"


@given(
    st.one_of(
        st.text(),
        st.text("0123456789abcdef", min_size=63, max_size=65).map("sha256:".__add__),
    )
)
@hypothesis.example("sha256:" + "A" * 64)
def test_digest_grammar(digest: str) -> None:
    """Only the exact lower-case digest spelling is a valid coordinate."""
    algorithm, separator, body = digest.partition(":")
    valid = (
        algorithm == "sha256"
        and separator == ":"
        and len(body) == 64
        and set(body) <= set("0123456789abcdef")
    )
    occurrence = dataclasses.replace(FACTS, report_digest=digest)
    result = evaluation.evaluate_package(occurrence, POLICY, NOW)
    assert result.is_accepted == valid, "Require a canonical digest"
    assert ("invalid_report_digest" in result.evidence_gaps) != valid, "Digest gap"


@pytest.mark.parametrize(
    "field", ["advisory", "ecosystem", "name", "source", "version"]
)
@given(value=st.one_of(st.none(), st.text()))
@hypothesis.example(value="  ")
def test_selector_identity(field: str, value: str | None) -> None:
    """Missing selectors differ from known contradictions."""
    occurrence = dataclasses.replace(FACTS, **{field: value})
    allowed = GRANT.match.versions if field == "version" else (getattr(FACTS, field),)
    result = evaluation.evaluate_package(occurrence, POLICY, NOW)
    assert result.is_accepted == (value in allowed), "Exact membership"
    missing = not (value or "").strip()
    assert (f"missing_{field}" in result.evidence_gaps) == missing, "Unknown field"
    mismatch = not missing and value not in allowed
    assert (f"{field}_mismatch" in result.assessments[0].reasons) == mismatch, (
        "Only known contradictions are mismatches"
    )


@given(
    versions=st.lists(st.sampled_from(GRANT.match.versions), unique=True, min_size=1),
    candidate=st.one_of(st.sampled_from(GRANT.match.versions), st.text()),
)
def test_version_membership(versions: list[str], candidate: str) -> None:
    """The allowed alternatives are an exact set."""
    match = dataclasses.replace(GRANT.match, versions=tuple(versions))
    ledger = fixtures.make_ledger((dataclasses.replace(GRANT, match=match),))
    result = evaluation.evaluate_package(
        dataclasses.replace(FACTS, version=candidate),
        dataclasses.replace(POLICY, central=(ledger,)),
        NOW,
    )
    assert result.is_accepted == (candidate in versions), "Exact alternative"


@pytest.mark.parametrize("hours", [-12, -1, 0, 5, 14])
def test_offset_replay(hours: int) -> None:
    """Equivalent instants must preserve the complete trace."""
    zone = dt.timezone(dt.timedelta(hours=hours))
    replay = evaluation.evaluate_package(FACTS, POLICY, NOW.astimezone(zone))
    assert replay == evaluation.evaluate_package(FACTS, POLICY, NOW), "UTC replay"


def test_simultaneous_selector_and_coordinate_failures() -> None:
    """Retain every cause without confusing contradictions with missing evidence."""
    observed = dataclasses.replace(
        FACTS,
        advisory="different",
        ecosystem="npm",
        name=" ",
        source="other",
        version="9.9.9",
        report_digest="sha256:0",
        pointer="unrooted",
    )
    gaps = ("missing_name", "invalid_report_digest", "invalid_pointer")
    mismatches = (
        "advisory_mismatch",
        "ecosystem_mismatch",
        "source_mismatch",
        "version_mismatch",
    )
    decision = evaluation.evaluate_package(observed, POLICY, NOW)
    (assessment,) = decision.assessments
    assert assessment.reasons == gaps + mismatches, "Lost or reordered causes"
    assert decision.evidence_gaps == gaps, "Wrong completeness trace"
    assert not decision.is_complete, "Missing coordinates passed"
    assert not decision.is_accepted, "Contradictory selectors accepted"
    no_grants = dataclasses.replace(POLICY, central=())
    bare = evaluation.evaluate_package(observed, no_grants, NOW)
    assert bare.evidence_gaps == gaps, "Grant removal changed evidence"
    assert not bare.assessments, "Unexpected grant"


def test_blank_scope() -> None:
    """Missing scope and known differences must remain distinguishable."""
    facts = dataclasses.replace(FACTS, repository=" ", target_path="\t", profile="")
    decision = evaluation.evaluate_package(facts, POLICY, NOW)
    assert decision.occurrence is facts, "Preserve the original evidence"
    assert not decision.is_accepted, "Missing scope cannot authorize"
    assert decision.assessments[0].entry.scope.reasons == (
        "repository:unknown",
        "target:unknown",
        "profile:unknown",
    ), "Only missing facts"
    mixed = dataclasses.replace(facts, profile=" cargo-locked-v1 ")
    result = evaluation.evaluate_package(mixed, POLICY, NOW)
    assert result.assessments[0].entry.scope.reasons == (
        "repository:unknown",
        "target:unknown",
        "profile:unmatched",
    ), "Keep the known difference"


@pytest.mark.parametrize(
    "field", ["advisory", "ecosystem", "name", "source", "version"]
)
@pytest.mark.parametrize("template", [" {}", "{} "])
def test_padded_selector(field: str, template: str) -> None:
    """Padding changes identity without removing evidence."""
    decision = _padded_decision(field, template)
    assert decision.assessments[0].reasons == (field + "_mismatch",), "Exact reason"


@pytest.mark.parametrize("value", [None, "", " "])
def test_scope_gap_codes(value: str | None) -> None:
    """Absent scope facts must retain separate evidence diagnostics."""
    facts = dataclasses.replace(
        FACTS, repository=value, target_path=value, profile=value
    )
    decision = evaluation.evaluate_package(facts, POLICY, NOW)
    assert decision.evidence_gaps == (
        "missing_repository",
        "missing_target_path",
        "missing_profile",
        "scope_unknown",
    ), "All scope evidence gaps must survive"


@pytest.mark.parametrize(
    ("field", "dimension"),
    [("repository", "repository"), ("target_path", "target"), ("profile", "profile")],
)
@pytest.mark.parametrize("template", [" {}", "{} "])
def test_padded_scope(field: str, dimension: str, template: str) -> None:
    """Padding changes scope without making the original fact unknown."""
    decision = _padded_decision(field, template)
    (assessment,) = decision.assessments
    assert assessment.entry.scope.reasons == (dimension + ":unmatched",), "Scope"


def _padded_decision(field: str, template: str) -> evaluation.PackageDecision:
    """Check that padding preserves the evidence and prevents acceptance.

    Returns
    -------
    PackageDecision
        The rejection for the padded field, for example a padded version.
    """
    padded = template.format(getattr(FACTS, field))
    facts = dataclasses.replace(FACTS, **{field: padded})
    decision = evaluation.evaluate_package(facts, POLICY, NOW)
    assert decision.occurrence is facts, "Keep the exact occurrence"
    assert not decision.is_accepted, "A padded fact cannot authorize"
    assert not decision.evidence_gaps, "The padded fact remains known"
    return decision
