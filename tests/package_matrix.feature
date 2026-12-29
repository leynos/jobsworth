Feature: Coverage remains independent of grant acceptance

  Scenario Outline: An alternate grant survives the first expiry
    Given two matching package grants with distinct expiry instants
    When the first expires with <evidence> evidence
    Then only the alternate matches and the outcome is <status>

    Examples:
      | evidence   | status     |
      | complete   | CLEAR      |
      | incomplete | INCOMPLETE |

  Scenario: Changing the source invalidates both active grants
    Given two matching package grants with distinct expiry instants
    When only the resolved package source changes
    Then both grants reject the source and complete coverage yields a blocking outcome
