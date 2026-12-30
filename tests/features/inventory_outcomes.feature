Feature: Inventory and policy remain independent
  Scenario: An extra lock blocks clean coverage
    Given an accepted package with complete coverage
    When a new lock appears
    Then the original grant stands but coverage is incomplete
