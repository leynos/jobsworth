Feature: Local workflow instructions
  Scenario: Select optional workflow validation
    When I pass the published arguments to Make
    Then the test target receives the workflow opt-in
