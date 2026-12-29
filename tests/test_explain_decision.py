"""Prove the exchange between the evaluator and private reader."""

import dataclasses
import datetime as dt
import json

import pytest
from pytest_bdd import given, scenario, then, when

from jobsworth.explanation import encode_decision, explain_record
from jobsworth.explanation_json import EvidenceError, digest, occurrence_id
from jobsworth.package_evaluation import evaluate_package
from jobsworth.policy import Scope
from tests.composition_support import make_ledger
from tests.package_examples import CENTRAL, FACTS, GRANT, NOW, POLICY

REPORT = b'{"events":[{"item":"confidential"}]}'
POINTER = "/events/0"
OCCURRENCE = dataclasses.replace(FACTS, report_digest=digest(REPORT), pointer=POINTER)
IDENTIFIER = occurrence_id(digest(REPORT), POINTER)


@scenario("features/explain.feature", "Preserve independent reasons")
def test_explain_overlap() -> None:
    """A rejected grant cannot disappear behind a match."""


@given("a recorded acceptance and rejection", target_fixture="sidecar")
def recorded_decision() -> bytes:
    """Record two grants from the actual evaluator.

    Returns
    -------
    bytes
        A deterministic serialized decision.
    """
    other = dataclasses.replace(GRANT, identifier="OTHER", state="draft")
    ledger = dataclasses.replace(CENTRAL, grants=(GRANT, other))
    policy = dataclasses.replace(POLICY, central=(ledger,))
    decision = evaluate_package(OCCURRENCE, policy, NOW)
    assert decision.is_accepted, "Fixture must have a match"
    assert len(decision.assessments) == 2, "Fixture requires two grants"
    return encode_decision(decision)


@when("I explain the recorded occurrence", target_fixture="rendered")
def render_decision(sidecar: bytes) -> bytes:
    """Render the original recording.

    Returns
    -------
    bytes
        The private explanation, without the raw report.
    """
    return explain_record(IDENTIFIER, sidecar, REPORT)


@then("both grants and the original evidence coordinates remain visible")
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


def test_missing_source() -> None:
    """Incomplete historical decisions remain visible and ineligible."""
    missing = dataclasses.replace(OCCURRENCE, source=None)
    sidecar = encode_decision(evaluate_package(missing, POLICY, NOW))
    output = json.loads(explain_record(IDENTIFIER, sidecar, REPORT))
    assert output["complete"] is False, "Missing source appears complete"
    assert output["accepted"] is False, "Missing source accepted"
    assert "missing_source" in output["evidence_gaps"], "Missing source gap lost"


@pytest.mark.parametrize("change", ["duplicate", "expiry", "shape", "reason"])
def test_invalid_grants(change: str) -> None:
    """A valid earlier match cannot hide malformed later records."""
    value = json.loads(recorded_decision())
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
