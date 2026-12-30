"""Decode bounded JSON and YAML documents for JavaScript inventories.

The npm and pnpm adapters share these decoders. MAX_BYTES bounds input,
MAX_DEPTH bounds nesting, MAX_ITEMS bounds traversal and the value layer limits
individual strings before the adapters build their package graphs.
"""

import json
import typing as typ

import yaml

from jobsworth.js_graph import InventoryError, require
from jobsworth.js_values import text

type Document = dict[str, object]
MAX_BYTES = 4 * 1024 * 1024
MAX_DEPTH = 48
MAX_ITEMS = 100_000


def mapping(value: object) -> Document:
    """Narrow a decoded object, for example mapping({}) returns {}.

    Parameters
    ----------
    value : object
        Decoded value expected to be a JSON object.

    Returns
    -------
    Document
        A dictionary with string keys.

    Raises
    ------
    InventoryError
        If the supplied value violates the profile.
    """
    if not isinstance(value, dict):
        raise InventoryError("malformed")
    return typ.cast("Document", value)


def unique_pairs(items: list[tuple[str, object]]) -> Document:
    """Reject repeated keys, even when both associated values are equal.

    For example, unique_pairs([("app", 1)]) returns {"app": 1}.

    Parameters
    ----------
    items : list[tuple[str, object]]
        Key and value pairs in document order.

    Returns
    -------
    Document
        The resulting mapping without duplicate keys.

    Notes
    -----
    Repeated keys propagate InventoryError from require.
    """
    result = dict(items)
    require(len(items) == len(result), "duplicate-key")
    return result


def _yaml(node: yaml.Node, depth: int) -> object:
    """Project plain YAML nodes to simple values, preserving version strings.

    Returns
    -------
    object
        The scalar, sequence or mapping value.
    """
    require(depth <= MAX_DEPTH, "limit")
    match node:
        case yaml.MappingNode():
            return unique_pairs([
                (text(_yaml(key, depth + 1)), _yaml(value, depth + 1))
                for key, value in node.value
            ])
        case yaml.SequenceNode():
            return [_yaml(child, depth + 1) for child in node.value]
        case _:
            return node.value


def _load_yaml(raw: str) -> object:
    """Disallow explicit tags, aliases and anchors before composing nodes.

    Returns
    -------
    object
        Plain values without aliases or constructor dispatch.

    Raises
    ------
    InventoryError
        If the supplied value violates the profile.
    """
    for index, event in enumerate(yaml.parse(raw, Loader=yaml.BaseLoader)):
        require(index < MAX_ITEMS, "limit")
        require(not getattr(event, "anchor", None) and not getattr(event, "tag", None))
    root = yaml.compose(raw, Loader=yaml.BaseLoader)
    if root is None:
        raise InventoryError("malformed")
    return _yaml(root, 0)


def _check_size(value: object, depth: int = 0) -> int:
    """Count nested values with a depth ceiling, for example {} costs one.

    Returns
    -------
    int
        The number of visited values.
    """
    require(depth <= MAX_DEPTH, "limit")
    match value:
        case dict():
            children = value.values()
        case list():
            children = value
        case _:
            return 1
    return 1 + sum(_check_size(item, depth + 1) for item in children)


def _invalid_number(_token: str) -> None:
    """Reject non-JSON number tokens like NaN."""
    require(condition=False)


def decode(raw: bytes, *, is_yaml: bool = False) -> Document:
    """Decode one mapping, for example decode(b'{}') returns {}.

    Parameters
    ----------
    raw : bytes
        UTF-8 document bytes.
    is_yaml : bool
        Select the restricted YAML reader instead of JSON.

    Returns
    -------
    Document
        The validated mapping.

    Raises
    ------
    InventoryError
        If the supplied value violates the profile.
    """
    require(len(raw) <= MAX_BYTES, "limit")
    try:
        data = raw.decode("utf-8")
        value = (
            _load_yaml(data)
            if is_yaml
            else json.loads(
                data, object_pairs_hook=unique_pairs, parse_constant=_invalid_number
            )
        )
        require(_check_size(value) <= MAX_ITEMS, "limit")
        return mapping(value)
    except InventoryError:
        raise
    except ValueError, RecursionError, yaml.YAMLError:
        raise InventoryError("malformed") from None
