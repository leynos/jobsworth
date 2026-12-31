"""Capture the resolved dependency graph behind one Cargo lock.

capture_workspace runs ``cargo metadata`` offline with a locked resolution and
returns the raw document with the selection that it describes. The selection
covers every workspace member, feature, platform and dependency kind, because
a narrower choice could understate where a vulnerable package is used.

Cargo itself supplies the package inventory. The lock is the only independent
check on it, so the operator must choose a trustworthy Cargo executable.
"""

import dataclasses as dc
import hashlib
import os
import tempfile
import typing as typ
from pathlib import Path

from jobsworth.cargo_domain import Capture, CargoPackage, CargoSelection
from jobsworth.cargo_graph import inspect_binding
from jobsworth.cargo_json import decode_metadata
from jobsworth.cargo_lock import inventory
from jobsworth.source_files import is_current, member_state, read_member
from jobsworth.tool_runs import ToolCall, resolve_staging, run_tool, staging_location

METADATA_LIMIT = 32 * 1024 * 1024
_TIMEOUT = 300.0
_ANCHOR = Path("/")
_PLATFORM = "all"
_ARGUMENTS = (
    "metadata",
    "--format-version=1",
    "--locked",
    "--offline",
    "--all-features",
)


@dc.dataclass(frozen=True, slots=True)
class CargoTool:
    """Operator-supplied Cargo files.

    Attributes
    ----------
    program : Path
        Cargo from a real toolchain directory, with ``rustc`` beside it. A
        rustup proxy fails because the capture has no home directory.
    home : Path
        Cargo home holding the packages named by the lock.
    timeout : float
        Seconds allowed for one capture.
    staging : Path
        Where private temporary directories are created, by default TMPDIR.
    """

    program: Path
    home: Path
    timeout: float = _TIMEOUT
    staging: Path = dc.field(default_factory=staging_location)


@dc.dataclass(frozen=True, slots=True)
class CargoCapture:
    """Everything one attempt produced. Only an empty problem list is usable.

    Attributes
    ----------
    problems : tuple[str, ...]
        Static names, for example ``cargo-failed``.
    metadata : bytes or None
        Original document, even when it could not be bound.
    receipt : Capture or None
        The selection and document digest, present only without problems.
    """

    problems: tuple[str, ...]
    metadata: bytes | None = None
    receipt: Capture | None = None


def _describe(raw: bytes, lock_digest: str) -> CargoSelection:
    """State which resolution the document claims to describe.

    Fields are copied without checks, because inspect_binding applies the
    strict schema to the same document before a receipt is issued.

    Returns
    -------
    CargoSelection
        The full workspace selection, for example with no single platform.
    """
    document = typ.cast("dict[str, typ.Any]", decode_metadata(raw))
    nodes = document["resolve"]["nodes"]
    features = {node["id"]: frozenset(node["features"]) for node in nodes}
    return CargoSelection(
        workspace_root=document["workspace_root"],
        roots=frozenset(document["workspace_members"]),
        platform=_PLATFORM,
        features=frozenset(),
        lock_digest=lock_digest,
        packages=frozenset(
            CargoPackage(
                identifier=item["id"],
                name=item["name"],
                version=item["version"],
                source=item["source"],
                manifest_path=item["manifest_path"],
                features=features[item["id"]],
            )
            for item in document["packages"]
        ),
        all_features=True,
    )


def _bind(raw: bytes, root: Path, lock: bytes) -> CargoCapture:
    """Validate a document against the audited workspace and its lock.

    Returns
    -------
    CargoCapture
        A receipt, or the first reason that none can be issued.
    """
    rows = inventory(lock)
    if rows is None:
        return CargoCapture(("lock-invalid",), raw)
    try:
        selection = _describe(raw, rows.digest)
    except ValueError, TypeError, KeyError, RecursionError:
        return CargoCapture(("cargo-metadata-invalid",), raw)
    receipt = Capture(selection, hashlib.sha256(raw).hexdigest())
    if isinstance(inspect_binding(raw, selection, receipt), str):
        return CargoCapture(("cargo-metadata-invalid",), raw)
    # A member of a larger workspace has another lock than the one audited.
    if selection.workspace_root != str(root):
        return CargoCapture(("cargo-workspace-mismatch",), raw)
    locked = {(row.name, row.version, row.source) for row in rows.rows}
    resolved = {(item.name, item.version, item.source) for item in selection.packages}
    # Cargo may lock optional packages that no feature can enable.
    if not resolved <= locked:
        return CargoCapture(("cargo-lock-mismatch",), raw)
    return CargoCapture((), raw, receipt)


def _run(
    work: Path, root: Path, tool: CargoTool
) -> tuple[bytes | None, tuple[str, ...]]:
    """Run Cargo from the root directory, so no project setting applies.

    Cargo reads configuration from its working directory and every parent.
    Other users could add some above a temporary directory, but not to the root.

    Returns
    -------
    tuple[bytes | None, tuple[str, ...]]
        The document, if one was written, and any execution problems.
    """
    program = tool.program.absolute()
    call = ToolCall(
        label="cargo",
        program=program,
        arguments=(*_ARGUMENTS, f"--manifest-path={root / 'Cargo.toml'}"),
        environment=(
            ("PATH", f"{program.parent}:/usr/bin"),
            ("HOME", "/nonexistent"),
            ("CARGO_HOME", str(tool.home)),
            # Otherwise Cargo writes to an existing target directory.
            ("CARGO_CACHE_RUSTC_INFO", "0"),
        ),
        directory=_ANCHOR,
        timeout=tool.timeout,
        output_limit=METADATA_LIMIT,
    )
    failure = run_tool(call, work / "metadata.json", work / "stderr")
    if failure is not None:
        return None, (failure,)
    return read_member(work, "metadata.json", METADATA_LIMIT), ()


def _run_privately(
    root: Path, source: Path, tool: CargoTool
) -> tuple[bytes | None, tuple[str, ...]]:
    """Own Cargo's directory, reporting a failure to create or remove it.

    Returns
    -------
    tuple[bytes | None, tuple[str, ...]]
        The run's result, or no document and, for example, "cargo-setup-failed".
    """
    staging = resolve_staging(tool.staging, source, "cargo")
    if isinstance(staging, str):
        return None, (staging,)
    try:
        # Cargo reads settings from its home and writes lock files there.
        home = tool.home.resolve()
        if home.is_relative_to(source):
            return None, ("cargo-home-in-source",)
        # Others may be able to write inside /.cargo, but only root can create it.
        if os.path.lexists(_ANCHOR / ".cargo"):
            return None, ("cargo-configured",)
        with tempfile.TemporaryDirectory(
            prefix="jobsworth-cargo-", dir=staging
        ) as temporary:
            return _run(Path(temporary), root, dc.replace(tool, home=home))
    except OSError:
        return None, ("cargo-setup-failed",)


def capture_workspace(
    root: Path, lock: bytes, tool: CargoTool, source: Path
) -> CargoCapture:
    """Capture one workspace, for example reporting a stale lock as a failure.

    Parameters
    ----------
    root : Path
        Workspace directory holding ``Cargo.toml`` and ``Cargo.lock``.
    lock : bytes
        Lock contents already read from the workspace.
    tool : CargoTool
        Local Cargo and its package cache. Nothing is downloaded.
    source : Path
        Whole audited tree, which can be larger than the workspace. Cargo's
        home and temporary files must be outside it.

    Returns
    -------
    CargoCapture
        The document and its receipt if ``problems`` is empty.
    """
    try:
        workspace, tree = root.resolve(strict=True), source.resolve(strict=True)
    except OSError:
        return CargoCapture(("source-unreadable",))
    if not workspace.is_relative_to(tree):
        return CargoCapture(("source-unreadable",))
    before = member_state(workspace, "Cargo.lock")
    raw, problems = _run_privately(workspace, tree, tool)
    if not is_current(workspace, "Cargo.lock", lock, before):
        problems = (*problems, "source-changed")
    if raw is None or problems:
        return CargoCapture(problems, raw)
    return _bind(raw, workspace, lock)
