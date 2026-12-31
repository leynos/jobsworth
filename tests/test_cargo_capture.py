"""Exercise Cargo capture through real processes and altered documents."""

import json
import tempfile
import typing as typ

import pytest
from fixtures.trivy_witness import FORK, LOCK, REGISTRY

from jobsworth import cargo_capture
from jobsworth.cargo_binding import Reference, State
from jobsworth.cargo_capture import CargoCapture, CargoTool, capture_workspace
from jobsworth.cargo_lock import Evidence, bind_reference
from tests.tool_support import stand_in

if typ.TYPE_CHECKING:
    from pathlib import Path


def _workspace(root: Path) -> dict[str, typ.Any]:
    """Describe the witness lock as Cargo would, with one unused fork.

    Returns
    -------
    dict[str, Any]
        A format 1 document that tests may alter once.
    """
    member, leaf = "path+file:///w#witness@0.1.0", f"{REGISTRY}#smallvec@1.6.0"
    common = {"features": [], "dependencies": [], "deps": []}
    edge = {
        "pkg": leaf,
        "name": "smallvec",
        "dep_kinds": [{"kind": None, "target": None}],
    }
    return {
        "version": 1,
        "workspace_root": str(root),
        "workspace_members": [member],
        "packages": [
            {
                "id": member,
                "name": "witness",
                "version": "0.1.0",
                "source": None,
                "manifest_path": str(root / "Cargo.toml"),
            },
            {
                "id": leaf,
                "name": "smallvec",
                "version": "1.6.0",
                "source": REGISTRY,
                "manifest_path": "/cache/smallvec/Cargo.toml",
            },
        ],
        "resolve": {
            "nodes": [
                common | {"id": member, "dependencies": [leaf], "deps": [edge]},
                common | {"id": leaf, "features": ["union"]},
            ]
        },
    }


class Shop:
    """A stand-in Cargo beside a workspace with the witness lock."""

    def __init__(self, root: Path) -> None:
        """Create a workspace and a Cargo that describes it completely."""
        self.root = root
        self.tree = root / "tree"
        self.tree.mkdir()
        (self.tree / "Cargo.lock").write_bytes(LOCK)
        self.document = _workspace(self.tree)
        self.timeout = 20.0
        self.after = ""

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
        tool = CargoTool(program, self.root / "home", self.timeout)
        return capture_workspace(self.tree, LOCK, tool)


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
    assert f"PATH={shop.root}:/usr/bin" in environment, "rustc cannot be found"


@pytest.mark.parametrize(
    ("after", "problems"),
    [
        ("exit 101", ("cargo-failed",)),
        ("head -c 1048577 /dev/zero >&2", ("cargo-output-limit",)),
        ("sleep 30", ("cargo-timeout",)),
        ("truncate -s 33554433 /proc/self/fd/1", ("cargo-output-limit",)),
        ("echo ']'", ("cargo-metadata-invalid",)),
        ('echo "#" >>"$TREE/Cargo.lock"', ("source-changed",)),
        ('rm "$TREE/Cargo.lock"; exit 1', ("cargo-failed", "source-changed")),
    ],
)
def test_capture_fault(shop: Shop, after: str, problems: tuple[str, ...]) -> None:
    """One fault after an otherwise complete document prevents a receipt."""
    shop.after = after.replace("$TREE", str(shop.tree))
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
def test_unusable_temporary_directory(
    shop: Shop, monkeypatch: pytest.MonkeyPatch, location: str, problem: str
) -> None:
    """The capture neither writes to the source tree nor raises an exception."""
    monkeypatch.setattr(tempfile, "tempdir", str(shop.root / location))
    before = sorted(shop.tree.rglob("*"))
    assert shop.capture().problems == (problem,), "unusable location accepted"
    assert sorted(shop.tree.rglob("*")) == before, "the source tree was changed"


@pytest.mark.parametrize("name", ["config.toml", "config"])
def test_root_configuration(
    shop: Shop, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """Settings in Cargo's own directory are refused before Cargo runs."""
    anchor = shop.root / "anchor"
    (anchor / ".cargo").mkdir(parents=True)
    monkeypatch.setattr(cargo_capture, "_ANCHOR", anchor)
    shop.after = f'pwd >"{shop.root}/ran"'
    assert not shop.capture().problems, "an empty directory was refused"
    assert (shop.root / "ran").read_text(encoding="utf-8") == f"{anchor}\n", (
        "Cargo ran in a directory that is not checked"
    )
    (shop.root / "ran").unlink()
    (anchor / ".cargo" / name).write_text("[build]\n", encoding="utf-8")
    assert shop.capture().problems == ("cargo-configured",), "settings were accepted"
    assert not (shop.root / "ran").exists(), "Cargo ran regardless"


def test_missing_workspace(shop: Shop) -> None:
    """A source directory that does not exist is a named problem."""
    tool = CargoTool(shop.root / "cargo", shop.root)
    captured = capture_workspace(shop.root / "absent", LOCK, tool)
    assert captured == CargoCapture(("source-unreadable",)), "missing tree accepted"


def test_unreadable_lock(shop: Shop) -> None:
    """A document cannot be bound to a lock that has no inventory."""
    (shop.tree / "Cargo.lock").write_bytes(b"version = 4")
    shop.capture()
    tool = CargoTool(shop.root / "cargo", shop.root)
    captured = capture_workspace(shop.tree, b"version = 4", tool)
    assert captured.problems == ("lock-invalid",), "invalid lock accepted"
