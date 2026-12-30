"""Attribute supplied static Ansible playbook checks to explicitly named files.

The shared configuration profile binds record pointers and full-file identity.
No YAML parsing, Galaxy dependency assessment or managed-host access occurs.
"""

from pathlib import PurePosixPath

from jobsworth import configuration_profile as profile


def _owns(root: str, path: str) -> bool:
    """Restrict the library profile to explicitly admitted playbook names.

    Returns
    -------
    bool
        False for workflow definitions, known workspace files and sibling roots.
    """
    item = PurePosixPath(path)
    return (
        item.suffix in {".yml", ".yaml"}
        and item.name not in {"pnpm-lock.yaml", "pnpm-workspace.yaml"}
        and PurePosixPath(root) in item.parents
        and not item.is_relative_to(".github/workflows")
    )


def reconcile_playbooks(request: profile.ProfileInput) -> profile.ProfileResult:
    """Check supplied playbook evidence for one accepted target.

    Returns
    -------
    profile.ProfileResult
        For example, a skipped rule leaves coverage incomplete.
    """
    return profile.reconcile_profile(
        request, profile="ansible-v1", capability="configuration", accepts=_owns
    )
