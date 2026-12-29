Feature: Exact dependency ancestry
  Scenario: A second source survives
    Given two sources of the same dependency
    Then one approval leaves a route through the other source
    And both approvals cut every route
    And a missing record prevents proof
