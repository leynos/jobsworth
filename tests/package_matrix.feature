Feature: Coverage remains independent of grant acceptance

  Scenario Outline: An alternate grant survives the first expiry
    Given two matching package grants with distinct expiry instants
    When the first expires with <evidence> evidence
    Then only the alternate matches and the outcome is <status>

    Examples:
      | evidence   | status     |
      | complete   | CLEAR      |
      | incomplete | INCOMPLETE |
