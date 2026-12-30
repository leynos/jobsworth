Feature: Selected package audit status
  Scenario: Expiry survives complete coverage
    Given a fully observed package accepted before expiry
    When the grant expires
    Then the package blocks the audit
