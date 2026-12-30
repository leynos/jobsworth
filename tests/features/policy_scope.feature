Feature: Match policy scope
  Scenario: An unrelated repository is excluded
    Given a repository scoped grant
    When an unrelated repository is evaluated
    Then its scope does not match
