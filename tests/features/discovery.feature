Feature: Local file inventory
  Scenario: An unexpected input cannot pass
    Given a declared Cargo project
    When an unclaimed lock appears
    Then inventory is incomplete and coverage is unverified

  Scenario: Exact project agreement
    Given a declared Cargo project
    Then discovery reports both files without claiming execution
