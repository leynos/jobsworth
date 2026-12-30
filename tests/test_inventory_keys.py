"""Check the binding between inventory scope and package coverage keys.

These properties exercise the public key constructor independently of the
batch evaluator so unrelated diagnostics cannot hide identity regressions.
"""

import dataclasses as dc
import typing as typ

import hypothesis
from hypothesis import strategies as st
from test_inventory_outcomes import _CAP, _CONFIG, _POLICY

from jobsworth.inventory_outcomes import Evidence, coverage_key, evaluate_inventory
from jobsworth.outcomes import Coverage, Exit, Observation
from jobsworth.policy import Target
from tests import package_examples as cases

if typ.TYPE_CHECKING:
    from jobsworth.policy import Configuration

_PART = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyz0123456789-", min_size=1, max_size=16
)


@hypothesis.given(
    parts=st.tuples(_PART, _PART, _PART, _PART),
    paths=st.lists(_PART, unique=True, min_size=2, max_size=8),
    data=st.data(),
)
def test_claim_coordinates(
    parts: tuple[str, str, str, str], paths: list[str], data: st.DataObject
) -> None:
    """Only input order and the display label may vary without rebinding."""
    repository, root, profile, capability = parts
    inputs = tuple(paths)
    target = Target("first", root, inputs, profile, (capability,))
    original = coverage_key(repository, target, capability)
    reordered = tuple(data.draw(st.permutations(paths)))
    display = dc.replace(target, identifier="second", inputs=reordered)
    assert coverage_key(repository, display, capability) == original, "Same obligation"
    different = {
        coverage_key(repository + "x", target, capability),
        coverage_key(repository, dc.replace(target, path=root + "x"), capability),
        coverage_key(repository, dc.replace(target, profile=profile + "x"), capability),
        coverage_key(repository, dc.replace(target, inputs=inputs[1:]), capability),
        coverage_key(repository, target, capability + "x"),
    }
    assert len(different | {original}) == 6, "Each coordinate must bind independently"


@hypothesis.given(
    roots=st.lists(_PART, unique=True, min_size=1, max_size=5), data=st.data()
)
def test_reconciled_claims(roots: list[str], data: st.DataObject) -> None:
    """Different display order cannot hide a missing input or a borrowed key."""
    targets = tuple(
        Target(
            root,
            root,
            (f"{root}/Cargo.toml", f"{root}/Cargo.lock"),
            "cargo-locked-v1",
            (_CAP,),
        )
        for root in roots
    )
    config = dc.replace(_CONFIG, targets=targets)
    paths = tuple(path for target in targets for path in target.inputs)
    keys = tuple(coverage_key(config.repository, target, _CAP) for target in targets)
    evidence = Evidence(
        paths, (), tuple(Observation(key, Coverage.COMPLETE) for key in keys), ()
    )
    clear = evaluate_inventory(config, evidence, _POLICY, cases.NOW)
    assert clear.packages.outcome.status is Exit.CLEAR, "Complete generated inventory"
    shuffled = dc.replace(
        evidence,
        paths=tuple(data.draw(st.permutations(paths))),
        observations=tuple(data.draw(st.permutations(evidence.observations))),
    )
    other = dc.replace(config, targets=tuple(data.draw(st.permutations(targets))))
    repeat = evaluate_inventory(other, shuffled, _POLICY, cases.NOW)
    assert repeat.packages.outcome == clear.packages.outcome, "Order must not matter"
    _check_missing(other, shuffled)
    _check_observations(other, shuffled)
    _check_row(other, shuffled, data.draw(st.sampled_from(targets)))


def _check_missing(config: Configuration, evidence: Evidence) -> None:
    """Require a gap after removing one observed input."""
    missing = dc.replace(evidence, paths=evidence.paths[1:])
    gap = evaluate_inventory(config, missing, _POLICY, cases.NOW)
    assert gap.packages.outcome.status is Exit.INCOMPLETE, "Missing input"


def _check_row(config: Configuration, evidence: Evidence, target: Target) -> None:
    """Check each claim coordinate independently of its observation."""
    key = coverage_key(config.repository, target, _CAP)
    facts = dc.replace(cases.FACTS, target_path=target.path)
    evidence = dc.replace(evidence, rows=((key, facts),))
    bound = evaluate_inventory(config, evidence, _POLICY, cases.NOW)
    assert bound.packages.outcome.status is Exit.BLOCKING, "Bound row without a grant"
    incomplete = dc.replace(facts, source=None)
    borrowed = next((obs.key for obs in evidence.observations if obs.key != key), None)
    variants = [
        (key, dc.replace(incomplete, target_path=target.path + "/sub")),
        (key, dc.replace(incomplete, repository="github.com/other/project")),
        (key, dc.replace(incomplete, profile="other")),
        (key, dc.replace(incomplete, ecosystem="python")),
        (key + "x", incomplete),
    ]
    if borrowed is not None:
        variants.append((borrowed, incomplete))
    for claim, row in variants:
        wrong = dc.replace(evidence, rows=((claim, row),))
        packages = evaluate_inventory(config, wrong, _POLICY, cases.NOW).packages
        assert not packages.decisions, "Mismatched claim"
        assert packages.outcome.status is Exit.INCOMPLETE, "Unbound claim"
        expected = ["missing_source", "unbound_occurrence"]
        if claim == key + "x":
            expected.append("unobserved_capability")
        assert [item.reason for item in packages.outcome.diagnostics] == expected, (
            "Do not discard gaps when withholding a row"
        )


def _check_observations(config: Configuration, evidence: Evidence) -> None:
    """Distinguish report discrepancies from changes to the discovered paths."""
    first, *rest = evidence.observations
    extra = dc.replace(first, key=first.key + "x")
    for observations, expected in (
        (tuple(rest), ["missing"]),
        ((*evidence.observations, first), ["duplicate_observation"]),
        ((*evidence.observations, extra), ["unexpected"]),
        ((*rest, extra), ["missing", "unexpected"]),
    ):
        changed = dc.replace(evidence, observations=observations)
        result = evaluate_inventory(config, changed, _POLICY, cases.NOW)
        outcome = result.packages.outcome
        assert outcome.status is Exit.INCOMPLETE, "Require exact observations"
        assert [item.reason for item in outcome.diagnostics] == expected, (
            "Report each observation mismatch independently"
        )


def test_stable_inventory_key() -> None:
    """Protect the published inventory-v1 encoding across refactors."""
    capability = "dependency-vulnerabilities"
    target = Target(
        "root", ".", ("Cargo.toml", "Cargo.lock"), "cargo-locked-v1", (capability,)
    )
    assert coverage_key("github.com/example/project", target, capability) == (
        "inventory-v1:sha256:d5e95e1bbdaa102598d4cf54c7c1295a35e8a38f9a60163f794f1a36fd50fe1b"
    ), "Preserve the versioned coverage key"
