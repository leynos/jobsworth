# What a GitHub Actions configuration check covers

The [workflow profile](users-guide.md#local-workflow-definitions) accounts for
supplied evidence about selected configuration rules in local workflow files.
It does not run a workflow. Native scanner qualification remains open.

## Read the evidence

Consider a local caller, `ci.yml`, with three references. One step uses a
third-party action. One job calls a reusable workflow, `shared.yaml`, in the
same repository. Another job calls a workflow in a different repository. Both
local files are declared independently. Assume each has admitted bytes and a
record of each required check.

| Observation                                                                                         | What the evidence establishes                                                                                                                                |
| --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| All selected checks pass for both files                                                             | The supplied checks passed for those local definitions. Repository settings, runner behaviour and code reached through references remain outside the result. |
| A selected rule fails for the caller                                                                | Execution evidence can be complete while a finding remains. Assess acceptance separately.                                                                    |
| A required check is missing or skipped, a parser reports an error, or a file fails schema admission | Coverage is incomplete even if every other check passes. A grant cannot repair the gap.                                                                      |
| The caller passes but the local reusable definition has no records                                  | Coverage is incomplete. A reference supplies no evidence for the referenced file.                                                                            |
| The reusable definition has no caller                                                               | Its own declared path, bytes, admission and required checks still count independently.                                                                       |

## Follow the reference boundary

A rule can inspect a `uses` value in the caller. Even a reference pinned to a
commit supplies no evidence about the action implementation, its dependencies
or a remote reusable workflow. This also applies to the implementation of a
local composite action. Keep separate dependency and remote workflow controls
in place.

Changing the caller's reference changes its whole-file digest. A grant bound to
the old digest cannot accept the changed file. Conversely, if remote contents
change behind an unchanged reference, the caller's bytes can stay identical.
The local result says nothing about either version of those remote contents.

When reviewing a result, check the declared inventory against the supplied
records first. Then inspect failed rules and any matching grants. Keep the
[design boundaries](jobsworth-design.md) visible when reporting coverage.
