Feature: Collect native vulnerability evidence
  Scenario: A silent partial scan is not a clean scan
    Given a scanner that exits successfully without listing one locked package
    When the lock is collected
    Then the native report is kept unchanged
    And the collection reports an incomplete inventory
