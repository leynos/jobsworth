"""Generate invariants for policy admission and pure field contracts.

Counter and path-segment oracles exercise policy and policy_values independently
of the TOML codec. Name cases verify codec-produced identities stay unchanged.
For example, ``path('.', '/')`` admits a target root.
"""

import collections
import datetime as dt

import hypothesis
import hypothesis.strategies as st
import pytest
from test_policy_documents import CONFIG, PACKAGE

from jobsworth.policy import Ledger, PolicyViolationError, admit_ids
from jobsworth.policy_values import InvalidDocumentError, path, repository, timestamp
from jobsworth.toml_adapter import check_documents, decode_document

ID = st.tuples(st.sampled_from(("local", "central")), st.sampled_from(("A", "B", "C")))
type QualifiedId = tuple[str, str]
COMPONENT = st.from_regex(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,20}", fullmatch=True)
HOSTS = st.sampled_from(("github.com", "git.example.test"))
PATH_PART = st.sampled_from(("src", "x", "", ".", "..", " ", "a\\b", "\x01"))
MUTATIONS = ("extra", "dot_owner", "empty_owner", "upper", "bad_host", "control")


@hypothesis.example(ids=[("local", "A"), ("local", "A")], prior=[])
@hypothesis.example(ids=[("local", "A")], prior=[("local", "A")])
@hypothesis.given(ids=st.lists(ID, max_size=8), prior=st.lists(ID, max_size=8))
def test_ids(ids: list[QualifiedId], prior: list[QualifiedId]) -> None:
    """Counter collisions alone determine rejection, regardless of record order."""
    before = set(prior)
    counts = collections.Counter(ids)
    expected = all(count == 1 for count in counts.values()) and not set(ids) & before
    for ordered in (ids, ids[::-1]):
        seen = set(before)
        try:
            admit_ids(ordered, seen)
        except PolicyViolationError:
            assert not expected, "Unexpected rejection"
            assert seen == before, "Reject changed ID state"
        else:
            assert expected, "Unexpected admission"
            assert seen == before | set(ids), "Accept changed ID state"


@hypothesis.given(
    day=st.dates(min_value=dt.date(2000, 1, 1), max_value=dt.date(2099, 12, 31)),
    clock=st.times(),
    offset=st.integers(min_value=-1439, max_value=1439),
    hour=st.integers(min_value=24, max_value=30),
)
def test_timestamps(day: dt.date, clock: dt.time, offset: int, hour: int) -> None:
    """Bounded aware instants pass and out-of-range hours fail statically."""
    hours, minutes = divmod(abs(offset), 60)
    sign = "+" if offset >= 0 else "-"
    stamp = f"{day.isoformat()}T{clock.isoformat()}{sign}{hours:02}:{minutes:02}"
    timestamp(stamp, "/time")
    invalid = (
        f"{hour:02}:00:00+00:00",
        f"00:{hour + 36}:00Z",
        f"00:00:{hour + 36}Z",
        f"00:00:00+{hour:02}:00",
        f"00:00:00+00:{hour + 36}",
    )
    for clock_text in invalid:
        with pytest.raises(InvalidDocumentError) as error:
            timestamp("2026-01-01T" + clock_text, "/time")
        assert error.value.location == "/time", "Timestamp location changed"
        assert error.value.code == "invalid_timestamp", (
            "Timestamp rejection code changed"
        )


@hypothesis.example(absolute=False, segments=["."], is_file=False)
@hypothesis.example(absolute=False, segments=["."], is_file=True)
@hypothesis.example(absolute=False, segments=["src", ""], is_file=False)
@hypothesis.example(absolute=False, segments=["..", "src"], is_file=False)
@hypothesis.example(absolute=True, segments=["src"], is_file=False)
@hypothesis.example(absolute=False, segments=["bad\\path"], is_file=False)
@hypothesis.example(absolute=False, segments=["bad\x01path"], is_file=False)
@hypothesis.given(
    absolute=st.booleans(),
    segments=st.lists(PATH_PART, min_size=1, max_size=5),
    is_file=st.booleans(),
)
def test_paths(*, absolute: bool, segments: list[str], is_file: bool) -> None:
    """Independent slash-segment rules cover root, traversal and normalization."""
    value = ("/" if absolute else "") + "/".join(segments)
    root = value == "." and not is_file
    canonical = root or all((
        bool(value),
        value == value.strip(),
        not value.startswith("/"),
        "\\" not in value,
        all(part not in {"", ".", ".."} for part in value.split("/")),
        not any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value),
    ))
    if canonical:
        path(value, "/path", is_file=is_file)
    else:
        with pytest.raises(InvalidDocumentError) as error:
            path(value, "/path", is_file=is_file)
        assert error.value.location == "/path", "Path rejection must be static"


@pytest.mark.parametrize("mutation", MUTATIONS)
@hypothesis.given(host=HOSTS, owner=COMPONENT, name=COMPONENT)
def test_repositories(mutation: str, host: str, owner: str, name: str) -> None:
    """Canonical repository identities pass while each component mutation fails."""
    canonical = f"{host}/{owner}/{name}"
    repository(canonical, "/repository")
    malformed = {
        "extra": canonical + "/extra",
        "dot_owner": f"{host}/./{name}",
        "empty_owner": f"{host}//{name}",
        "upper": f"{host.upper()}/{owner}/{name}",
        "bad_host": f"{host.replace('.', '_', 1)}/{owner}/{name}",
        "control": canonical + "\x01",
    }[mutation]
    with pytest.raises(InvalidDocumentError) as error:
        repository(malformed, "/repository")
    assert error.value.location == "/repository", "Repository rejection must be static"


@pytest.mark.parametrize(
    ("ecosystem", "name", "accepted"),
    [
        *(("cargo", name, False) for name in ("***", "name***")),
        ("cargo", "123crate", False),
        ("cargo", "-crate", False),
        ("cargo", "_crate", True),
        ("cargo", "name\u0301\u200c\u200d-123", True),
        ("cargo", "\u200dname", False),
        ("cargo", "\u00b2name", False),
        ("cargo", "Δelta_\u00b5", True),
        ("cargo", "Crate_Name", True),
        ("python", "Friendly_Bard", False),
        ("python", "friendly--bard", False),
        ("python", "friendly-bard", True),
        ("pypi", "_name", False),
        ("npm", "@Scope/LegacyPkg", True),
        ("npm", "@scope/.pkg", False),
        ("npm", "@scope/_pkg", True),
        ("npm", "@.scope/pkg", True),
        ("pnpm", "@scope/.pkg", False),
        ("bun", "@scope/.pkg", False),
        ("npm", "two/parts", False),
        ("npm", "space name", False),
        ("npm", "LegacyPkg", True),
        ("npm", "@scope/", False),
        ("pnpm", "@scope/pkg", True),
        ("bun", "@Scope/Pkg", True),
        *(
            (ecosystem, name, False)
            for ecosystem in ("npm", "pnpm", "bun")
            for name in (".hidden", "_hidden", "node_modules", "favicon.ico")
        ),
        ("go", "example/CON.txt", False),
        ("go", "example/aux.go", False),
        ("go", "example/console", True),
        ("go", "-example/pkg", False),
        *(("go", name, True) for name in ("example/pkg", "example/-pkg")),
        ("go", "github.com/Owner/Module/v2", True),
        ("go", "gopkg.in/yaml.v2", True),
        ("go", "example/../path", False),
        ("go", "github..com/mod", False),
        ("go", "example/CON", False),
        ("go", "example/EXAMPL~1", False),
        ("go", "/absolute", False),
    ],
)
def test_package_name_identity(ecosystem: str, name: str, *, accepted: bool) -> None:
    """Native identities remain exact and invalid names have static diagnostics."""
    document = PACKAGE.replace('ecosystem = "cargo"', f'ecosystem = "{ecosystem}"')
    document = document.replace('name = "example"', f'name = "{name}"')
    errors = check_documents([document])
    expected = (
        [] if accepted else [("invalid_name", "/exceptions/0/match/subject/name")]
    )
    assert [(error.code, error.location) for error in errors] == expected, (
        "Wrong name admission"
    )
    if accepted:
        model = decode_document(document)
        assert isinstance(model, Ledger), "Expected a decoded ledger"
        assert model.grants[0].match.name == name, "Name spelling must remain exact"


@pytest.mark.parametrize(
    ("lengths", "accepted"),
    [
        ((63,), True),
        ((64,), False),
        ((63, 63, 63, 61), True),
        ((63, 63, 63, 62), False),
    ],
)
def test_repository_dns_bounds(lengths: tuple[int, ...], *, accepted: bool) -> None:
    """DNS label and host bounds reject only the adjacent invalid boundary."""
    host = ".".join("a" * length for length in lengths)
    document = CONFIG.replace("github.com/example/project", host + "/owner/repo")
    errors = check_documents([document])
    expected = [] if accepted else [("invalid_repository", "/repository")]
    assert [(error.code, error.location) for error in errors] == expected, (
        "DNS boundary admission must retain exact diagnostics"
    )
