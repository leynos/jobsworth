"""Validate admitted ranges using the installed semantic version library.

Use version to validate exact slot versions. Use satisfies to check a locked
version against a wildcard (*), caret (^), tilde (~) or digit-led exact
request. Validate the selector even when the slot is missing. Both lock
adapters use js_values.text to bound inputs and js_graph.require to report
rejections consistently.
"""

import semantic_version

from jobsworth.js_graph import require
from jobsworth.js_values import text


def version(value: object) -> str:
    """Validate an exact SemVer value, for example 1.2.3.

    Parameters
    ----------
    value : object
        Candidate full semantic version.

    Returns
    -------
    str
        The exact supplied version.
    """
    result = text(value)
    require(semantic_version.validate(result), "unsupported-feature")
    return result


def _selector(value: object) -> semantic_version.NpmSpec:
    """Admit bounded simple ranges, for example ^1.0.0.

    Parameters
    ----------
    value : object
        Dependency request in the supported range subset.

    Returns
    -------
    semantic_version.NpmSpec
        Internal comparator for one dependency declaration.
    """
    spec = text(value)
    require(spec == "*" or spec[0] in "^~0123456789", "unsupported-feature")
    if spec != "*":
        version(spec.removeprefix("^").removeprefix("~"))
    return semantic_version.NpmSpec(spec)


def satisfies(actual: str | None, spec: object) -> None:
    """Reject a pinned version outside its declared range.

    Parameters
    ----------
    actual : str | None
        Missing slots still require a valid request.
    spec : object
        Declared dependency request.
    """
    comparator = _selector(spec)
    if actual is not None:
        require(comparator.match(semantic_version.Version(actual)), "conflict")
