Feature: Bun dependency classes
  Scenario: A shared package
    Given a runtime and a development dependency sharing c
    Then both classes include c and only development includes b
