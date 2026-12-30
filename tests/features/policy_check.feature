Feature: Validate policy before use
  Scenario Outline: Policy structure determines admission
    Given a <kind> policy
    When policy check validates the ledger
    Then the exit status is <status>
    And the result is <verdict>

    Examples:
      | kind    | status | verdict |
      | valid   | 0      | valid   |
      | invalid | 3      | invalid |
