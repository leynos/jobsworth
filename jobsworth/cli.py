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


def _is_explanation() -> bool:
    """Identify both private explanation commands before argument decoding.

    Returns
    -------
    bool
        True for either form, for example ``policy explain --config FILE``.
    """
    return sys.argv[1:2] == ["explain"] or sys.argv[1:3] == ["policy", "explain"]


def _dispatch() -> None:
    """Keep parser failures private for explain, including unknown options."""
    if _is_explanation():
        app(sys.argv[1:], print_error=False, exit_on_error=False)
    else:
        app()


def main() -> None:
    """Run the installed command with a sanitized final error boundary.

    For example, an unexpected runtime failure returns status four without
    publishing an exception value. Interruption returns status 130.

    Raises
    ------
    SystemExit
        With status four for an unexpected execution failure.
    """
    try:
        _dispatch()
    except cyclopts.CycloptsError:
        print("invalid_request", file=sys.stderr)
        sys.exit(3)
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as error:
        if _is_explanation():
            print("internal_error", file=sys.stderr)
            raise SystemExit(4) from error
        print(
            json.dumps({
                "schema_version": 1,
                "valid": False,
                "diagnostics": [
                    dataclasses.asdict(Diagnostic(0, "/", "internal_error"))
                ],
            })
        )
        raise SystemExit(4) from error
