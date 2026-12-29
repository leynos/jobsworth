"""Build immutable scope inputs from admitted predecessor ledger bytes."""

import dataclasses
import json
import tomllib

from jobsworth.policy import check_documents


@dataclasses.dataclass(frozen=True, slots=True)
class AdmittedScope:
    """Immutable test representation of a structurally admitted scope."""

    kind: str
    repositories: tuple[str, ...] = ()
    groups: tuple[str, ...] = ()
    target_paths: tuple[str, ...] = ()
    profiles: tuple[str, ...] = ()


def admitted_scope(kind: str, **selectors: tuple[str, ...]) -> AdmittedScope:
    """Validate complete wire policy before constructing immutable selectors.

    Returns
    -------
    AdmittedScope
        Scope values reconstructed from admitted TOML.

    Raises
    ------
    ValueError
        If the complete ledger fails structural admission.
    """
    document_type = "local-exceptions" if kind == "local" else "central-exceptions"
    fields: dict[str, str | tuple[str, ...]] = {"kind": kind}
    allowed = {"target_paths", "profiles"} | {
        "global": set(),
        "local": set(),
        "repository": {"repositories"},
        "group": {"groups"},
    }[kind]
    fields.update(
        (key, value) for key, value in selectors.items() if key in allowed and value
    )
    scope_text = "\n".join(
        key + " = " + json.dumps(value) for key, value in fields.items()
    )
    text = """schema_version = 1
namespace = "synthetic"
[[exceptions]]
id = "EXAMPLE"
state = "draft"
category = "misconfiguration"
owner = "team:example"
reviewed_by = "team:example"
issue = "https://example.invalid/1"
rationale = "Synthetic witness"
removal_criteria = "Fixture only"
created_at = "2026-01-01T00:00:00Z"
reviewed_at = "2026-01-01T00:00:00Z"
expires_at = "2026-02-01T00:00:00Z"
[exceptions.match]
identifier = "checkov:CKV_GHA_2"
[exceptions.match.subject]
type = "file"
path = "ci.yml"
content_digest = "sha256:DIGEST"
[exceptions.scope]
""".replace("DIGEST", "0" * 64)
    text = f'document_type = "{document_type}"\n' + text + scope_text
    if check_documents([text]):
        msg = "Scope fixture must pass actual policy admission"
        raise ValueError(msg)
    data = tomllib.loads(text)["exceptions"][0]["scope"]
    return AdmittedScope(
        data["kind"],
        *(
            tuple(data.get(key, ()))
            for key in ("repositories", "groups", "target_paths", "profiles")
        ),
    )
