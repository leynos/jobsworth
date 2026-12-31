Feature: Audit a Cargo workspace
  Scenario: An accepted finding stops the gate again when its grant expires
    Given a workspace whose only finding has a reviewed local exception
    When it is audited just before, exactly at and just after the expiry
    Then only the first audit is clear
    And every decision can still be explained
