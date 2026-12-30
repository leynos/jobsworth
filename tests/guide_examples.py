"""Read executable examples from docs/users-guide.md.

Require unique markers immediately above fences with matching delimiters.
The guide checks in test_guide_examples exercise malformed boundaries.
test_docs_refresh and test_policy_entrypoint run the selected examples.
"""

import importlib.util
import re
import typing as typ
from pathlib import Path

from markdown_it import MarkdownIt

if typ.TYPE_CHECKING:
    from types import ModuleType

_GUIDE = Path(__file__).resolve().parents[1] / "docs/users-guide.md"
_MARKER = re.compile(r"<!-- tested-example: ([a-z0-9-]+) -->")


def examples(document: str) -> dict[str, str]:
    """Collect marked examples, rejecting ambiguity before running any.

    Returns
    -------
    dict[str, str]
        Published code keyed by stable identifier.

    Raises
    ------
    ValueError
        A fence lacks a marker, a unique identifier or a closing delimiter.
    """
    lines = document.splitlines()
    result: dict[str, str] = {}
    for token in MarkdownIt().parse(document):
        if token.type != "fence" or token.map is None:
            continue
        start, end = token.map
        key = _checked_identifier(lines, start, end, token.markup)
        if key in result:
            msg = f"Duplicate example identifier: {key}"
            raise ValueError(msg)
        result[key] = token.content
    return result


def example(identifier: str) -> str:
    """Read one example, for instance the local authority Python program.

    Returns
    -------
    str
        The fenced code including its final newline.
    """
    return examples(_GUIDE.read_text(encoding="utf-8"))[identifier]


def _checked_identifier(lines: list[str], start: int, end: int, markup: str) -> str:
    """Require the stable marker on the line directly above a fence.

    Returns
    -------
    str
        The identifier without its comment delimiters.

    Raises
    ------
    ValueError
        The marker or closing fence is missing.
    """
    marker = _MARKER.fullmatch(lines[start - 1]) if start else None
    if not marker:
        msg = f"Missing example identifier at line {start + 1}"
        raise ValueError(msg)
    # MarkdownIt also emits a fence token when the document ends inside it.
    closing = rf" {{0,3}}{re.escape(markup)}{re.escape(markup[0])}*[ \t]*"
    if end <= start + 1 or not re.fullmatch(closing, lines[end - 1]):
        msg = f"Missing matching closing fence: {marker[1]}"
        raise ValueError(msg)
    return marker[1]


def run_example(directory: Path, name: str, **inputs: object) -> ModuleType:
    """Run a trusted guide example with supplied application inputs.

    Returns
    -------
    ModuleType
        The executed module, including results such as
        `run_example(tmp_path, "https-authority").selection` under test mocks.

    Raises
    ------
    ImportError
        Python cannot load the temporary program.
    """
    script = directory / "guide.py"
    script.write_text(example(name), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("guide", script)
    if spec is None or spec.loader is None:
        msg = "Cannot load the guide example"
        raise ImportError(msg)
    module = importlib.util.module_from_spec(spec)
    vars(module).update(inputs)
    spec.loader.exec_module(module)
    return module
