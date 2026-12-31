"""Arrange a whole audit from stand-in tools for the command and guide tests.

The witness workspace has one locked dependency with one finding, and one
reviewed exception accepts exactly that finding. Tests start from this passing
arrangement and change one thing. The policy and command come from the users'
guide, so its examples are tested as published.
"""

import datetime as dt
import json
import shlex
import string
import typing as typ

import pytest
from fixtures.trivy_witness import FEED, REGISTRY, finding, report, result, workspace

from jobsworth import audit_command, cli
from jobsworth.source_files import file_digest
from jobsworth.trivy_collection import ScannerPin
from tests.guide_examples import example
from tests.tool_support import edit, stand_in

if typ.TYPE_CHECKING:
    from pathlib import Path


EXPIRY = dt.datetime(2027, 1, 1, tzinfo=dt.UTC)
NOW = EXPIRY - dt.timedelta(days=1)
ROWS = (("smallvec", "1.6.0"), ("witness", "0.1.0"))
FOUND = report(result(ROWS, finding()))
CLEAN = report(result(ROWS))
LOCK = f"""version = 4

[[package]]
name = "smallvec"
version = "1.6.0"
source = "{REGISTRY}"

[[package]]
name = "witness"
version = "0.1.0"
dependencies = ["smallvec"]
"""
CONFIGURATION = example("audit-configuration")
LEDGER = example("audit-ledger")


class AuditBench:
    """A directory laid out as the users' guide describes."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Write every input, then pin the stand-in scanner and the clock."""
        self.root = root
        self.readings: list[bool] = []
        self._monkeypatch = monkeypatch
        for name in ("policy", "source", "trivy-db/db", "tools", "toolchain/bin"):
            (root / name).mkdir(parents=True)
        (root / "evidence").mkdir(mode=0o700)
        self.source = self.workspace = root / "source"
        self.home = root / "cargo-home"
        (self.source / "Cargo.lock").write_text(LOCK, encoding="utf-8")
        (self.source / "Cargo.toml").write_text("[package]\n", encoding="utf-8")
        self.configuration = root / "policy" / "jobsworth.toml"
        self.configuration.write_text(CONFIGURATION, encoding="utf-8")
        self.ledger = root / "policy" / "exceptions.toml"
        self.ledger.write_text(LEDGER, encoding="utf-8")
        database = root / "trivy-db" / "db"
        (database / "metadata.json").write_text(json.dumps(FEED), encoding="utf-8")
        (database / "trivy.db").write_bytes(b"advisories")
        (database / "trivy.db").chmod(0o600)
        self.trivy()
        self.cargo()
        self.set_clock(NOW)

    def trivy(self, native: bytes = FOUND, after: str = "") -> None:
        """Report prepared bytes, note the run, then do something further."""
        (self.root / "report").write_bytes(native)
        body = f'touch "{self.root}/ran"\ncp "{self.root}/report" ../report.json'
        program = stand_in(self.root / "tools" / "trivy", f"{body}\n{after}")
        pin = ScannerPin("0.77.0", file_digest(program, 4096))
        self._monkeypatch.setattr(audit_command, "TRIVY", pin)

    def cargo(self, after: str = "") -> None:
        """Describe the workspace, note the run, then go further."""
        document = json.dumps(workspace(self.workspace))
        (self.root / "metadata").write_text(document, encoding="utf-8")
        body = f'touch "{self.root}/ran"\ncat "{self.root}/metadata"\n{after}'
        stand_in(self.root / "toolchain" / "bin" / "cargo", body)

    def nest(self) -> None:
        """Move the workspace into a directory of a larger source tree."""
        self.workspace = self.source / "app"
        self.workspace.mkdir()
        for name in ("Cargo.toml", "Cargo.lock"):
            (self.source / name).rename(self.workspace / name)
            edit(self.configuration, f'"{name}"', f'"app/{name}"')
        edit(self.configuration, 'path = "."', 'path = "app"')
        edit(self.ledger, '["."]', '["app"]')
        self.cargo()

    def set_clock(self, instant: dt.datetime) -> None:
        """Fix the host clock, and note whether a tool ran before each reading."""

        def read() -> dt.datetime:
            """Read the fixed clock.

            Returns
            -------
            dt.datetime
                The chosen instant.
            """
            self.readings.append(self.has_run)
            return instant

        self._monkeypatch.setattr(audit_command, "utc_now", read)

    @property
    def has_run(self) -> bool:
        """True once any external tool has started."""
        return (self.root / "ran").exists()

    def arguments(self) -> list[str]:
        """Expand the command that the users' guide publishes.

        Returns
        -------
        list[str]
            Arguments that follow the program name.
        """
        command = string.Template(example("audit-command")).substitute(
            POLICY=self.root / "policy",
            SOURCE=self.source,
            EVIDENCE=self.root / "evidence",
            TRIVY=self.root / "tools" / "trivy",
            TRIVY_CACHE=self.root / "trivy-db",
            CARGO=self.root / "toolchain" / "bin" / "cargo",
            CARGO_HOME=self.home,
        )
        # Unlike a shell, shlex keeps the newline of a continued line.
        program, *arguments = shlex.split(command.replace("\\\n", ""))
        if program != "jobsworth":
            pytest.fail("The guide must run the installed command")
        return arguments

    def audit(self, capsys: pytest.CaptureFixture[str]) -> dict[str, typ.Any]:
        """Run the real command and require its summary to match its status.

        Returns
        -------
        dict[str, Any]
            The printed summary.
        """
        status = cli.run(self.arguments())
        printed = capsys.readouterr()
        if printed.err or str(self.root) in printed.out:
            pytest.fail("The audit reported an error or exposed a host path")
        summary = json.loads(printed.out)
        if summary["status"] != status:
            pytest.fail("The summary and exit status differ")
        return summary


def reasons(summary: dict[str, typ.Any]) -> tuple[int, list[str]]:
    """Reduce a summary to its status and distinct reasons.

    Returns
    -------
    tuple[int, list[str]]
        For example, status 2 with ["cargo_failed"].
    """
    named = {item["reason"] for item in summary["diagnostics"]}
    return summary["status"], sorted(named)
