"""Model the selection boundary and ledger order without per-example Git work."""

import dataclasses
from unittest import mock

import test_policy_interaction_support as support
from hypothesis import example, given
from hypothesis import strategies as st

from jobsworth import selected_policy
from jobsworth.authority_modes import AuthoritySelection
from jobsworth.authority_types import AuthoritySnapshot, PolicyDocument

_COMMIT = "a" * 40


def _snapshot(names: list[str], commit: str = _COMMIT) -> AuthoritySnapshot:
    """Build matching index and ledger bytes, for example SECOND before FIRST.

    Returns
    -------
    AuthoritySnapshot
        One synthetic revision whose grants share a namespace.
    """
    paths = [f"{name}.toml" for name in names]
    files = ", ".join(f'"{path}"' for path in paths)
    index = support.INDEX_TEXT.replace('"grants.toml"', files)
    documents = [PolicyDocument(support.INDEX, index.encode("utf-8"))]
    for name, path in zip(names, paths, strict=True):
        content = support.HEADER + support.GRANT.replace(
            'id = "FIRST"', f'id = "{name}"'
        )
        documents.append(PolicyDocument(path, content.encode("utf-8")))
    return AuthoritySnapshot(
        commit, tuple(documents), (("products", ("github.com/example/product",)),)
    )


_BASE = _snapshot(["FIRST"])
_LOCAL = AuthoritySelection("local-only", None)
_CENTRAL = tuple(
    AuthoritySelection(mode, _BASE, delayed, commit=_COMMIT, cache=cache)
    for mode, delayed in (("live", False), ("pinned", True))
    for cache in ("hit", "published")
)
_ADMITTED = (_LOCAL, *_CENTRAL)


@given(
    selection=st.one_of(
        st.sampled_from(_ADMITTED),
        st.builds(
            AuthoritySelection,
            mode=st.sampled_from(("live", "pinned", "local-only", "unknown")),
            snapshot=st.sampled_from((None, _BASE)),
            commit=st.sampled_from((None, _COMMIT, "b" * 40)),
            cache=st.sampled_from(("hit", "published", "bypassed", "miss", "rejected")),
            document=st.none() | st.integers(),
            revocation_unchecked=st.booleans(),
            diagnostic=st.none() | st.text(max_size=20),
        ),
    )
)
def test_selection_matches_successful_acquisition_states(
    selection: AuthoritySelection,
) -> None:
    """Only five successful acquisition outcomes exist for this fixed revision."""
    result = selected_policy.compose_selection(
        selection, (support.local_ledger(),), support.CONTEXT
    )
    assert result.selection is selection, "Preserve the exact acquisition outcome"
    if selection in _ADMITTED:
        assert result.composition is not None, "Successful acquisition must compose"
        assert result.diagnostic is None, "No diagnostic for successful acquisition"
    else:
        expected = (
            selection.diagnostic
            if selection.diagnostic is not None
            else "invalid-selection"
        )
        assert result.composition is None, "Refused selections must not authorize"
        assert result.diagnostic == expected, "Acquisition diagnostics take precedence"


@given(commit=st.text(alphabet="0123456789abcdef", max_size=75) | st.text(max_size=80))
@example(commit="g" * 40)
@example(commit="F" * 64)
@example(commit="a" * 39)
@example(commit="a" * 65)
@example(commit="c" * 40)
@example(commit="f" * 64)
def test_matching_commit_strings_still_require_full_identity(commit: str) -> None:
    """Equality alone cannot admit malformed identities on both sides."""
    snapshot = dataclasses.replace(_BASE, commit=commit)
    selection = dataclasses.replace(_CENTRAL[0], snapshot=snapshot, commit=commit)
    result = selected_policy.compose_selection(selection, (), support.CONTEXT)
    valid = len(commit) in {40, 64} and set(commit) <= set("0123456789abcdef")
    assert (result.composition is not None) == valid, (
        "Require a full canonical identity"
    )
    assert result.diagnostic == (None if valid else "invalid-selection"), (
        "Identify malformed provenance"
    )


@given(indices=st.lists(st.integers(0, 99), min_size=1, max_size=8, unique=True))
@example(indices=[8, 3, 5])
def test_declared_ledger_order_and_canonical_results(indices: list[int]) -> None:
    """The composer receives declared order and publishes sorted identities."""
    names = [f"GRANT{index}" for index in indices]
    selection = dataclasses.replace(_CENTRAL[0], snapshot=_snapshot(names))
    with mock.patch.object(
        selected_policy, "compose_policy", wraps=selected_policy.compose_policy
    ) as composer:
        result = selected_policy.compose_selection(selection, (), support.CONTEXT)
    composer.assert_called_once()
    ledgers = composer.call_args.args[0]
    assert [ledger.grants[0].identifier for ledger in ledgers] == names, (
        "Keep index order"
    )
    assert result.composition is not None, "All indexed ledgers must compose"
    assert [
        (entry.qualified_id, entry.reasons) for entry in result.composition.entries
    ] == [(f"central:{name}", ()) for name in sorted(names)], (
        "Every grant contributes exactly once in canonical order"
    )
