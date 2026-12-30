"""Read executable examples from docs/users-guide.md.

Require unique markers immediately above fences with matching delimiters.
The guide checks in test_guide_examples exercise malformed boundaries.
test_docs_refresh and test_policy_entrypoint run the selected examples.
"""

import re
from pathlib import Path

from markdown_it import MarkdownIt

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
