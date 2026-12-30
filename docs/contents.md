# Documentation contents

This page is the [documentation contents](contents.md) index for Jobsworth.
Start here to find the project's requirements, design, and delivery plans.

## Project documentation

- [Terms of reference](terms-of-reference.md): purpose, users, constraints, and
  acceptance criteria.
- [Technical design](jobsworth-design.md): scanner contracts, policy
  composition, expiry, and evidence.
- [GIST roadmap](roadmap.md): phased delivery.
- [Deferred extension recommendations](deferred-extensions.md) and pilot
  evidence.
- [ADR 0001](adrs/adr-0001-scanner-and-policy-boundary.md): Python 3.14,
  Trivy, and Checkov.
- [User guide](users-guide.md): how to use the project and its public build and
  test commands.
- [Developer guide](developers-guide.md): the contributor workflow and quality
  gates.
- [Documentation style guide](documentation-style-guide.md): spelling,
  Markdown, ADR, RFC, and roadmap conventions.
- [Scripting standards](scripting-standards.md): preferred Python scripting
  stack and test expectations.

## Engineering practice

- [Combined command-line wheel preview](wheel-preview.md) records local
  evidence.

- [Complexity antipatterns and refactoring strategies][complexity-antipatterns]:
  cognitive complexity, the bumpy-road antipattern, and refactoring approaches.
- [Local validation of GitHub Actions with act and pytest][act-validation]:
  how to validate workflow behaviour locally.

[complexity-antipatterns]: complexity-antipatterns-and-refactoring-strategies.md
[act-validation]: local-validation-of-github-actions-with-act-and-pytest.md
