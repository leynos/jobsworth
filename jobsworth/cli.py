"""Installed policy validation command.

For example, ``jobsworth policy check policy.toml`` prints a JSON result.
"""

import dataclasses
import json
import pathlib
import sys

import cyclopts

from jobsworth.policy_diagnostics import Diagnostic
from jobsworth.toml_adapter import check_documents

app = cyclopts.App(help="Validate Jobsworth policy documents.")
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
        raise SystemExit(3)


def _read_documents(files: tuple[str, ...]) -> tuple[list[str], list[Diagnostic]]:
    """Preserve input positions even when a document cannot be read.

    Returns
    -------
    tuple[list[str], list[Diagnostic]]
        Texts with placeholders and diagnostics for missing or unreadable inputs.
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


def main() -> None:
    """Run the installed command with a sanitized final error boundary.

    For example, an unexpected runtime failure returns status four without
    publishing an exception value. Standard value and I/O errors emit
    ValueError and OSError respectively on stderr. Other failures emit
    Exception. Interruption returns status 130 without a category.

    Raises
    ------
    SystemExit
        With status four for an unexpected execution failure.
    """
    try:
        app()
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as error:
        print(
            json.dumps({
                "schema_version": 1,
                "valid": False,
                "diagnostics": [
                    dataclasses.asdict(Diagnostic(0, "/", "internal_error"))
                ],
            })
        )
        # Exception subclasses may carry private data even in their names.
        category = next(
            kind for kind in (ValueError, OSError, Exception) if isinstance(error, kind)
        )
        print(category.__qualname__, file=sys.stderr)
        raise SystemExit(4) from error
