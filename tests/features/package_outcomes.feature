Feature: Separate acceptance from capability evidence
  Scenario: An accepted package cannot replace missing coverage
    Given a package with an exact grant
    When another required observation is missing
    Then coverage remains incomplete without a blocking finding
