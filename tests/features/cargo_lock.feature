Feature: Cargo source selection
  Scenario: Two selected sources share a version
    Given a captured Cargo graph with two source peers
    When the second source is requested
    Then only the second package identifier is selected
