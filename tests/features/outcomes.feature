Feature: Independent audit outcomes
  Scenario: Interruption wins without hiding partial coverage or findings
    Given a partial required capability and a blocking finding
    When the evaluation is interrupted
    Then status 130 retains the finding and the coverage gap
