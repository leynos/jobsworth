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
    _check_row(other, shuffled, data.draw(st.sampled_from(targets)))


def _check_missing(config: Configuration, evidence: Evidence) -> None:
    """Require a gap after removing one observed input."""
    missing = dc.replace(evidence, paths=evidence.paths[1:])
    gap = evaluate_inventory(config, missing, _POLICY, cases.NOW)
    assert gap.packages.outcome.status is Exit.INCOMPLETE, "Missing input"


def _check_row(config: Configuration, evidence: Evidence, target: Target) -> None:
    """Check the root independently of its observation."""
    key = coverage_key(config.repository, target, _CAP)
    facts = dc.replace(cases.FACTS, target_path=target.path)
    matched = dc.replace(evidence, rows=((key, facts),))
    bound = evaluate_inventory(config, matched, _POLICY, cases.NOW)
    assert bound.packages.outcome.status is Exit.BLOCKING, "Bound row without a grant"
    changed = dc.replace(facts, target_path=target.path + "/sub")
    wrong = dc.replace(matched, rows=((key, changed),))
    withheld = evaluate_inventory(config, wrong, _POLICY, cases.NOW)
    assert not withheld.packages.decisions, "Mismatched root"
    assert withheld.packages.outcome.status is Exit.INCOMPLETE, "Unbound claim"
