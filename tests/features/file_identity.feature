Feature: Exact file identity
  Scenario: A change elsewhere in the file
    Given a selector for the original complete file
    When a trailing newline is added
    Then the file identity differs
