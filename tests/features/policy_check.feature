Feature: Validate policy before use
  Scenario: Invalid fields cannot enter policy
    Given a ledger with an unknown field
    When policy check validates the ledger
    Then the exit status is three
    And diagnostics identify the field location without its value
