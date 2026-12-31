"""Exercise Trivy collection through real processes and hostile evidence.

Stand-in scanners copy a prepared report, so every fault happens at the same
boundary as in a genuine run.
"""

import json
import tempfile
import typing as typ

import hypothesis as hyp
import pytest
from fixtures.trivy_witness import FEED, FORK, LOCK, REGISTRY, ROWS, finding, result
from fixtures.trivy_witness import report as native
from hypothesis import strategies as st
from pytest_bdd import given, scenario, then, when

from jobsworth import source_files
from jobsworth.cargo_binding import Inventory, Reference
from jobsworth.source_files import file_digest
from jobsworth.trivy_collection import (
    Collection,
    Scanner,
    ScannerPin,
    _check_report,
    collect_lock,
)
from tests.tool_support import stand_in

if typ.TYPE_CHECKING:
    from pathlib import Path

_COMPLETE = native(result(ROWS, finding()))


class Bench:
    """A stand-in scanner with its own database and prepared report."""

    def __init__(self, root: Path) -> None:
        """Create a database and a scanner that succeeds."""
        self.root = root
        self.database = root / "cache" / "db"
        self.database.mkdir(parents=True)
        self.source = root / "source"
        (self.source / "nested").mkdir(parents=True)
        (self.database / "trivy.db").write_bytes(b"advisories")
        (self.database / "trivy.db").chmod(0o600)
        self.describe(FEED)
        self.timeout = 20.0
        self.script()

    def describe(self, metadata: object) -> None:
        """Replace the database description."""
        text = json.dumps(metadata)
        (self.database / "metadata.json").write_text(text, encoding="utf-8")

    def script(self, after: str = "", report: bytes = _COMPLETE) -> None:
        """Copy a report to the requested output, then run further commands."""
        (self.root / "prepared").write_bytes(report)
        body = f'cp "{self.root}/prepared" ../report.json\n{after}'
        self.program = stand_in(self.root / "trivy", body)

    def collect(self, lock: bytes = LOCK) -> Collection:
        """Pin whatever scanner is present and collect one lock.

        Returns
        -------
        Collection
            The real collector's result.
        """
        scanner = Scanner(self.program, self.root / "cache", self.timeout)
        pin = ScannerPin("0.77.0", file_digest(self.program, 4096))
        return collect_lock(lock, self.source, scanner, pin)


@pytest.fixture
def bench(tmp_path: Path) -> Bench:
    """Supply a scanner that yields one complete report.

    Returns
    -------
    Bench
        A passing arrangement that each negative test changes once.
    """
    return Bench(tmp_path)


def test_complete_collection(bench: Bench) -> None:
    """A complete scan keeps native bytes and identifies its database."""
    collected = bench.collect()
    assert (collected.problems, collected.report) == ((), _COMPLETE), "lost evidence"
    assert [item.advisory for item in collected.findings] == ["CVE-2021-25900"], (
        "lost the finding"
    )
    assert collected.feed is not None, "database was not identified"
    assert collected.feed.identity == "trivy-db:2:2026-12-31T07:08:14Z", (
        "wrong database identity"
    )
    assert collected.feed.database == file_digest(bench.database / "trivy.db", 4096), (
        "wrong database digest"
    )


def test_isolated_scan(bench: Bench, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only the lock is staged, and no ambient setting reaches the scanner."""
    monkeypatch.setenv("TRIVY_IGNOREFILE", str(bench.root / "ambient"))
    monkeypatch.chdir(bench.root)
    (bench.root / ".trivyignore").write_text("CVE-2021-25900\n", encoding="utf-8")
    log = bench.root / "log"
    bench.script(
        f'{{ printf "%s\\n" "$@"; echo --; ls -A . ../lock; echo --; env; }} >"{log}"\n'
        f'cp ../lock/Cargo.lock "{bench.root}/scanned"'
    )
    assert bench.collect().problems == (), "the witness scan failed"
    arguments, listing, environment = log.read_text(encoding="utf-8").split("--\n")
    assert {"--config=", "--ignorefile=", "--skip-db-update"} <= {
        *arguments.splitlines()
    }, "an ambient file could change the scan"
    assert listing.split() == [".:", "../lock:", "Cargo.lock"], "unexpected input"
    assert "TRIVY" not in environment, "ambient setting reached the scanner"
    assert (bench.root / "scanned").read_bytes() == LOCK, "scanned a different lock"


@pytest.mark.parametrize(
    ("after", "problems"),
    [
        ("exit 1", ("trivy-failed",)),
        ("head -c 1048577 /dev/zero", ("trivy-output-limit",)),
        ("rm ../report.json", ("report-unreadable",)),
        ("rm ../report.json; exit 1", ("trivy-failed", "report-unreadable")),
        ("truncate -s 40 ../report.json", ("malformed-report",)),
        ("truncate -s 33554433 ../report.json", ("report-unreadable",)),
        ('echo >>"$DB/trivy.db"', ("scanner-changed",)),
        ('mv "$DB/trivy.db" "$DB/moved"', ("scanner-changed",)),
    ],
)
def test_scan_fault(bench: Bench, after: str, problems: tuple[str, ...]) -> None:
    """One fault after an otherwise complete scan makes it incomplete."""
    bench.script(after.replace("$DB", str(bench.database)))
    assert bench.collect().problems == problems, "the fault was not reported"


def test_stalled_scan(bench: Bench) -> None:
    """A deadline is reported even though a whole report was written."""
    bench.script("sleep 30")
    bench.timeout = 0.5
    collected = bench.collect()
    assert collected.problems == ("trivy-timeout",), "stalled scan was accepted"
    assert collected.report == _COMPLETE, "available evidence was discarded"


@pytest.mark.parametrize(
    ("report", "problem"),
    [
        (native(), "missing-result"),
        (native(result(ROWS), Trivy={"Version": "0.77.1"}), "trivy-version"),
        (native(result(ROWS[1:])), "incomplete-inventory"),
    ],
)
def test_silent_fault(bench: Bench, report: bytes, problem: str) -> None:
    """A zero exit does not excuse a report that omits evidence."""
    bench.script(report=report)
    collected = bench.collect()
    assert (collected.problems, collected.report) == ((problem,), report), (
        "a silent fault was accepted"
    )


@pytest.mark.parametrize(
    "metadata",
    [
        [],
        {},
        FEED | {"Version": 3},
        FEED | {"Version": "2"},
        FEED | {"UpdatedAt": "yesterday"},
        FEED | {"UpdatedAt": "2026-12-31T07:08:14"},
        FEED | {"NextUpdate": None},
    ],
)
def test_unidentified_feed(bench: Bench, metadata: object) -> None:
    """The scanner must not run with a database that cannot be named."""
    bench.describe(metadata)
    bench.script(f'touch "{bench.root}/ran"')
    assert bench.collect() == Collection(("feed-invalid",)), "database was accepted"
    assert not (bench.root / "ran").exists(), "the scanner ran regardless"


@pytest.mark.parametrize("name", ["trivy", "cache"])
def test_swapped_link(bench: Bench, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """The verified files are used even if a link moves elsewhere meanwhile."""
    seen = bench.root / "seen"
    bench.script(f'cat ../cache/db/trivy.db >"{seen}"')
    genuine = bench.root / "genuine"
    (bench.root / name).rename(genuine)
    (bench.root / name).symlink_to(genuine)
    impostor = bench.root / "impostor"
    (impostor / "db").mkdir(parents=True)
    (impostor / "db" / "trivy.db").write_bytes(b"nothing")
    if name == "trivy":
        impostor = stand_in(bench.root / "other", f'echo swapped >"{seen}"')

    def swing(path: Path, limit: int) -> str:
        """Verify a file, then point the operator's link at the impostor.

        Returns
        -------
        str
            The digest of the file that was verified.
        """
        verified = file_digest(path, limit)
        if verified == expected:
            (bench.root / name).unlink()
            (bench.root / name).symlink_to(impostor)
        return verified

    expected = file_digest(
        genuine if name == "trivy" else genuine / "db/trivy.db", 4096
    )
    pin = ScannerPin("0.77.0", file_digest(bench.program, 4096))
    monkeypatch.setattr(source_files, "file_digest", swing)
    collected = collect_lock(
        LOCK, bench.source, Scanner(bench.program, bench.root / "cache"), pin
    )
    assert (bench.root / name).resolve() == impostor, "the link was never moved"
    assert not collected.problems, "verified files were refused"
    assert seen.read_bytes() == b"advisories", "an unverified file was used"


@pytest.mark.parametrize("name", ["trivy", "cache/db/trivy.db"])
def test_rewritten_file(
    bench: Bench, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """A write into a verified file, unlike a swap, needs a second check."""
    written = bench.root / name
    expected = file_digest(written, 4096)

    def rewrite(path: Path, limit: int) -> str:
        """Verify a file, then add to the same inode.

        Returns
        -------
        str
            The digest from before the write.
        """
        verified = file_digest(path, limit)
        if verified == expected:
            with written.open("ab") as stream:
                stream.write(b"\n")
        return verified

    monkeypatch.setattr(source_files, "file_digest", rewrite)
    scanner = Scanner(bench.program, bench.root / "cache")
    pin = ScannerPin("0.77.0", file_digest(bench.program, 4096))
    assert collect_lock(LOCK, bench.source, scanner, pin).problems == (
        "scanner-changed",
    ), "the write went unnoticed"


@pytest.mark.parametrize(
    ("location", "problem"),
    [("source/nested", "temporary-in-source"), ("absent", "trivy-setup-failed")],
)
def test_unusable_temporary_directory(
    bench: Bench, monkeypatch: pytest.MonkeyPatch, location: str, problem: str
) -> None:
    """The scan neither writes to the source tree nor raises an exception."""
    monkeypatch.setattr(tempfile, "tempdir", str(bench.root / location))
    bench.script(f'touch "{bench.root}/ran"')
    assert bench.collect() == Collection((problem,)), "unusable location accepted"
    assert not (bench.root / "ran").exists(), "the scanner ran regardless"


def test_missing_database(bench: Bench) -> None:
    """Metadata alone does not identify any advisories."""
    (bench.database / "trivy.db").unlink()
    assert bench.collect().problems == ("feed-invalid",), "missing database accepted"


def test_unpinned_scanner(bench: Bench) -> None:
    """Another executable is refused before it can run."""
    bench.script(f'touch "{bench.root}/ran"')
    scanner = Scanner(bench.program, bench.root / "cache")
    assert collect_lock(LOCK, bench.source, scanner).problems == ("trivy-unpinned",), (
        "an unknown executable was accepted"
    )
    assert not (bench.root / "ran").exists(), "an unknown executable ran"
    bench.program.unlink()
    assert collect_lock(LOCK, bench.source, scanner).problems == ("trivy-unusable",), (
        "a missing executable was accepted"
    )


@pytest.mark.parametrize("lock", [b"", b"version = 4", LOCK + b"[["])
def test_invalid_lock(bench: Bench, lock: bytes) -> None:
    """A lock that cannot be read is incomplete rather than clean."""
    assert bench.collect(lock).problems == ("lock-invalid",), "invalid lock accepted"


_NAMES = st.sampled_from(["alpha", "beta", "gamma"])
_KEYS = st.builds(
    Reference,
    _NAMES,
    st.sampled_from(["1.0.0", "2.0.0"]),
    st.sampled_from([FORK, REGISTRY]),
)


def test_dropped_twin() -> None:
    """Losing one of two equal rows is noticed without generated examples."""
    rows = frozenset(Reference("alpha", "1.0.0", item) for item in (FORK, REGISTRY))
    lock, pin = Inventory("a" * 64, rows), ScannerPin("0.77.0", "")
    listed = ("alpha", "1.0.0")
    outcomes = [
        _check_report(native(result((listed,) * count)), lock, pin)[1]
        for count in (1, 2, 3)
    ]
    assert outcomes == [("incomplete-inventory",), (), ("incomplete-inventory",)], (
        "a twin was merged"
    )


@hyp.given(rows=st.frozensets(_KEYS, min_size=1), data=st.data())
def test_inventory_multiset(rows: frozenset[Reference], data: st.DataObject) -> None:
    """Every single change to the listed packages is noticed.

    Rows include two sources of one version, which a set would merge.
    """
    lock = Inventory("a" * 64, rows, frozenset())
    listed = [(row.name, row.version) for row in rows]
    pin = ScannerPin("0.77.0", "")
    shuffled = data.draw(st.permutations(listed))
    assert _check_report(native(result(tuple(shuffled))), lock, pin) == ((), ()), (
        "a complete inventory was refused"
    )
    index = data.draw(st.integers(0, len(shuffled) - 1))
    edit = data.draw(st.sampled_from(["drop", "repeat", "change", "add"]))
    hyp.event(edit)
    name, version = shuffled[index]
    changed = {
        "drop": [*shuffled[:index], *shuffled[index + 1 :]],
        "repeat": [*shuffled, (name, version)],
        "change": [*shuffled[:index], (name, "9.0.0"), *shuffled[index + 1 :]],
        "add": [*shuffled, ("delta", version)],
    }[edit]
    reason = "incomplete-inventory" if changed else "malformed-package"
    assert _check_report(native(result(tuple(changed))), lock, pin) == (
        (),
        (reason,),
    ), "a changed inventory was accepted"


@scenario(
    "features/trivy_collection.feature", "A silent partial scan is not a clean scan"
)
def test_partial_scan() -> None:
    """Bind the operator's view of a scanner that skipped a package."""


@given(
    "a scanner that exits successfully without listing one locked package",
    target_fixture="partial",
)
def partial(bench: Bench) -> bytes:
    """Prepare a report without the workspace package.

    Returns
    -------
    bytes
        The report that the scanner writes.
    """
    report = native(result(ROWS[:-1]))
    bench.script(report=report)
    return report


@when("the lock is collected", target_fixture="collected")
def collected(bench: Bench, partial: bytes) -> Collection:
    """Run the scanner over the whole lock.

    Returns
    -------
    Collection
        The evidence and its problems.
    """
    assert partial, "the scanner has nothing to report"
    return bench.collect()


@then("the native report is kept unchanged")
def kept(collected: Collection, partial: bytes) -> None:
    """Keep the original bytes available for diagnosis."""
    assert collected.report == partial, "native bytes changed"


@then("the collection reports an incomplete inventory")
def incomplete(collected: Collection) -> None:
    """No findings must not be mistaken for no problems."""
    assert collected.problems == ("incomplete-inventory",), "partial scan accepted"
