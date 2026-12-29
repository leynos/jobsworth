Feature: Compose reviewed policy grants
  Scenario: Withdraw one overlapping grant
    Given two central grants for the same subject
    When local policy withdraws one qualified grant
    Then the other grant remains available for later evaluation

  Scenario: Disable local exceptions
    Given one local grant
    When central policy disables local grants
    Then the local grant remains visible and unavailable
