Feature: Classify workspace packages
  Scenario: Runtime and development reach a shared package
    Given a workspace with runtime app and development tool both using shared
    When the supported lock is admitted
    Then shared at 1.0.0 belongs to both categories of that owner

  Scenario: A workspace owner is missing
    Given an invalid workspace with missing owner
    When the supported lock is admitted
    Then no package rows survive the ownership failure

  Scenario: An unsupported lock generation
    Given an invalid workspace with legacy lock
    When the supported lock is admitted
    Then no package rows survive the unsupported-version failure
