Feature: Explain the decision taken under selected policy
  Scenario: Withdrawal leaves one grant until its exclusive expiry
    Given a live selection with two grants and one local withdrawal
    When the same report is retained before and at expiry
    Then each retained decision replays its own grant trace
