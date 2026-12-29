Feature: Inspect composed policy without an occurrence
  Scenario: Exclusive expiry
    Given an eligible local grant
    When policy explain runs at its expiry
    Then the command succeeds and the grant is ineligible
