Feature: Local file inventory
  Scenario: An unexpected input cannot pass
    Given a declared Cargo project
    When an unclaimed lock appears
    Then inventory is incomplete and coverage is unverified
