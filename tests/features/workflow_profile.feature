Feature: Local GitHub Actions definition coverage

  Scenario: A rejected reusable definition
    Given a passing reusable check with rejected schema
    When both local definitions are reconciled
    Then coverage is incomplete but the ordinary failure remains attributable
