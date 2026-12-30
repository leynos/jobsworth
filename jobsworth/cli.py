"""Define the installed ``jobsworth`` Cyclopts application.

This module implements ``policy check`` and registers ``explain`` from
``jobsworth.explain_command``. For ``explain``, ``main()`` uses ``_dispatch()``
to suppress parser output and reports sanitized parser and internal errors.

For example, ``jobsworth policy check policy.toml`` prints a JSON result.
"""

import dataclasses
import json
import pathlib
import sys

import cyclopts

from jobsworth.explain_command import explain
from jobsworth.policy_diagnostics import Diagnostic
from jobsworth.policy_explain_command import policy_explain
from jobsworth.toml_adapter import check_documents

app = cyclopts.App(help="Validate Jobsworth policy documents.")
policy = cyclopts.App(name="policy", help="Inspect policy documents without scanning.")
app.command(policy)


@policy.command(name="check")
def check(*files: str) -> None:
    """Validate FILES and emit version-one JSON diagnostics.

    For example, ``jobsworth policy check jobsworth.toml`` returns zero for
    structurally valid policy and three for invalid or unreadable documents.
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
    unreadable = {error.document for error in errors}
    errors.extend(
        error
        for error in check_documents(documents)
        if error.document not in unreadable
    )
    errors.sort()
    print(
        json.dumps(
            {
                "schema_version": 1,
                "valid": not errors,
                "diagnostics": [dataclasses.asdict(error) for error in errors],
            },
            sort_keys=True,
        )
    )
    if errors:
        sys.exit(3)


app.command(explain)
app["policy"].command(policy_explain, name="explain")


def _internal_error(*, private: bool) -> None:
    """Emit the selected command's fixed error envelope without exception data."""
    if private:
        print("internal_error", file=sys.stderr)
        return
    print(
        json.dumps({
            "schema_version": 1,
            "valid": False,
            "diagnostics": [dataclasses.asdict(Diagnostic(0, "/", "internal_error"))],
        })
    )


def _invoke(argv: list[str], *, private: bool) -> None:
    """Let Cyclopts display public errors but suppress private argument values.

    Raises
    ------
    SystemExit
        For example, private invalid arguments exit with status three.
    """
    try:
        app(argv, print_error=not private, exit_on_error=not private)
    except cyclopts.CycloptsError as error:
        print("invalid_request", file=sys.stderr)
        raise SystemExit(3) from error


def _dispatch(argv: list[str]) -> None:
    """Apply the diagnostic policy of the command selected by Cyclopts.

    Raises
    ------
    SystemExit
        With a fixed status and no private data, for example four on failure.
    """
    private = False
    try:
        commands, _, _ = app.parse_commands(argv)
        private = "explain" in commands
        _invoke(argv, private=private)
    except SystemExit as error:
        if not isinstance(error.code, str):
            raise
        _internal_error(private=private)
        raise SystemExit(4) from error
    except Exception as error:
        _internal_error(private=private)
        raise SystemExit(4) from error


def run(argv: list[str]) -> int:
    """Dispatch an explicit argument vector using Cyclopts command selection.

    Returns
    -------
    int
        For example, an incomplete explanation returns two and an interruption
        returns 130. The vector excludes the executable name.
    """
    try:
        _dispatch(argv)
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
