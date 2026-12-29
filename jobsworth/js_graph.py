"""Classify installed package slots by workspace and dependency category."""

import dataclasses
import re

from jobsworth.js_wire import InventoryError, require

MAX_EDGES = 20_000
MAX_STATES = 50_000


@dataclasses.dataclass(frozen=True, slots=True)
class Package:
    """Preserve one installed slot, for example node_modules/app."""

    slot: str
    name: str
    version: str
    source: str | None
    integrity: str | None


@dataclasses.dataclass(frozen=True, slots=True)
class Occurrence:
    """Bind a slot to one workspace and category, for example tools/dev."""

    owner: str
    category: str
    package: Package


@dataclasses.dataclass(frozen=True, slots=True)
class Inventory:
    """Keep structural errors and evidence gaps visible beside known rows."""

    rows: tuple[Occurrence, ...] = ()
    errors: tuple[str, ...] = ()


@dataclasses.dataclass(slots=True)
class Graph:
    """Build bounded exact adjacency before freezing the inventory."""

    packages: dict[str, Package] = dataclasses.field(default_factory=dict)
    edges: dict[str, set[str]] = dataclasses.field(default_factory=dict)
    seeds: dict[tuple[str, str], set[str]] = dataclasses.field(default_factory=dict)
    gaps: set[str] = dataclasses.field(default_factory=set)
    count: int = 0

    def add(self, parent: str | tuple[str, str], slot: str | None) -> None:
        """Register an edge, for example add((".", "dev"), "app@1.0.0")."""
        self.count += 1
        require(self.count <= MAX_EDGES, "limit")
        if slot is None:
            self.gaps.add("missing-edge")
        elif isinstance(parent, str):
            self.edges.setdefault(parent, set()).add(slot)
        else:
            self.seeds.setdefault(parent, set()).add(slot)

    def _walk(self, seeds: set[str], remaining: int) -> set[str]:
        """Compute reachable slots, for example a self-loop adds one slot.

        Returns
        -------
        The reachable slot identifiers.
        """
        seen = seeds.copy()
        pending = list(seeds)
        while pending:
            require(len(seen) <= remaining, "limit")
            unseen = self.edges.get(pending.pop(), set()) - seen
            seen.update(unseen)
            pending.extend(unseen)
        return seen

    def inventory(self) -> Inventory:
        """Report sorted rows, retaining both paths when a slot is shared.

        Returns
        -------
        Sorted occurrences and all evidence gaps.
        """
        rows: list[Occurrence] = []
        used: set[str] = set()
        for (owner, category), seeds in sorted(self.seeds.items()):
            slots = self._walk(seeds, MAX_STATES - len(rows))
            used.update(slots)
            rows.extend(
                Occurrence(owner, category, self.packages[key]) for key in sorted(slots)
            )
        if self.packages.keys() - used:
            self.gaps.add("orphan-slot")
        if not rows:
            self.gaps.add("empty")
        return Inventory(tuple(rows), tuple(sorted(self.gaps)))

    def register(self, item: Package) -> None:
        """Retain known identities even when a registry URL is missing."""
        if item.source is None:
            self.gaps.add("missing-source")
        if item.integrity is None:
            self.gaps.add("missing-integrity")
        self.packages[item.slot] = item


def _optional(raw: object, pattern: str) -> str | None:
    """Distinguish absent metadata from unsupported syntax.

    Returns
    -------
    The validated field, or None for absent evidence.

    Raises
    ------
    InventoryError
        If the declaration does not match the admitted format.
    """
    if raw is None:
        return None
    if not isinstance(raw, str) or not re.fullmatch(pattern, raw):
        raise InventoryError("unsupported-feature")
    return raw


def source(raw: object) -> str | None:
    """Accept an exact HTTPS tarball URL without user info or query data.

    Returns
    -------
    The original URL or None when absent.
    """
    url = _optional(raw, r"https://[A-Za-z0-9.-]+/[A-Za-z0-9._~@/+-]+")
    if url is not None:
        require(not {"..", "."}.intersection(url.split("/")), "unsupported-feature")
    return url


def integrity(raw: object) -> str | None:
    """Retain single SHA-512 SRI declarations without asserting verification.

    Returns
    -------
    The integrity declaration or None when absent.
    """
    return _optional(raw, r"sha512-[a-zA-Z0-9+/]{86}==")
