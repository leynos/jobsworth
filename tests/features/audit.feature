Feature: Audit a Cargo workspace
  Scenario: An accepted finding stops the gate again when its grant expires
    Given a workspace whose only finding has a reviewed local exception
    When it is audited just before and exactly at the expiry
    Then the first audit is clear and the second one blocks
    And both decisions can still be explained
