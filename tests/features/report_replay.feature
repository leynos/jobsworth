Feature: Replay retained report evidence
  Scenario: Replay requires exact bytes
    Given a verified explanation of the original report
    When the report is retained outside the source tree
    Then the stored report reproduces the explanation byte for byte
    And changing one byte invalidates recovery and explanation
