Feature: Bun dependency classes
  Scenario: A shared package
    Given a runtime and a development dependency sharing c
    Then both classes include c and only development includes b

  Scenario: Inspecting a lock with a missing direct dependency
    Given a Bun lock without its required package
    Then the published inventory example reports the missing root
