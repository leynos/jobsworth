Feature: Select a locked Python inventory
  Scenario: Development extras cannot leak into runtime
    Given a locked tool with an optional database driver
    When runtime and development are selected separately
    Then only development activates the driver
