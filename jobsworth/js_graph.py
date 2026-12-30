"""Classify installed package slots by workspace and dependency category.

Both lock adapters build a Graph and freeze its reachable rows into Inventory.
The workspace and wire modules share require and InventoryError with them
to preserve a single rejection vocabulary.
"""

import dataclasses


class InventoryError(ValueError):
    """Report one stable failure code without echoing the document."""


def require(condition: object, code: str = "malformed") -> None:
    """Reject invalid facts, for example require(False, "ownership").

    Parameters
    ----------
    condition : object
        Predicate that must hold.
    code : str
        Stable diagnostic for a false predicate.

    Raises
    ------
    InventoryError
        If the supplied value violates the profile.
    """
    if not condition:
        raise InventoryError(code)


MAX_EDGES = 20_000
MAX_STATES = 50_000


@dataclasses.dataclass(frozen=True, slots=True)
class Package:
    """Preserve an opaque slot identifier independently of package identity.

    Attributes
    ----------
    slot : str
        Exact installation path or snapshot key.
    name : str
        Canonical package identifier.
    version : str
        Resolved semantic version.
    source : str | None
        Tarball URL when supplied.
    integrity : str | None
        Declared integrity evidence when supplied.
    """

    slot: str
    name: str
    version: str
    source: str | None
    integrity: str | None


@dataclasses.dataclass(frozen=True, slots=True)
class Occurrence:
    """Bind a slot to one workspace and category, for example tools/dev.

    Attributes
    ----------
    owner : str
        Workspace path or dot for the root.
    category : str
        Runtime or development classification.
    package : Package
        Installed identity reached from the owner.
    """

    owner: str
    category: str
    package: Package


@dataclasses.dataclass(frozen=True, slots=True)
class Inventory:
    """Keep structural errors and evidence gaps visible beside known rows.

    Attributes
    ----------
    rows : tuple[Occurrence, ...]
        Stable owner and category projections.
    errors : tuple[str, ...]
        Diagnostic codes for rejected or incomplete evidence.
    """

    rows: tuple[Occurrence, ...] = ()
    errors: tuple[str, ...] = ()


@dataclasses.dataclass(slots=True)
class Graph:
    """Build bounded exact adjacency before freezing the inventory.

    Attributes
    ----------
    packages : dict[str, Package]
        Installed packages by slot.
    edges : dict[str, set[str]]
        Direct targets by parent slot.
    seeds : dict[tuple[str, str], set[str]]
        Direct targets by owner and category.
    gaps : set[str]
        Evidence gaps recorded during traversal.
    count : int
        Accepted edges, including unresolved references.
    """

    packages: dict[str, Package] = dataclasses.field(default_factory=dict)
    edges: dict[str, set[str]] = dataclasses.field(default_factory=dict)
    seeds: dict[tuple[str, str], set[str]] = dataclasses.field(default_factory=dict)
    gaps: set[str] = dataclasses.field(default_factory=set)
    count: int = 0

    def add(self, parent: str | tuple[str, str], slot: str | None) -> None:
        """Register an edge, for example add((".", "dev"), "app@1.0.0").

        Parameters
        ----------
        parent : str | tuple[str, str]
            Installed slot or workspace and category pair.
        slot : str | None
            Resolved target or None for a missing edge.

        Raises
        ------
        InventoryError
            With code `limit` before an edge would exceed the graph budget.
        """
        if self.count >= MAX_EDGES:
            raise InventoryError("limit")
        self.count += 1
        if slot is None:
            self.gaps.add("missing-edge")
        elif isinstance(parent, str):
            self.edges.setdefault(parent, set()).add(slot)
        else:
            self.seeds.setdefault(parent, set()).add(slot)

    def _walk(self, seeds: set[str], remaining: int) -> set[str] | None:
        """Compute reachable slots, for example a self-loop adds one slot.

        Returns
        -------
        set[str] | None
            Reachable slots or None when the traversal exceeds its budget.
        """
        seen = seeds.copy()
        pending = list(seeds)
        while pending:
            if len(seen) > remaining:
                return None
            unseen = self.edges.get(pending.pop(), set()) - seen
            seen.update(unseen)
            pending.extend(unseen)
        return seen

    def inventory(self) -> Inventory:
        """Report sorted rows, retaining both paths when a slot is shared.

        Returns
        -------
        Inventory
            Sorted occurrences and all evidence gaps.

        Raises
        ------
        InventoryError
            With code `limit` if reachable states exceed the query budget.
        """
        gaps = self.gaps.copy()
        rows: list[Occurrence] = []
        used: set[str] = set()
        for (owner, category), seeds in sorted(self.seeds.items()):
            slots = self._walk(seeds, MAX_STATES - len(rows))
            if slots is None:
                raise InventoryError("limit")
            used.update(slots)
            rows.extend(
                Occurrence(owner, category, self.packages[key]) for key in sorted(slots)
            )
        if self.packages.keys() - used:
            gaps.add("orphan-slot")
        if not rows:
            gaps.add("empty")
        return Inventory(tuple(rows), tuple(sorted(gaps)))

    def register(self, item: Package) -> None:
        """Retain known identities even when a registry URL is missing.

        Parameters
        ----------
        item : Package
            Validated package with a unique slot identifier.
        """
        if item.source is None:
            self.gaps.add("missing-source")
        if item.integrity is None:
            self.gaps.add("missing-integrity")
        self.packages[item.slot] = item
