"""Verify publication against the policy actually selected for the occurrence."""

import dataclasses as dc
import datetime as dt
import json
from pathlib import Path
from unittest import mock

import pytest
import pytest_bdd as bdd
from pytest_bdd import given, then, when
from test_selected_package import overlapping
from test_selected_policy import pending_selection, revision_selections

from jobsworth import package_evaluation as evaluation
from jobsworth.authority_modes import AuthoritySelection
from jobsworth.explanation import encode_decision, explain_record
from jobsworth.explanation_json import digest
from jobsworth.package_publication import (
    PublishedPackage,
    SelectedPackagePolicy,
    publish_package,
    publish_selected_package,
)
from jobsworth.report_store import RECEIPT_LIMIT, RetentionError, retain
from jobsworth.retained_decision import publish_record, replay_record
from tests.composition_support import make_ledger
from tests.test_package_evaluation import FACTS, GRANT, NOW, POLICY, REPOSITORY
from tests.test_report_store import Memory, provenance

_REPORT = b'{"rows":["widget"]}'
_OCCURRENCE = dc.replace(FACTS, report_digest=digest(_REPORT), pointer="/rows/0")
_LOCAL = evaluation.LocalPolicy((), REPOSITORY)
_LOCAL_ONLY = AuthoritySelection("local-only", None)
_POLICY = SelectedPackagePolicy(_LOCAL_ONLY, _LOCAL)
_EXPIRY = dt.datetime.fromisoformat(GRANT.expires_at)

bdd.scenarios("features/selected_publication.feature")


def _receipt(
    store: Memory, policy: SelectedPackagePolicy, instant: dt.datetime = NOW
) -> str:
    """Bind the capture to a selected policy before publication.

    Returns
    -------
    str
        Key of a receipt for the supplied instant.
    """
    facts = dc.replace(provenance(), policy=policy.reference(), evaluated_at=instant)
    return retain(store, _REPORT, facts)


def _publish(
    store: Memory, policy: SelectedPackagePolicy, instant: dt.datetime
) -> PublishedPackage:
    """Check that the selected decision is the object retained for replay.

    Returns
    -------
    PublishedPackage
        Private replay keys and the original evaluation.
    """
    receipt = _receipt(store, policy, instant)
    with mock.patch.object(
        evaluation,
        "evaluate_selected_package",
        wraps=evaluation.evaluate_selected_package,
    ) as evaluate:
        result = publish_selected_package(
            store,
            _OCCURRENCE,
            policy,
            receipt=receipt,
            evaluated_at=instant,
            coverage=b"partial",
            diagnostics=b"",
        )
    evaluate.assert_called_once()
    record = result.publication
    assert record is not None, "Complete selection must permit publication"
    assert record.decision is result.evaluation.decision, "Do not re-evaluate"
    assert result.evaluation.policy.selection is policy.selection, "Keep selection"
    return record


@given(
    "a live selection with two grants and one local withdrawal", target_fixture="policy"
)
def live_policy(tmp_path: Path) -> SelectedPackagePolicy:
    """Supply a verified Git revision and an independent local ledger.

    Returns
    -------
    SelectedPackagePolicy
        A policy retaining only the second grant.
    """
    ledger = make_ledger(
        (), namespace="local", is_local=True, withdrawals=("central:FIRST",)
    )
    local = evaluation.LocalPolicy((ledger,), REPOSITORY)
    return SelectedPackagePolicy(overlapping(tmp_path), local)


@when("the same report is retained before and at expiry", target_fixture="history")
def capture_history(
    policy: SelectedPackagePolicy,
) -> tuple[Memory, PublishedPackage, PublishedPackage]:
    """Evaluate the same evidence one microsecond apart.

    Returns
    -------
    tuple
        Both decisions and their shared private store.
    """
    store = Memory()
    before = _publish(store, policy, _EXPIRY - dt.timedelta(microseconds=1))
    return store, before, _publish(store, policy, _EXPIRY)


@then("each retained decision replays its own grant trace")
def verify_history(history: tuple[Memory, PublishedPackage, PublishedPackage]) -> None:
    """Replay the older record after writing the expired decision."""
    store, before, at = history
    assert before.record_digest != at.record_digest, "Expiry must change history"
    for record, expected in ((at, False), (before, True)):
        raw = replay_record(store, record.occurrence_id, record.record_digest)
        expected_bytes = explain_record(
            record.occurrence_id, encode_decision(record.decision), _REPORT
        )
        assert raw == expected_bytes, "Replay must match direct projection"
        assert json.loads(raw)["accepted"] is expected, "Use exclusive expiry"
        first, second = record.decision.assessments
        assert "withdrawn" in first.reasons, "Named grant must stay withdrawn"
        assert second.is_match is expected, "Only the independent match survives"


def test_empty_policy_vector() -> None:
    """Pin compact JSON for an empty local context without a repository."""
    policy = SelectedPackagePolicy(_LOCAL_ONLY, evaluation.LocalPolicy((), None))
    assert policy.reference() == (
        "selected-v1:local-only:-:"
        "bedd3e580fefd39fbd1dbbbd0f34e520111a57f02fb176e7073421316722a9f7"
    ), "Changing the policy identity codec requires a version decision"
    assert not _publish(Memory(), policy, NOW).decision.is_accepted, "No grants"


def test_no_store_access_when_withheld(tmp_path: Path) -> None:
    """A missing live authority or an unpublished proof cannot produce a record."""
    failed = AuthoritySelection("live", None, diagnostic="git-object-unavailable")
    for selection in (
        failed,
        pending_selection(tmp_path),
        AuthoritySelection("live", None),
    ):
        policy = SelectedPackagePolicy(selection, _LOCAL)
        with pytest.raises(RetentionError, match="policy-selection"):
            policy.reference()
        store = mock.create_autospec(Memory, instance=True)
        result = publish_selected_package(
            store,
            _OCCURRENCE,
            policy,
            evaluated_at=NOW,
            receipt="unused",
            coverage=b"",
            diagnostics=b"",
        )
        assert result.publication is None, "Do not retain a withheld evaluation"
        assert result.evaluation.policy.selection is selection, "Preserve provenance"
        assert result.evaluation.policy.diagnostic, "Report the original refusal"
        store.get.assert_not_called()
        store.put.assert_not_called()


def _reject(
    policy: SelectedPackagePolicy,
    changed: SelectedPackagePolicy,
) -> None:
    """Require a policy mismatch before even the first supporting write."""
    store = Memory()
    receipt = _receipt(store, policy)
    initial = store.objects.copy()
    with pytest.raises(RetentionError, match="policy-reference"):
        publish_selected_package(
            store,
            _OCCURRENCE,
            changed,
            receipt=receipt,
            evaluated_at=NOW,
            coverage=b"",
            diagnostics=b"",
        )
    assert store.objects == initial, "Reject mismatches before publication"


def test_local_identity_changes() -> None:
    """A repository change or empty but new ledger changes the binding."""
    other = dc.replace(_LOCAL, repository=None)
    ledger = make_ledger((), namespace="new", is_local=True)
    for local in (other, dc.replace(_LOCAL, ledgers=(ledger,))):
        _reject(_POLICY, SelectedPackagePolicy(_LOCAL_ONLY, local))


def test_authority_identity(tmp_path: Path) -> None:
    """Isolate mode, commit, document, group and cache effects."""
    live, _, pinned = revision_selections(tmp_path)
    policy = SelectedPackagePolicy(live, _LOCAL)
    pin = SelectedPackagePolicy(pinned, _LOCAL)
    assert pinned.commit == live.commit, "Compare modes at one revision"
    _reject(policy, pin)
    _publish(Memory(), pin, NOW)
    cache = "published" if live.cache == "hit" else "hit"
    hit = SelectedPackagePolicy(dc.replace(live, cache=cache), _LOCAL)
    assert hit.reference() == policy.reference(), "Cache origin is not policy"
    _check_revision_changes(live)


def _check_revision_changes(live: AuthoritySelection) -> None:
    """Reject each substituted snapshot even when its policy is equivalent."""
    policy = SelectedPackagePolicy(live, _LOCAL)
    snapshot = live.snapshot
    assert snapshot is not None, "Require a real central snapshot"
    different = "0" * 40
    index, *rest = snapshot.documents
    altered = dc.replace(index, content=index.content + b"\n")
    for revision in (
        dc.replace(snapshot, commit=different),
        dc.replace(snapshot, documents=(altered, *rest)),
        dc.replace(snapshot, groups=(("another", (REPOSITORY,)),)),
    ):
        changed = dc.replace(live, snapshot=revision, commit=revision.commit)
        _reject(policy, SelectedPackagePolicy(changed, _LOCAL))


def test_binding_errors_precede_storage() -> None:
    """Time or report mismatches must not publish the supporting objects."""
    store = Memory()
    key = _receipt(store, _POLICY)
    initial = store.objects.copy()
    other = dc.replace(_OCCURRENCE, report_digest=digest(b"{}"))
    for occurrence, instant in (
        (other, NOW),
        (_OCCURRENCE, NOW + dt.timedelta(microseconds=1)),
    ):
        with pytest.raises(RetentionError):
            publish_selected_package(
                store,
                occurrence,
                _POLICY,
                receipt=key,
                evaluated_at=instant,
                coverage=b"",
                diagnostics=b"",
            )
        assert store.objects == initial, "Retain only the original receipt and report"


def test_legacy_cannot_claim_selection() -> None:
    """An unselected publisher must not label a new decision as selected."""
    store = Memory()
    key = _receipt(store, _POLICY)
    initial = store.objects.copy()
    with pytest.raises(RetentionError, match="policy-reference"):
        publish_package(
            store,
            _OCCURRENCE,
            POLICY,
            receipt=key,
            evaluated_at=NOW,
            coverage=b"",
            diagnostics=b"",
        )
    assert store.objects == initial, "Keep the original report and receipt only"


def test_local_withdrawal_changes_binding(tmp_path: Path) -> None:
    """A changed local withdrawal invalidates a receipt for the same Git commit."""
    original = live_policy(tmp_path)
    ledger = dc.replace(original.local.ledgers[0], withdrawals=("central:SECOND",))
    other = dc.replace(original.local, ledgers=(ledger,))
    _reject(original, dc.replace(original, local=other))


def test_historical_opaque_prefix() -> None:
    """Replay bytes published by 7ef9014 before the prefix was reserved."""
    path = Path(__file__).with_name("fixtures") / "legacy-selected.json"
    frozen = json.loads(path.read_bytes())
    store = Memory()
    for kind, key, content in frozen["objects"]:
        store.put(kind, key, content.encode())
    before = store.objects.copy()
    raw = replay_record(store, frozen["occurrence"], frozen["digest"])
    assert json.loads(raw)["accepted"] is True, "Preserve the historical decision"
    assert store.objects == before, "Replay must not migrate old records"


def test_oversized_support_precedes_binding() -> None:
    """Refuse an oversized diagnostic before touching a selected receipt."""
    store = Memory()
    key = _receipt(store, _POLICY)
    initial = store.objects.copy()
    with pytest.raises(RetentionError, match="supporting-size"):
        publish_record(
            store,
            "unused",
            key,
            sidecar=b"",
            coverage=b"",
            diagnostics=b"x" * (RECEIPT_LIMIT + 1),
        )
    assert store.objects == initial, "Oversized support must not be stored"


def test_incomplete_support_precedes_binding() -> None:
    """A dynamic caller omitting diagnostics must not imply empty diagnostics."""
    store = Memory()
    key = _receipt(store, _POLICY)
    initial = store.objects.copy()
    support = {"sidecar": b"", "coverage": b""}
    with pytest.raises(RetentionError, match="supporting-fields"):
        publish_record(store, "unused", key, **support)
    assert store.objects == initial, "Incomplete support must not be stored"
