"""Check that an audit starts only with admissible local policy."""

import tomllib
import typing as typ
from pathlib import Path

import pytest

from jobsworth.audit_policy import InvalidPolicyError, load_policy
from tests.tool_support import edit

if typ.TYPE_CHECKING:
    import collections.abc as cabc

_FIXTURES = Path(__file__).parent / "fixtures"
CONFIGURATION = (
    (_FIXTURES / "policy-config.toml")
    .read_text(encoding="utf-8")
    .replace('["Cargo.lock"]', '["Cargo.toml", "Cargo.lock"]')
)
_LEDGER: str = tomllib.loads(
    (_FIXTURES / "policy-ledger.toml").read_text(encoding="utf-8")
)["document"]


class Desk:
    """A directory holding one admissible pair of policy documents."""

    def __init__(self, root: Path) -> None:
        """Write a configuration and the ledger that it names."""
        self.configuration = root / "jobsworth.toml"
        self.ledger = root / "exceptions.toml"
        self.configuration.write_text(CONFIGURATION, encoding="utf-8")
        self.ledger.write_text(_LEDGER, encoding="utf-8")

    def edit(self, document: str, old: str, new: str) -> None:
        """Change one passage in a named document."""
        is_configuration = document == "configuration"
        edit(self.configuration if is_configuration else self.ledger, old, new)

    def faults(self) -> list[tuple[int, str, str]]:
        """Collect the reasons for refusing this pair.

        Returns
        -------
        list[tuple[int, str, str]]
            Exit status, reason and location for each fault.
        """
        with pytest.raises(InvalidPolicyError) as failure:
            load_policy(self.configuration)
        assert "SECRET" not in repr(failure.value), "policy text was exposed"
        return [
            (int(item.status), item.reason, item.key)
            for item in failure.value.diagnostics
        ]


@pytest.fixture
def desk(tmp_path: Path) -> Desk:
    """Supply an admissible pair for each test to change once.

    Returns
    -------
    Desk
        Documents in a private directory.
    """
    return Desk(tmp_path)


def test_admitted_policy(desk: Desk, monkeypatch: pytest.MonkeyPatch) -> None:
    """The ledger is found beside the configuration, not the working directory."""
    monkeypatch.chdir("/")
    policy = load_policy(desk.configuration)
    assert policy.configuration.repository == "github.com/example/project", (
        "wrong repository"
    )
    assert [grant.identifier for grant in policy.ledger.grants] == ["EXAMPLE"], (
        "wrong ledger"
    )


@pytest.mark.parametrize("document", ["configuration", "ledger"])
def test_policy_identity(desk: Desk, document: str) -> None:
    """The recorded identity covers the bytes of both documents."""
    before = load_policy(desk.configuration).digest
    assert load_policy(desk.configuration).digest == before, "identity is unstable"
    desk.edit(document, "schema_version = 1", "schema_version = 1 # reviewed")
    assert load_policy(desk.configuration).digest != before, "a change was missed"


@pytest.mark.parametrize(
    ("mode", "extra"),
    [("live", "main"), ("pinned", "a" * 40)],
)
def test_other_authority(desk: Desk, mode: str, extra: str) -> None:
    """Valid central authority is refused, not replaced by local policy."""
    selectors = f'mode = "{mode}"\nrepository = "x/y"\nref = "{extra}"\npath = "p.toml"'
    desk.edit("configuration", 'mode = "local-only"', selectors)
    assert desk.faults() == [(3, "unsupported_authority", "0:/authority/mode")], (
        "another authority was accepted"
    )


@pytest.mark.parametrize(
    ("change", "fault"),
    [
        (
            ("configuration", '"Cargo.toml", ', ""),
            ("missing_input", "0:/targets/0/inputs"),
        ),
        (
            ("configuration", 'path = "."', 'path = "nested"'),
            ("missing_input", "0:/targets/0/inputs"),
        ),
        (
            ("configuration", "schema_version = 1", "schema_version = 2"),
            ("unsupported_schema", "0:/schema_version"),
        ),
        (
            ("configuration", "exceptions.toml", "SECRET.toml"),
            ("unreadable_document", "1:/"),
        ),
        (
            ("configuration", "exceptions.toml", "jobsworth.toml"),
            ("unexpected_document", "1:/document_type"),
        ),
        (("ledger", 'state = "draft"', "SECRET ="), ("invalid_toml", "1:/")),
        (
            ("ledger", 'state = "draft"', 'state = "SECRET"'),
            ("unsupported_value", "1:/exceptions/0/state"),
        ),
    ],
)
def test_rejected_policy(
    desk: Desk, change: tuple[str, str, str], fault: tuple[str, str]
) -> None:
    """Each fault, on its own, is located without quoting the document."""
    desk.edit(*change)
    assert desk.faults() == [(3, *fault)], "wrong or missing diagnostic"


def _central(desk: Desk) -> None:
    """Replace the ledger with a central one, which only an authority may use."""
    head, _, _ = _LEDGER.partition("[[exceptions]]")
    text = head.replace("local-exceptions", "central-exceptions")
    desk.ledger.write_text(f"{text}exceptions = []\n", encoding="utf-8")


def _encoded(desk: Desk) -> None:
    """Store a ledger that is not UTF-8."""
    desk.ledger.write_bytes(b"\xff")


def _linked(desk: Desk) -> None:
    """Turn the ledger into a link to a valid copy."""
    desk.ledger.rename(desk.ledger.with_name("copy.toml"))
    desk.ledger.symlink_to("copy.toml")


def _swapped(desk: Desk) -> None:
    """Pass a ledger where a configuration is required."""
    desk.configuration.write_text(_LEDGER, encoding="utf-8")


@pytest.mark.parametrize(
    ("change", "fault"),
    [
        (_central, ("unexpected_document", "1:/document_type")),
        (_encoded, ("invalid_encoding", "1:/")),
        (_linked, ("unreadable_document", "1:/")),
        (_swapped, ("unexpected_document", "0:/document_type")),
    ],
)
def test_wrong_document(
    desk: Desk, change: cabc.Callable[[Desk], None], fault: tuple[str, str]
) -> None:
    """A document of the wrong kind cannot supply local grants."""
    change(desk)
    assert desk.faults() == [(3, *fault)], "wrong document was accepted"
