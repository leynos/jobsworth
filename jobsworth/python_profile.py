"""Admit explicit Python profile inputs without environment resolution.

The public admit_python entry point delegates decoding and direct binding
to python_manifest. It selects typed records with python_inventory and
projects source spellings only for inventory comparison.
"""

import dataclasses as dc
import hashlib
import typing as typ

from packaging.markers import (
    Environment,
    UndefinedComparison,
    UndefinedEnvironmentName,
)

from jobsworth import python_lock as lock
from jobsworth.python_inventory import AdmissionError, RegistrySource, select
from jobsworth.python_inventory import Package as SelectedPackage
from jobsworth.python_manifest import bind_inputs

AdmissionCode = typ.NewType("AdmissionCode", str)


@dc.dataclass(frozen=True, slots=True)
class Package(SelectedPackage):
    """Expose the input source spelling alongside the selected typed identity."""

    @property
    def source(self) -> str:
        """Preserve the exact source spelling, e.g. for inventory comparison.

        Returns
        -------
        str
            The registry URL or fully pinned uv Git source.
        """
        identity = self.source_identity
        if isinstance(identity, RegistrySource):
            return identity.url
        return f"{identity.repository}?rev={identity.revision}#{identity.revision}"


def _project(record: SelectedPackage) -> Package:
    """Expose an inventory record, e.g. for comparison with the supplied lock.

    Returns
    -------
    Package
        The same memberships and typed identity with a source accessor.
    """
    return Package(
        record.name,
        record.version,
        record.source_identity,
        record.groups,
        record.direct_groups,
        record.extras,
    )


@dc.dataclass(frozen=True, slots=True)
class Admission:
    """Immutable inventory or a stable failure plus both input digests."""

    packages: tuple[Package, ...]
    error: AdmissionCode | None
    manifest_sha256: str
    lock_sha256: str


def admit_python(
    manifest: bytes,
    lockfile: bytes,
    environment: Environment,
    groups: frozenset[str] = frozenset(),
) -> Admission:
    """Admit supplied TOML bytes against a complete explicit marker environment.

    For example, passing frozenset({"dev"}) includes applicable runtime and
    development dependencies. An unbound dependency returns no packages.

    Returns
    -------
    Admission
        Both raw digests and either a complete selection or a failure.
    """
    packages = ()
    error = None
    try:
        nodes, roots = bind_inputs(manifest, lockfile, environment, groups)
        packages = tuple(_project(item) for item in select(nodes, roots))
    except (AdmissionError, lock.LockError) as exc:
        error = AdmissionCode(str(exc))
    except (
        ValueError,
        RecursionError,
        OverflowError,
        UndefinedComparison,
        UndefinedEnvironmentName,
    ):
        error = AdmissionCode("invalid_input")
    return Admission(
        packages,
        error,
        hashlib.sha256(manifest).hexdigest(),
        hashlib.sha256(lockfile).hexdigest(),
    )
