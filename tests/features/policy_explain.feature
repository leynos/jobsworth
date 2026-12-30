Feature: Inspect composed policy without an occurrence
  Scenario: Exclusive expiry
    Given an eligible local grant
    When policy explain runs at its expiry
    Then the command succeeds and the grant is ineligible

  Scenario: Two grants at one review instant
    Given a second grant expires tomorrow
    When I review both grants at the first expiry
    Then only the later grant is eligible
