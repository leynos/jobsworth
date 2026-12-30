"""Attribute supplied checks to local GitHub Actions workflow definitions.

The caller supplies schema admission and full-file capture evidence for each
definition. A local reusable workflow has the same ownership rules as any other
definition. Nothing here resolves a remote reference or executes a workflow.
"""

import pathlib

from jobsworth import configuration_profile as profile


def _owns_workflow(root: str, path: str) -> bool:
    """Check direct ownership after canonical path validation.

    Returns
    -------
    bool
        True for .github/workflows/ci.yml under .github/workflows. A nested
        file or a pnpm lockfile cannot establish unambiguous ownership.
    """
    item = pathlib.PurePosixPath(path)
    return (
        root == ".github/workflows"
        and str(item.parent) == root
        and item.suffix in {".yml", ".yaml"}
        and item.name != "pnpm-lock.yaml"
    )


def reconcile_workflows(request: profile.ProfileInput) -> profile.ProfileResult:
    """Account for supplied evidence against an independent workflow inventory.

    Returns
    -------
    ProfileResult
        For example, a reusable definition with a passing record but rejected
        schema produces an incomplete result, retaining the original record.
    """
    return profile.reconcile_profile(
        request,
        profile="github-actions-v1",
        capability="workflow-configuration",
        accepts=_owns_workflow,
    )
