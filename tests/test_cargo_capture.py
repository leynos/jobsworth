"""Exercise Cargo capture through real processes and altered documents."""

import json
import typing as typ

import pytest
from fixtures.trivy_witness import FORK, LOCK, REGISTRY, workspace

from jobsworth import cargo_capture
from jobsworth.cargo_binding import Reference, State
from jobsworth.cargo_capture import CargoCapture, CargoTool, capture_workspace
from jobsworth.cargo_lock import Evidence, bind_reference
from tests.tool_support import stand_in

if typ.TYPE_CHECKING:
    from pathlib import Path


class Shop:
    """A stand-in Cargo beside a workspace with the witness lock."""

    def __init__(self, root: Path) -> None:
        """Create a workspace and a Cargo that describes it completely."""
        self.root = root
        self.tree = root / "tree"
        self.tree.mkdir()
        self.source = self.tree
        (self.tree / "Cargo.lock").write_bytes(LOCK)
        self.document = workspace(self.tree)
        self.timeout = 20.0
        self.after = ""
        self.home = root / "home"
        self.staging = root

    def capture(self) -> CargoCapture:
        """Run the real collector with the current document.

        Returns
        -------
        CargoCapture
            The collector's evidence.
        """
        prepared = self.root / "prepared"
        prepared.write_text(json.dumps(self.document), encoding="utf-8")
        program = stand_in(self.root / "cargo", f'cat "{prepared}"\n{self.after}')
        tool = CargoTool(program, self.home, self.timeout, self.staging)
        return capture_workspace(self.tree, LOCK, tool, self.source)


@pytest.fixture
def shop(tmp_path: Path) -> Shop:
    """Supply a Cargo that yields one complete document.

    Returns
    -------
    Shop
        A passing arrangement that each negative test changes once.
    """
    return Shop(tmp_path)


def test_bound_capture(shop: Shop) -> None:
    """The receipt separates a used source from its locked twin."""
    captured = shop.capture()
    assert captured.problems == (), "complete capture was refused"
    assert captured.receipt is not None, "no receipt was issued"
    assert captured.metadata is not None, "original document was lost"
    selection = captured.receipt.selection
    assert selection.all_features, "the feature selection was not recorded"
    evidence = Evidence(LOCK, captured.metadata, captured.receipt)
    states = [
        bind_reference(
            Reference("smallvec", "1.6.0", source), selection, evidence
        ).state
        for source in (REGISTRY, FORK)
    ]
    assert states == [State.SELECTED, State.LOCK_ONLY], "sources were confused"


def test_isolated_capture(shop: Shop, monkeypatch: pytest.MonkeyPatch) -> None:
    """Cargo runs offline and locked, away from the project's settings."""
    monkeypatch.setenv("CARGO_BUILD_TARGET", "ambient")
    shop.home = shop.root / "link"
    shop.home.symlink_to(shop.root / "home")
    log = shop.root / "log"
    shop.after = f'{{ printf "%s\\n" "$@"; echo --; pwd; echo --; env; }} >"{log}"'
    assert shop.capture().problems == (), "the witness capture failed"
    arguments, directory, environment = log.read_text(encoding="utf-8").split("--\n")
    assert {
        "--locked",
        "--offline",
        "--all-features",
        f"--manifest-path={shop.tree}/Cargo.toml",
    } <= {*arguments.splitlines()}, "the resolution was not fixed"
    # Cargo reads settings from every parent, and only the root has none that
    # another user could add.
    assert directory == "/\n", "Cargo could read ambient settings"
    assert "CARGO_BUILD_TARGET" not in environment, "ambient setting reached Cargo"
    # A link checked earlier could since have been redirected.
    assert f"CARGO_HOME={shop.root}/home\n" in environment, "home was not resolved"
    assert "CARGO_CACHE_RUSTC_INFO=0" in environment, "Cargo could write to target"
    assert f"PATH={shop.root}:/usr/bin" in environment, "rustc cannot be found"


@pytest.mark.parametrize(
    ("after", "problems"),
    [
        ("exit 101", ("cargo-failed",)),
        ("head -c 1048577 /dev/zero >&2", ("cargo-output-limit",)),
        ("sleep 30", ("cargo-timeout",)),
        ("truncate -s 33554433 /proc/self/fd/1", ("cargo-output-limit",)),
        ("echo ']'", ("cargo-metadata-invalid",)),
        ('echo "#" >>"$LOCK"', ("source-changed",)),
        ('echo >>"$LOCK"; truncate -s -1 "$LOCK"', ("source-changed",)),
        ('rm "$LOCK"; exit 1', ("cargo-failed", "source-changed")),
    ],
)
def test_capture_fault(shop: Shop, after: str, problems: tuple[str, ...]) -> None:
    """One fault after an otherwise complete document prevents a receipt."""
    shop.after = after.replace("$LOCK", f"{shop.tree}/Cargo.lock")
    shop.timeout = 1.0 if "sleep" in after else 20.0
    captured = shop.capture()
    assert (captured.problems, captured.receipt) == (problems, None), (
        "the fault was not reported"
    )


@pytest.mark.parametrize(
    ("path", "value", "problem"),
    [
        (("version",), 2, "cargo-metadata-invalid"),
        (("resolve",), None, "cargo-metadata-invalid"),
        (("workspace_members",), {}, "cargo-metadata-invalid"),
        (("workspace_members",), [], "cargo-metadata-invalid"),
        (("packages", 1, "name"), 1, "cargo-metadata-invalid"),
        (("packages", 1, "id"), "unresolved", "cargo-metadata-invalid"),
        (("workspace_root",), "/elsewhere", "cargo-workspace-mismatch"),
        (("packages", 1, "version"), "1.6.1", "cargo-lock-mismatch"),
        (("packages", 1, "source"), None, "cargo-lock-mismatch"),
    ],
)
def test_altered_document(
    shop: Shop, path: tuple[str | int, ...], value: object, problem: str
) -> None:
    """Changing one member of a passing document prevents a receipt."""
    target: typ.Any = shop.document
    for step in path[:-1]:
        target = target[step]
    target[path[-1]] = value
    captured = shop.capture()
    assert (captured.problems, captured.receipt) == ((problem,), None), (
        "an altered document was accepted"
    )
    assert captured.metadata == json.dumps(shop.document).encode(), (
        "the original document was not kept"
    )


@pytest.mark.parametrize(
    ("location", "problem"),
    [("tree", "temporary-in-source"), ("absent", "cargo-setup-failed")],
)
def test_unusable_temporary_directory(shop: Shop, location: str, problem: str) -> None:
    """The capture neither writes to the source tree nor raises an exception."""
    shop.staging = shop.root / location
    before = shop.tree.stat().st_mtime_ns
    assert shop.capture().problems == (problem,), "unusable location accepted"
    # Creating and removing a probe file would change the directory's time.
    assert shop.tree.stat().st_mtime_ns == before, "the source tree was written"


@pytest.mark.parametrize("target", ["shared", "absent"])
def test_root_configuration(
    shop: Shop, monkeypatch: pytest.MonkeyPatch, target: str
) -> None:
    """Even an empty settings directory is refused, because it could change.

    Another user may be able to add settings to it, or to a link's target,
    after any check of its contents. Only root can create the entry itself.
    """
    anchor = shop.root / "anchor"
    anchor.mkdir()
    (shop.root / "shared").mkdir()
    monkeypatch.setattr(cargo_capture, "_ANCHOR", anchor)
    ran = shop.root / "ran"
    shop.after = f'pwd >"{ran}"'
    assert not shop.capture().problems, "a directory without settings was refused"
    assert ran.read_text(encoding="utf-8") == f"{anchor}\n", (
        "Cargo ran in a directory that is not checked"
    )
    ran.unlink()
    (anchor / ".cargo").symlink_to(shop.root / target)
    assert shop.capture().problems == ("cargo-configured",), "settings were possible"
    assert not ran.exists(), "Cargo ran regardless"


@pytest.mark.parametrize("name", ["tree/vendor", "link"])
def test_home_in_source(shop: Shop, name: str) -> None:
    """A Cargo home below the workspace would admit the project's settings."""
    (shop.tree / "vendor").mkdir()
    (shop.root / "link").symlink_to(shop.tree / "vendor")
    shop.home = shop.root / name
    shop.after = f'touch "{shop.root}/ran"'
    assert shop.capture().problems == ("cargo-home-in-source",), "home was accepted"
    assert not (shop.root / "ran").exists(), "Cargo ran regardless"


def test_nested_workspace(shop: Shop, tmp_path_factory: pytest.TempPathFactory) -> None:
    """Protection covers the whole source tree, not only the workspace."""
    outside = tmp_path_factory.mktemp("outside")
    shop.source = shop.root
    assert shop.capture().problems == ("temporary-in-source",), "staging was accepted"
    shop.staging = outside
    assert shop.capture().problems == ("cargo-home-in-source",), "home was accepted"
    shop.home = outside
    assert shop.capture().problems == (), "a nested workspace was refused"
    shop.source = outside
    assert shop.capture().problems == ("source-unreadable",), "root left the source"


def test_missing_workspace(shop: Shop) -> None:
    """A source directory that does not exist is a named problem."""
    tool = CargoTool(shop.root / "cargo", shop.root)
    captured = capture_workspace(shop.root / "absent", LOCK, tool, shop.root)
    assert captured == CargoCapture(("source-unreadable",)), "missing tree accepted"


def test_unreadable_lock(shop: Shop) -> None:
    """A document cannot be bound to a lock that has no inventory."""
    (shop.tree / "Cargo.lock").write_bytes(b"version = 4")
    shop.capture()
    tool = CargoTool(shop.root / "cargo", shop.root)
    captured = capture_workspace(shop.tree, b"version = 4", tool, shop.tree)
    assert captured.problems == ("lock-invalid",), "invalid lock accepted"
