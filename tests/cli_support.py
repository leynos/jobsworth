"""Share real CLI and evaluator witnesses across the policy and explanation tests.

test_policy_documents and test_explain use the installed entry point's exit
contract. test_recorded_decision and test_explanation_boundaries consume an
overlapping grant decision from the package evaluator through encode_decision.
"""

import dataclasses

import pytest

from jobsworth import cli
from jobsworth.explanation import encode_decision
from jobsworth.explanation_json import digest, occurrence_id
from jobsworth.package_evaluation import evaluate_package
from tests.package_examples import CENTRAL, FACTS, GRANT, NOW, POLICY


def assert_exit_status(expected: int) -> None:
    """Exercise the real entry point, for example an invalid request returning 3."""
    with pytest.raises(SystemExit) as error:
        cli.main()
    if error.value.code != expected:
        pytest.fail("The command returned an unexpected status")


REPORT = b'{"events":[{"item":"confidential"}]}'
POINTER = "/events/0"
OCCURRENCE = dataclasses.replace(FACTS, report_digest=digest(REPORT), pointer=POINTER)
IDENTIFIER = occurrence_id(digest(REPORT), POINTER)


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
    if not decision.is_accepted or len(decision.assessments) != len(ledger.grants):
        pytest.fail("Expected overlap with one successful grant")
    return encode_decision(decision)
