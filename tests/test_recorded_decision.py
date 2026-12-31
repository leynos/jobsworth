"""Verify the recorded decision exchange from evaluation to explanation.

The evaluator's real decisions are encoded, then explained from the encoded
sidecar and the original report. Malformed or incomplete records must fail.
"""

import dataclasses
import datetime as dt
import itertools
import json

import hypothesis
import pytest
import pytest_bdd as bdd
from hypothesis import strategies as st

from jobsworth.explanation import encode_decision, explain_record
from jobsworth.explanation_json import EvidenceError, digest
from jobsworth.package_evaluation import evaluate_package
from jobsworth.policy import Scope
from tests.cli_support import IDENTIFIER, OCCURRENCE, POINTER, REPORT, recorded_decision
from tests.composition_support import make_ledger
from tests.package_examples import CENTRAL, GRANT, NOW, POLICY


@bdd.scenario("features/explain.feature", "Preserve independent reasons")
def test_explain_overlap() -> None:
    """A rejected grant cannot disappear behind a match."""


@bdd.given("a recorded acceptance and rejection", target_fixture="sidecar")
def overlap_fixture() -> bytes:
    """Record two grants from the actual evaluator.

    Returns
    -------
    bytes
        A deterministic serialized decision.
    """
    return recorded_decision()


@bdd.when("I explain the recorded occurrence", target_fixture="rendered")
def render_decision(sidecar: bytes) -> bytes:
    """Render the original recording.

    Returns
    -------
    bytes
        The private explanation, without the raw report.
    """
    return explain_record(IDENTIFIER, sidecar, REPORT)


@bdd.then("both grants and the original evidence coordinates remain visible")
def verify_record(rendered: bytes, snapshot: object) -> None:
    """Check selected semantic fields separately from the format snapshot."""
    output = json.loads(rendered)
    assert output["accepted"] is True, "Overlap lost acceptance"
    assert output["complete"] is True, "Complete record marked incomplete"
    assert output["report_digest"] == digest(REPORT), "Report digest changed"
    assert output["pointer"] == POINTER, "Original location changed"
    assert b"confidential" not in rendered, "Private value leaked"
    match, rejection = output["grants"]
    assert match["qualified_id"] == "central:FIX", "Wrong matching ID"
    assert not match["reasons"], "Match has rejection reasons"
    assert rejection["qualified_id"] == "central:OTHER", "Wrong rejected ID"
    assert rejection["reasons"], "No draft rejection"
    for entry in output["grants"]:
        assert entry["owner"] == GRANT.owner, "Owner changed"
        assert entry["expires_at"] == GRANT.expires_at, "Expiry changed"
        assert entry["removal_criteria"] == GRANT.removal_criteria, (
            "Removal criteria changed"
        )
    assert output["grants"] == snapshot, "Grant projection changed"


def test_missing_coordinates() -> None:
    """No ID can be minted for an absent pointer."""
    missing = dataclasses.replace(OCCURRENCE, pointer=None)
    with pytest.raises(EvidenceError):
        encode_decision(evaluate_package(missing, POLICY, NOW))


@pytest.mark.parametrize("field", ["source", "repository", "target_path", "profile"])
def test_missing_identity(field: str) -> None:
    """Incomplete historical decisions remain visible and ineligible."""
    missing = dataclasses.replace(OCCURRENCE, **{field: None})
    sidecar = encode_decision(evaluate_package(missing, POLICY, NOW))
    output = json.loads(explain_record(IDENTIFIER, sidecar, REPORT))
    assert output["complete"] is False, "Missing identity appears complete"
    assert output["accepted"] is False, "Missing identity accepted"
    assert "missing_" + field in output["evidence_gaps"], "Missing identity gap lost"


@pytest.mark.parametrize("change", ["duplicate", "expiry", "shape", "reason"])
def test_invalid_grants(change: str) -> None:
    """A valid earlier match cannot hide malformed later records."""
    value = json.loads(overlap_fixture())
    grants = value["grants"]
    match change:
        case "duplicate":
            grants.append(grants[0])
        case "expiry":
            grants[-1]["expires_at"] = "2026-02-01"
        case "shape":
            grants[-1]["typo"] = True
        case _:
            grants[-1]["reasons"] = [5]
    with pytest.raises(EvidenceError):
        explain_record(IDENTIFIER, json.dumps(value).encode(), REPORT)


def test_record_at_expiry() -> None:
    """A historical record preserves expiry independently of today's date."""
    instant = dt.datetime.fromisoformat(GRANT.expires_at)
    decision = evaluate_package(OCCURRENCE, POLICY, instant)
    raw = explain_record(IDENTIFIER, encode_decision(decision), REPORT)
    output = json.loads(raw)
    assert output["accepted"] is False, "Expiry boundary accepted"
    assert "expired" in output["grants"][0]["reasons"], "Expiry reason lost"


def test_mixed_scope_details() -> None:
    """Trace unknown authority separately from an excluded target."""
    local_scope = Scope("local", ("nested",), ("cargo-locked-v1",))
    grant = dataclasses.replace(GRANT, scope=local_scope)
    local = make_ledger((grant,), namespace="local", is_local=True)
    inputs = dataclasses.replace(POLICY, local=(local,), local_repository=None)
    sidecar = encode_decision(evaluate_package(OCCURRENCE, inputs, NOW))
    output = json.loads(explain_record(IDENTIFIER, sidecar, REPORT))
    assert output["accepted"], "Central match lost"
    assert not output["complete"], "Unknown authority was hidden"
    assert output["evidence_gaps"] == ["scope_unknown"], "Wrong coverage gap"
    rejected = output["grants"][1]
    assert rejected["reasons"] == ["scope_unmatched"], "Wrong scope status"
    assert rejected["scope_reasons"] == ["repository:unknown", "target:unmatched"], (
        "Scope dimensions lost"
    )


@hypothesis.given(
    states=st.lists(st.sampled_from(("active", "draft", "withdrawn")), max_size=10),
    source=st.sampled_from((OCCURRENCE.source, None)),
    instant=st.sampled_from((NOW, dt.datetime.fromisoformat(GRANT.expires_at))),
)
def test_complete_projection(
    states: list[str], source: str | None, instant: dt.datetime
) -> None:
    """Compare every field against the ordered domain trace before serialization."""
    grants = tuple(
        dataclasses.replace(
            GRANT,
            identifier=f"G{i}",
            state=state,
            owner=f"team-{i}",
            removal_criteria=f"condition {i}",
        )
        for i, state in reversed(list(enumerate(states)))
    )
    central = (dataclasses.replace(CENTRAL, grants=grants),) if grants else ()
    policy = dataclasses.replace(POLICY, central=central)
    decision = evaluate_package(
        dataclasses.replace(OCCURRENCE, source=source), policy, instant
    )
    encoded = encode_decision(decision)
    expected = {
        "schema_version": 1,
        "occurrence": IDENTIFIER,
        "pointer": POINTER,
        "report_digest": digest(REPORT),
        "evaluated_at": decision.evaluated_at.isoformat(),
        "unmatched_withdrawals": list(decision.unmatched_withdrawals),
        "evidence_gaps": list(decision.evidence_gaps),
        "grants": [
            {
                "qualified_id": item.entry.qualified_id,
                "owner": item.entry.grant.owner,
                "expires_at": item.entry.grant.expires_at,
                "removal_criteria": item.entry.grant.removal_criteria,
                "reasons": list(item.reasons),
                "scope_reasons": list(item.entry.scope.reasons),
            }
            for item in decision.assessments
        ],
    }
    assert len(decision.assessments) == len(states), "Fixture lost generated grants"
    assert json.loads(encoded) == expected, "Serialized trace differs from evaluation"
    rendered = explain_record(IDENTIFIER, encoded, REPORT)
    assert json.loads(rendered) == {
        **expected,
        "accepted": decision.is_accepted,
        "complete": decision.is_complete,
    }, "Rendered trace or derived status changed"


def test_inconsistent_scope_projection() -> None:
    """An excluded target cannot be recorded as an unqualified match."""
    data = json.loads(overlap_fixture())
    data["grants"][0]["scope_reasons"] = ["target:unmatched"]
    with pytest.raises(EvidenceError):
        explain_record(IDENTIFIER, json.dumps(data).encode(), REPORT)


@hypothesis.given(st.lists(st.integers(0, 20), max_size=12))
def test_identifier_order(numbers: list[int]) -> None:
    """Accept exactly the strictly increasing identifier sequences."""
    identifiers = [f"central:G{n}" for n in numbers]
    data = json.loads(overlap_fixture())
    template = data["grants"][0]
    data["grants"] = [template | {"qualified_id": key} for key in identifiers]
    raw = json.dumps(data).encode()
    if any(left >= right for left, right in itertools.pairwise(identifiers)):
        with pytest.raises(EvidenceError):
            explain_record(IDENTIFIER, raw, REPORT)
    else:
        rendered = json.loads(explain_record(IDENTIFIER, raw, REPORT))
        assert rendered["grants"] == data["grants"], "valid identifier order changed"
