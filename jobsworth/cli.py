"""Define the installed ``jobsworth`` Cyclopts application.

Register inventory reconciliation, policy checks and both explanation
commands. Select the failure format at the parser boundary so that invalid
arguments and exceptional exits cannot expose private discovery inputs.

For example, ``jobsworth policy check policy.toml`` prints a JSON result.
"""

import dataclasses
import json
import pathlib
import sys

import cyclopts

from jobsworth.discover_command import emit_failure, run_discovery
from jobsworth.explain_command import StoreFactory, explain
from jobsworth.policy_diagnostics import Diagnostic
from jobsworth.policy_explain_command import policy_explain
from jobsworth.report_files import ReportFiles
from jobsworth.toml_adapter import check_documents

app = cyclopts.App(help="Discover inputs, validate policy and explain decisions.")
policy = cyclopts.App(name="policy", help="Inspect policy documents without scanning.")
app.command(policy)


@policy.command(name="check")
def check(*files: str) -> None:
    """Validate FILES and emit version-one JSON diagnostics.

    For example, ``jobsworth policy check jobsworth.toml`` returns zero for
    structurally valid policy and three for invalid or unreadable documents.

    Parameters
    ----------
    *files : str
        Policy paths in diagnostic document order.

    Raises
    ------
    SystemExit
        With status 3 for missing, unreadable or invalid documents.
    """
    documents, errors = _read_documents(files)
    unreadable = {error.document for error in errors}
    errors.extend(
        error
        for error in check_documents(documents)
        if error.document not in unreadable
    )
    errors.sort()
    _report_policy(errors, sort_keys=True)
    if errors:
        raise SystemExit(3)


def _read_documents(files: tuple[str, ...]) -> tuple[list[str], list[Diagnostic]]:
    """Read policy inputs in positional order.

    Returns
    -------
    tuple[list[str], list[Diagnostic]]
        Documents and read failures. An unreadable path keeps its index.
    """
    documents = []
    errors = []
    for index, path in enumerate(files):
        try:
            documents.append(pathlib.Path(path).read_text(encoding="utf-8"))
        except OSError, UnicodeError:
            documents.append("")
            errors.append(Diagnostic(index, "/", "unreadable_document"))
    if not files:
        errors.append(Diagnostic(0, "/", "missing_document"))
    return documents, errors


def _report_policy(errors: list[Diagnostic], *, sort_keys: bool) -> None:
    """Emit the existing policy envelope, preserving each caller's key order."""
    print(
        json.dumps(
            {
                "schema_version": 1,
                "valid": not errors,
                "diagnostics": [dataclasses.asdict(error) for error in errors],
            },
            sort_keys=sort_keys,
        )
    )


app.command(run_discovery, name="discover")
_PRIVATE_COMMANDS = (
    app.command(explain),
    app["policy"].command(policy_explain, name="explain"),
)


def _internal_error(error: Exception | SystemExit, *, command: object) -> None:
    """Emit the selected command's fixed error envelope without exception data."""
    if command is run_discovery:
        emit_failure("internal_error")
        return
    if command in _PRIVATE_COMMANDS:
        print("internal_error", file=sys.stderr)
        return
    _policy_failure(error)


def _policy_failure(error: Exception | SystemExit) -> None:
    """Keep the policy JSON result and a fixed category, e.g. OSError."""
    _report_policy([Diagnostic(0, "/", "internal_error")], sort_keys=False)
    # Subclass names may contain private data. Report only fixed categories.
    category = next(
        (kind for kind in (ValueError, OSError) if isinstance(error, kind)), Exception
    )
    print(category.__qualname__, file=sys.stderr)


def _usage_error(error: cyclopts.CycloptsError, *, command: object) -> None:
    """Apply command privacy even when parsing fails before selection.

    Raises
    ------
    SystemExit
        For example, an unknown private option returns three without its value.
    """
    target = error.app.default_command if error.app is not None else None
    if command is run_discovery or target is run_discovery:
        emit_failure("invalid_request")
        raise SystemExit(3) from error
    if command in _PRIVATE_COMMANDS or target in _PRIVATE_COMMANDS:
        print("invalid_request", file=sys.stderr)
        raise SystemExit(3) from error
    print(error, file=sys.stderr)
    raise SystemExit(1) from error


def _registered_prefix(argv: list[str]) -> object:
    """Identify a registered command before the parser can fail.

    Returns
    -------
    object
        The callable, for example run_discovery, or None. Stop at
        the first unregistered token so file names cannot select privacy.
    """
    node = app
    for token in argv:
        if token not in node:
            break
        node = node[token]
        if node.default_command is not None:
            return node.default_command
    return None


def _command_dependencies(
    command: object, store_factory: StoreFactory
) -> dict[str, StoreFactory]:
    """Bind the store factory only to the registered historical reader.

    Returns
    -------
    dict[str, StoreFactory]
        Private arguments outside the parser, empty for policy commands.
    """
    return {"store_factory": store_factory} if command is explain else {}


def _dispatch(argv: list[str], store_factory: StoreFactory) -> None:
    """Apply the diagnostic policy of the command selected by Cyclopts.

    Raises
    ------
    SystemExit
        With a fixed status and no private data, for example four on failure.
    """
    command: object = None
    try:
        command = _registered_prefix(argv)
        command, bound, _ = app.parse_args(argv, print_error=False, exit_on_error=False)
        dependencies = _command_dependencies(command, store_factory)
        command(*bound.args, **bound.kwargs, **dependencies)
    except cyclopts.CycloptsError as error:
        _usage_error(error, command=command)
    except SystemExit as error:
        if not isinstance(error.code, str):
            raise
        _internal_error(error, command=command)
        raise SystemExit(4) from error
    except Exception as error:
        _internal_error(error, command=command)
        raise SystemExit(4) from error


def run(argv: list[str], *, store_factory: StoreFactory = ReportFiles) -> int:
    """Dispatch an explicit argument vector using Cyclopts command selection.

    Returns
    -------
    int
        For example, an incomplete explanation returns two and an interruption
        returns 130. The vector excludes the executable name.
    """
    try:
        _dispatch(argv, store_factory)
    except KeyboardInterrupt:
        return 130
    except SystemExit as error:
        return int(error.code or 0)
    return 0


def main() -> None:
    """Forward process arguments once and exit with the command result.

    For example, a successful recorded explanation exits with status zero.
    """
    sys.exit(run(sys.argv[1:]))
